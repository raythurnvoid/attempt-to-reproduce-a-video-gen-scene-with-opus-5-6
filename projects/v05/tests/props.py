"""All small things on one table. blender --python props.py -- <out folder> all <view,view> [size] [samples]"""
import math, os, sys, time
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(here, '..', 'film'), os.path.join(here, '..', '..', 'lib')]
import bpy, numpy as np, look as L, props as Q
out, poses, views, *rest = sys.argv[sys.argv.index('--') + 1:]
size, samples = int(rest[0]) if rest else 560, int(rest[1]) if len(rest) > 1 else 64
os.makedirs(out, exist_ok=True)
s = L.new_scene(); s.render.engine = 'CYCLES'
p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
for d in p.devices: d.use = d.type == 'OPTIX'
s.cycles.device = 'GPU'; s.cycles.samples = samples; s.render.use_motion_blur = False
s.render.resolution_x, s.render.resolution_y = int(size * 1.6), size
s.view_settings.look = 'None'
w = bpy.data.worlds.new('W'); s.world = w; w.node_tree.nodes['Background'].inputs[0].default_value = (.36, .40, .46, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
L.area('Window', (1.7, -1.6, 1.4), (0, 0, .1), 1.0, 75, 4900); L.area('Rim', (-1.2, 1.2, 1.2), (0, 0, .1), .8, 20, 5600)
L.mesh_object('Floor', [(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [(0, 1, 2, 3)], material=L.material('Floor', L.linear('#8a8078'), .8)[0])
b = Q.box(); b.location = (-.42, .30, .002)
st = Q.star(); st.location = (.05, -.02, .118)
for i, (k, x, y) in enumerate((('red', -.08, -.22), ('gold', -.18, -.25), ('silver', .02, -.26), ('red', -.28, -.20))):
    o = Q.ball(f'b{i}', k); o.location = (x, y, .034); o.rotation_euler = (1.2 + i, .4 * i, i)
Q.tinsel('t', [(-.05, .10, .035), (.2, .22, .035), (.45, .10, .035), (.62, .25, .035)], n=160)
Q.tinsel('g', [(-.40, -.22, .02), (-.33, -.30, .02), (-.22, -.33, .02)], r=.022, mat=Q.tinsel_mat('Garland green', '#1d6b2c', .45), core='#1b3a1c')
Q.lights('l', [(.12, -.20, .004), (.22, -.08, .004), (.34, -.18, .004), (.45, -.05, .004), (.60, -.15, .004)], lambda p: np.broadcast_to((0, 0, 1.), p.shape), gap=.075)
o = Q.pencil(); o.location, o.rotation_euler = (.30, -.30, .0055), (0, math.pi / 2, .3)
o = Q.scissors(); o.location = (.52, -.30, .005)
o = Q.paper_star('ps'); o.location = (.40, .02, .004)
o = Q.drawing(); o.location = (.15, -.36, .003)
o = Q.car(); o.location = (.32, .34, 0)
for i, (c, z) in enumerate((('#7a1b1d', 0), ('#3d6b35', .03), ('#8c2a1e', .06))): o = Q.book(f'k{i}', (.22, .15, .03), c); o.location = (.60, .40, z)
cam = L.camera('Cam', (0, -2, 0), (0, 0, 0), 50); s.camera = cam
for v in views.split(','):
    loc, to = dict(all=((.1, -1.55, .75), (.08, .02, .12)), star=((.10, -.62, .20), (.0, -.08, .09)), small=((.42, -.85, .42), (.40, -.12, .02)), box=((-.45, -.75, .30), (-.42, .10, .18)))[v]
    cam.location = loc; L.aim(cam, to); s.render.filepath = f'{out}/all-{v}.png'; bpy.ops.render.render(write_still=True)
print('DONE')
