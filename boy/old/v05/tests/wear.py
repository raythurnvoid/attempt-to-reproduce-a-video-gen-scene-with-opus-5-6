"""Clothes from several sides. blender --python wear.py -- <out folder> <pose,pose> <view,view> [size] [samples]"""
import math, os, sys, time
sys.dont_write_bytecode = True
sys.path[:0] = [os.path.normpath(os.path.join(__file__, '..', '..', *p)) for p in (('film',), ('..', 'lib'))]
import bpy, numpy as np, look as L, dress, light
out, poses, views, *rest = sys.argv[sys.argv.index('--') + 1:]
size, samples = int(rest[0]) if rest else 560, int(rest[1]) if len(rest) > 1 else 64
s = L.new_scene(); light.engine(s, samples); s.render.use_motion_blur = False
for a in 'xy': setattr(s.render, 'resolution_' + a, size)
s.view_settings.look = 'None'
w = bpy.data.worlds.new('W'); s.world = w; w.node_tree.nodes['Background'].inputs[0].default_value = (.36, .40, .46, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
L.area('Window', (1.7, -1.6, .75), (0, 0, -.4), 1.0, 75, 4900); L.area('Rim', (-1.2, 1.2, .5), (0, 0, -.4), .8, 20, 5600); L.area('Fill', (-1.8, -2., .1), (0, 0, -.4), 1.6, 18, 6200)
cam = L.camera('Cam', (0, -2, 0), (0, 0, 0), 60); s.camera = cam
VIEWS = dict(wide=(6, 8), wideback=(150, 14), wideside=(80, 6), front=(0, 5), three=(38, 8), left=(-42, 6), side=(90, 4), back=(155, 12), high=(-15, 40), near=(0, 4))
for key in poses.split(','):
    t = time.time(); obs = dress.dress(key); print('DRESS', key, round(time.time() - t, 1), 's', sum(len(o.data.vertices) for o in obs if o.type == 'MESH'), 'points')
    for v in views.split(','):
        a, b = map(math.radians, VIEWS[v]); d, z = (1.12, -.42) if v != 'near' else (.7, -.36)
        if key.startswith('dad'): d *= 1.35
        if v.startswith('wide'): d, z = 4.6, -.75
        cam.location = (math.sin(a) * math.cos(b) * d, -math.cos(a) * math.cos(b) * d, z + math.sin(b) * d); L.aim(cam, (0, 0, z))
        s.render.filepath = f'{out}/{key}-{v}.png'; bpy.ops.render.render(write_still=True)
    for o in obs: bpy.data.objects.remove(o)
print('DONE')
