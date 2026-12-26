"""Do the face, blink, beak and clap keys really move the forms? Reads a saved film file and measures the finished points, not the control values.
blender --python deform.py -- <film.blend> <out.json> [-break=link] [-break=sign] [-break=lid]
-break makes one fault on purpose in memory only: link = the beak control has a wrong name, sign = the lower beak turns the wrong way, lid = Mum's eye control has a wrong name. The test has to fail then."""
import json
import os
import sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'film'))
import bpy
import numpy as np
import cast

words = sys.argv[sys.argv.index('--') + 1:]
fault = next((w[7:] for w in words if w.startswith('-break=')), None)
source, target = [w for w in words if w[0] != '-']
bpy.ops.wm.open_mainfile(filepath=source, use_scripts=False)
film, things = bpy.context.scene, bpy.data.objects
names = [o.name for o in things if o.name.startswith('Pip_') and o.type == 'MESH' and ('beak' in o.name or 'lid' in o.name or 'flipper' in o.name)] + [f'{k}_{p}' for k in ('mum', 'boy', 'dad') for p in ('skin', 'teeth')]
for name in names: things[name].hide_viewport = things[name].hide_render = False
if fault == 'link': things['Pip_rig'].animation_data.drivers.find('pose.bones["jaw"].rotation_euler', index=0).driver.variables[0].targets[0].data_path = '["beek"]'
if fault == 'sign':
    d = things['Pip_rig'].animation_data.drivers.find('pose.bones["jaw"].rotation_euler', index=0).driver
    d.expression = d.expression.replace('-beak', '+beak')
if fault == 'lid':
    for c in things['mum_skin'].data.shape_keys.animation_data.drivers:
        if 'up_100_L' in c.data_path or 'happy_100_L' in c.data_path:
            for v in c.driver.variables: v.targets[0].data_path = '["no_such_control"]'


def shape(name, frame):
    """The finished points of an object in the world at a frame."""
    if film.frame_current != frame: film.frame_set(frame)
    ob = things[name].evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ob.to_mesh()
    p = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', p)
    ob.to_mesh_clear()
    m = np.array(ob.matrix_world)
    return p.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


def rest(name, key='rest', width=3):
    a = things[name].data.attributes[key].data
    v = np.empty(len(a) * width)
    a.foreach_get('vector' if width == 3 else 'value', v)
    return v.reshape(-1, 3) if width == 3 else v


def head_up(frame):
    film.frame_set(frame)
    r = things['Pip_rig'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = np.array(r.matrix_world @ r.pose.bones['head'].matrix)[:3]
    return m[:, 3], m[:, :3] / np.linalg.norm(m[:, :3], axis=0)


rows, wrong = [], []


def expect(what, ok, **numbers):
    rows.append(dict(what=what, ok=bool(ok), **{k: round(float(v), 2) if np.ndim(v) == 0 else [round(float(q), 2) for q in v] for k, v in numbers.items()}))
    if not ok: wrong.append(what)
    print('OK  ' if ok else 'BAD ', what, {k: v for k, v in rows[-1].items() if k not in ('what', 'ok')})


# the beak: how far the tip of the lower half is under the tip of the upper half, seen from the head
low, up = (things[n].data for n in ('Pip_beak_low', 'Pip_beak_up'))
tip = {k: int(np.argmin([v.co[1] for v in me.vertices])) for k, me in (('low', low), ('up', up))}
def beak(frame):
    _, axes = head_up(frame)
    d = shape('Pip_beak_up', frame)[tip['up']] - shape('Pip_beak_low', frame)[tip['low']]
    return float(d @ axes[:, 1]) * 1000  # the head bone points up along its own y
gap = {f: beak(f) for f in (155, 129, 100, 276)}
expect('beak: closed at F155, a little open at F129, open at F100, widest at F276, always downward', gap[155] < gap[129] - 3 and gap[129] < gap[100] - 3 and gap[100] < gap[276] - 3 and gap[155] < 14, mm=list(gap.values()))
# the penguin's lids: height of the edge of the upper lid over the lower lid
def lids(frame, t):
    a, b = shape(f'Pip_lid_up_{t}', frame), shape(f'Pip_lid_low_{t}', frame)
    c = np.array(things[f'Pip_eye_{t}'].evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world)
    y, z = -c[:3, 1] / np.linalg.norm(c[:3, 1]), c[:3, 2] / np.linalg.norm(c[:3, 2])
    front = lambda p: p[(p - c[:3, 3]) @ y > .6 * np.max((p - c[:3, 3]) @ y)]
    return float(((front(a) - c[:3, 3]) @ z).min() - ((front(b) - c[:3, 3]) @ z).max()) * 1000
for t in 'LR':
    v = [lids(f, t) for f in (120, 128, 135)]
    expect(f'penguin blink {t}: open at F120, closed at F128, open at F135', v[0] > 6 and v[1] < 3 and v[2] > 6, mm=v)
# the people
def eye(who, t, frame):
    r, s = rest(who + '_skin'), rest(who + '_skin', 'shut', 1)
    side = 1 if t == 'L' else -1
    x = things[f'{who}_eye_{t}'].location[0]
    near = (s > .3) & (np.abs(r[:, 0] - x) < .0035) & (r[:, 0] * side > 0)
    top = near & (r[:, 2] > np.median(r[near, 2]))
    p = shape(who + '_skin', frame)
    return float(np.linalg.norm(p[top].mean(0) - p[near & ~top].mean(0))) * 1000
def lips(who, frame):
    r = rest(who + '_skin')
    z = cast.PEOPLE[who]['mouth']['z']
    near = (np.abs(r[:, 0]) < .002) & (np.abs(r[:, 2] - z) < .014) & (r[:, 1] < np.min(r[np.abs(r[:, 2] - z) < .02, 1]) + .010)
    a, b = near & (r[:, 2] > z + .004), near & (r[:, 2] < z - .005)
    p = shape(who + '_skin', frame)
    return float(np.linalg.norm(p[a].mean(0) - p[b].mean(0))) * 1000
def corners(who, frame):
    """Width of the mouth and how high the corners are over the middle of the lips."""
    r = rest(who + '_skin')
    z, half = (cast.PEOPLE[who]['mouth'][k] for k in ('z', 'half'))
    p = shape(who + '_skin', frame)
    c = [p[(np.abs(r[:, 0] - s * half) < .003) & (np.abs(r[:, 2] - z) < .003) & (r[:, 1] < -.03)].mean(0) for s in (1, -1)]
    return float(np.linalg.norm(c[0] - c[1])) * 1000
for who, still, shut, laugh in (('mum', 125, 143, 284), ('boy', 125, 170, 284), ('dad', 125, 114, None)):
    v = [min(eye(who, t, still) for t in 'LR'), max(eye(who, t, shut) for t in 'LR')]
    expect(f'{who} blinks: eyes open at F{still}, shut at F{shut}', v[0] > 6 and v[1] < .55 * v[0], mm=v)
    if laugh:
        w = max(eye(who, t, laugh) for t in 'LR')
        expect(f'{who} laughs with closed eyes at F{laugh}', w < .55 * v[0], mm=[v[0], w])
for who, calm, big in (('mum', 125, 270), ('boy', 125, 270), ('dad', 206, 276)):
    a, b = corners(who, calm), corners(who, big)
    expect(f'{who}: the mouth gets wider from F{calm} to F{big}', b > a * 1.12, mm=[a, b])
laugh = {who: [lips(who, f) for f in range(264, 301, 2)] for who in ('mum', 'boy', 'dad')}
for who, v in laugh.items(): expect(f'{who}: the lips open and close in the laugh F264-F300', max(v) - min(v) > 1.5, mm=[min(v), max(v)])
a, b = lips('dad', 206), lips('dad', 276)
expect('dad: the lips are nearly closed at F206 and open at F276', b > a + 5, mm=[a, b])
# the clap: the two flipper tips
def hands(frame):
    film.frame_set(frame)
    r = things['Pip_rig'].evaluated_get(bpy.context.evaluated_depsgraph_get())
    p, q = (np.array(r.matrix_world @ r.pose.bones['flip_c_' + t].tail) for t in 'LR')
    return float(np.linalg.norm(p - q)) * 1000
shut, open_ = [hands(f) for f in (276, 284, 291, 299)], [hands(f) for f in (280, 288, 295)]
expect('penguin claps four times: the tips meet and part', max(shut) < 45 and min(open_) > max(shut) + 80, meet=shut, part=open_)
json.dump(dict(file=os.path.basename(source), fault=fault, rows=rows, wrong=wrong), open(target, 'w'), indent=1)
print('DEFORM', 'FAILED ' + '; '.join(wrong) if wrong else f'ok, {len(rows)} checks')
sys.stdout.flush()
if wrong: os._exit(3)
