"""Plain clay pictures of the heads from several sides and with several faces. blender --python clay.py -- <out folder> <who,who> <view,view> <face,face> [size]"""
import math, os, sys, time
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(here, '..', 'film'), os.path.join(here, '..', '..', 'lib')]
import bpy, numpy as np, look as L, head as H, cast
out, whos, views, faces, *rest = sys.argv[sys.argv.index('--') + 1:]
size = int(rest[0]) if rest else 420
os.makedirs(out, exist_ok=True)
s = L.new_scene()
s.render.engine = 'CYCLES'
p = bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type = 'OPTIX'; p.get_devices()
for d in p.devices: d.use = d.type == 'OPTIX'
s.cycles.device = 'GPU'; s.cycles.samples = 48; s.render.use_motion_blur = False
s.render.resolution_x = s.render.resolution_y = size
s.view_settings.look = 'AgX - Base Contrast' if 'AgX - Base Contrast' in [i.identifier for i in s.view_settings.bl_rna.properties['look'].enum_items] else 'None'
w = bpy.data.worlds.new('W'); s.world = w; w.node_tree.nodes['Background'].inputs[0].default_value = (.32, .36, .42, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .55
L.area('Key', (-.9, -1.3, .9), (0, 0, -.03), .7, 22, 5200); L.area('Rim', (.9, .5, .5), (0, 0, 0), .5, 12, 4200); L.area('Fill', (1.2, -1.2, .1), (0, 0, -.05), 1.2, 6, 6000)
clay = L.material('Clay', (.62, .40, .32), .5, Subsurface_Weight=.0)[0]
white = L.material('White', (.85, .84, .82), .15)[0]; dark = L.material('Dark', (.03, .015, .01), .1)[0]
FACES = dict(rest={}, jaw=dict(jaw=1.), shock=dict(jaw=.55, narrow=.6, up_wide=1., brow_up=1., brow_in=.6), closed=dict(up_100=1.), half=dict(up_50=1.),
             laugh=dict(jaw=.55, smile=1., happy_100=1., cheek=.6, lip_up=.5, brow_up=.5), grin=dict(smile=.8, jaw=.1, lip_up=.3, up_wide=.3), worry=dict(frown=.9, wide=.8, jaw_half=.35, lip_up=.5, lip_down=.7, brow_in=1., up_wide=.5), smirk=dict(smile_L=.8, brow_up_R=1., up_25_L=1.))
cam = L.camera('Cam', (0, -2, 0), (0, 0, 0), 85)
s.camera = cam
VIEWS = dict(front=(0, 0), three=(38, 4), side=(90, 0), back=(150, 10), low=(25, -25), high=(-20, 35), near=(-50, 0))
for who in whos.split(','):
    t = time.time(); h = H.Head(who, cast.PEOPLE[who]).build(); print('HEAD', who, len(h.co), 'points', len(h.faces), 'faces', round(time.time() - t, 1), 's')
    ob = H.mesh(who, h.co, h.faces, clay); t = time.time(); ob.shape_key_add(name='Basis'); keys = h.keys()
    for k, d in keys.items(): ob.shape_key_add(name=k).data.foreach_set('co', (h.co + d).astype(np.float32).ravel())
    print('KEYS', who, len(keys), round(time.time() - t, 1), 's'); parts = [ob]
    for x in (1, -1):
        for r, m, y in ((h.ball, white, 0), (h.ball * .47, dark, -h.ball * .885)):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=r); e = bpy.context.object; e.data.shade_smooth(); e.data.materials.append(m)
            e.location = h.E * H.A(x, 1, 1) + H.A(h.ef[0] * x, h.ef[1], 0) * -y; parts.append(e)
    z = -.030
    for v in views.split(','):
        a, b = map(math.radians, VIEWS[v]); d = 1.12
        cam.location = (math.sin(a) * math.cos(b) * d, -math.cos(a) * math.cos(b) * d, z + math.sin(b) * d); L.aim(cam, (0, .01, z))
        for f in faces.split(','):
            for k in ob.data.shape_keys.key_blocks[1:]:
                g = FACES[f]; base = k.name[:-2] if k.name[-2:] in ('_L', '_R') else k.name; k.value = g.get(k.name, g.get(base, 0.)); 
            s.render.filepath = f'{out}/{who}-{v}-{f}.png'; bpy.ops.render.render(write_still=True)
    for e in parts: bpy.data.objects.remove(e)
print('DONE')
