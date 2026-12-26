"""The penguin from several sides. blender --python bird.py -- <out folder> <pose,pose> <view,view> [size] [samples]"""
import math, os, sys, time
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(here, '..', 'film'), os.path.join(here, '..', '..', 'lib')]
import bpy, numpy as np, look as L, bird
out, poses, views, *rest = sys.argv[sys.argv.index('--') + 1:]
size, samples = int(rest[0]) if rest else 560, int(rest[1]) if len(rest) > 1 else 64
os.makedirs(out, exist_ok=True)
s = L.new_scene(); s.render.engine = 'CYCLES'
p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
for d in p.devices: d.use = d.type == 'OPTIX'
s.cycles.device = 'GPU'; s.cycles.samples = samples; s.render.use_motion_blur = False
s.render.resolution_x = s.render.resolution_y = size
s.view_settings.look = 'None'
w = bpy.data.worlds.new('W'); s.world = w; w.node_tree.nodes['Background'].inputs[0].default_value = (.36, .40, .46, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
L.area('Window', (1.7, -1.6, 1.4), (0, 0, .4), 1.0, 75, 4900); L.area('Rim', (-1.2, 1.2, 1.2), (0, 0, .4), .8, 20, 5600); L.area('Fill', (-1.8, -2., .8), (0, 0, .4), 1.6, 18, 6200)
L.mesh_object('Floor', [(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [(0, 1, 2, 3)], material=L.material('Floor', L.linear('#8a8078'), .8)[0])
cam = L.camera('Cam', (0, -2, 0), (0, 0, 0), 60); s.camera = cam
VIEWS = dict(front=(0, 4), three=(38, 6), left=(-42, 4), side=(90, 4), back=(155, 12), face=(8, 2), faces=(70, 2))
t = time.time(); b = bird.Bird(); print('BIRD', round(time.time() - t, 1), 's', sum(len(o.data.curves) for o in b.fur), 'hairs')
R = lambda bone, *a: setattr(b.rig.pose.bones[bone], 'rotation_euler', [math.radians(v) for v in a])
def pose(k):
    b.set(blink=0, beak=0, look_x=0, look_z=0, frown=0)
    for q in b.rig.pose.bones: q.rotation_euler = (0, 0, 0)
    if k == 'open': b.set(beak=.8); R('head', -14, 0, 0)
    if k == 'blink': b.set(blink=1); R('head', 6, 0, 0)
    if k == 'turn': R('head', 4, 48, 0); R('neck', 0, 22, 0); b.set(frown=1)
    if k == 'clap':
        b.set(beak=.9); R('head', -16, 0, 0)
        for t, s in (('L', 1), ('R', -1)): R('flip_a_' + t, 62, s * 10, s * 22); R('flip_b_' + t, 18, 0, s * 14); R('flip_c_' + t, 12, 0, s * 10)
for k in poses.split(','):
    pose(k); bpy.context.view_layer.update()
    for v in views.split(','):
        a, e = map(math.radians, VIEWS[v]); d, z = (.75, .72) if v.startswith('face') else (1.75, .43)
        cam.location = (math.sin(a) * math.cos(e) * d, -math.cos(a) * math.cos(e) * d, z + math.sin(e) * d); L.aim(cam, (0, 0, z))
        s.render.filepath = f'{out}/{k}-{v}.png'; bpy.ops.render.render(write_still=True)
print('DONE')
