"""The Boy's head alone, plain material or colour, old or new head, seen by the film's own camera or from the side.
blender --python look.py -- <out folder> <old|new> <view,view> [size] [samples] [-clay] [-wire] [-save=<file.blend>]
view: a film frame (53, 276 ...) = the film's camera and head place, cut to the face. Or <pose>:<turn>:<height>, for example laugh:40:0"""
import json, math, os, sys, time
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(here, os.environ.get('HEAD', 'new')), os.path.join(here, 'old', 'v05', 'film'), os.path.join(here, 'old', 'lib')]
import bpy, numpy as np, look as L, person, cast, light
from mathutils import Matrix, Vector
out, who, views, *rest = sys.argv[sys.argv.index('--') + 1:]
flags = [r for r in rest if r.startswith('-')]; rest = [r for r in rest if not r.startswith('-')]
size, samples = int(rest[0]) if rest else 640, int(rest[1]) if len(rest) > 1 else 32
os.makedirs(out, exist_ok=True); t0 = time.time()
s = L.new_scene(); light.engine(s, samples); s.render.use_motion_blur = False
s.render.resolution_x = s.render.resolution_y = size
w = bpy.data.worlds.new('W'); s.world = w; w.node_tree.nodes['Background'].inputs[0].default_value = (.62, .60, .60, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .42
mats = person.materials()
if who == 'old': q = person.Person('boy', cast.PEOPLE['boy'], cast.LOOK['boy'], mats)
else:
    import childhead, timing
    q = childhead.Child('boy', mats)
print('HEAD', who, len(q.skin.data.vertices), 'points,', round(time.time() - t0, 1), 's')
lamps = L.link(bpy.data.objects.new('lamps', None))
for a in (('Window', (1.15, -1.0, .50), (0, 0, -.03), 1.0, 26, 4700), ('Rim', (-.8, .7, .5), (0, 0, 0), .5, 7, 5600), ('Fill', (-1.2, -1.3, .1), (0, 0, -.05), 1.3, 6, 6000)): L.area(*a).parent = lamps
spark = L.area('Eye spark', (.28, -1.6, .42), (0, 0, 0), .16, .8, 5600); spark.parent = lamps
if '-clay' in flags:
    m = L.material('Clay', (.46, .42, .39), .62)[0]
    for i in range(len(q.skin.data.materials)): q.skin.data.materials[i] = m
if '-wire' in flags:
    o = q.skin.copy(); o.data = q.skin.data; L.link(o)
cam = L.camera('Cam', (0, -2, 0), (0, 0, 0), 85); s.camera = cam
GROW, WIDE = 1.055, float(os.environ.get('WIDE', .93)) / .90  # the new head is a little bigger. In the wide views the old one was made smaller (.90), this one .93 (attempt 1: .98)
place = json.load(open(os.path.join(here, 'place.json'))) if os.path.exists(os.path.join(here, 'place.json')) else {}
for v in views.split(','):
    for k in q.CONTROLS: q.root[k] = 0.
    if v.isdigit():
        p = place[v]; q.root.matrix_world = Matrix(p['head']) @ Matrix.Scale(1. if who == 'old' else GROW * (1. if int(v) < 85 else WIDE), 4); bpy.context.view_layer.update()
        c = cam.data; cam.matrix_world = Matrix(p['cam']); c.lens, c.sensor_width, c.sensor_fit = p['lens'], p['sensor'], 'HORIZONTAL'
        lamps.matrix_world = Matrix.Translation(q.root.matrix_world.translation) @ Matrix(p['cam']).to_quaternion().to_matrix().to_4x4() @ Matrix.Rotation(-math.pi / 2, 4, 'X')
        # cut to the face: the same picture as the film, only a part of it
        from bpy_extras.object_utils import world_to_camera_view as see
        s.render.resolution_x, s.render.resolution_y = 1920, 1080; c.shift_x, c.shift_y = p['shift']; bpy.context.view_layer.update()
        a = see(s, cam, q.root.matrix_world @ Vector((0, -.04, -.03))); high = 430. if int(v) < 85 else 175.
        s.render.resolution_x = s.render.resolution_y = size
        c.shift_x = p['shift'][0] * 1920 / high + (a.x - .5) * 1920 / high; c.shift_y = p['shift'][1] * 1920 / high + (a.y - .5) * 1080 / high; c.sensor_width = p['sensor'] * high / 1920
        if who == 'old': q.set(**p['face'])
        else: q.set(**timing.at(int(v)), **{k: p['face'][k] for k in ('look_x', 'look_z', 'cross')})
        name = f'{int(v):03d}'
    else:
        pose, a, b = v.split(':'); a, b = math.radians(float(a)), math.radians(float(b)); d = .74
        q.root.matrix_world = lamps.matrix_world = Matrix(); c = cam.data; c.shift_x = c.shift_y = 0; c.sensor_width = 36
        cam.location = (math.sin(a) * math.cos(b) * d, -math.cos(a) * math.cos(b) * d, math.sin(b) * d - .01); L.aim(cam, (0, .01, -.01))
        for n in pose.split('+'):
            if n.isdigit(): q.set(**(place[n]['face'] if who == 'old' else {**timing.at(int(n)), **{k: place[n]['face'][k] for k in ('look_x', 'look_z', 'cross')}}))  # the face of a film frame from another side
            elif n != 'calm': n, _, k = n.partition('='); q.root[n] = float(k or 1)
        q.root.update_tag(); name = v.replace(':', '_')
    bpy.context.view_layer.update()
    s.render.filepath = f'{out}/{name}.png'; bpy.ops.render.render(write_still=True); print('VIEW', v)
for f in flags:
    if f.startswith('-save='): bpy.ops.wm.save_as_mainfile(filepath=f[6:], compress=True)
print('DONE', round(time.time() - t0, 1), 's')
