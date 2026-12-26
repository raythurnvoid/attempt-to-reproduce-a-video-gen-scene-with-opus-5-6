"""Painted heads from several sides with several faces. blender --python face.py -- <out folder> <who,who> <view,view> <face,face> [size] [samples]"""
import math, os, sys, time
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(here, '..', 'film'), os.path.join(here, '..', '..', 'lib')]
import bpy, numpy as np, look as L, cast, person, hair, solid, head as H
out, whos, views, faces, *rest = sys.argv[sys.argv.index('--') + 1:]
size, samples = int(rest[0]) if rest else 420, int(rest[1]) if len(rest) > 1 else 64
os.makedirs(out, exist_ok=True)
s = L.new_scene(); s.render.engine = 'CYCLES'
p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'OPTIX'; p.get_devices()
for d in p.devices: d.use = d.type == 'OPTIX'
s.cycles.device = 'GPU'; s.cycles.samples = samples; s.render.use_motion_blur = False; s.cycles.transparent_max_bounces = 16
s.render.resolution_x = s.render.resolution_y = size
s.view_settings.look = 'None'
w = bpy.data.worlds.new('W'); s.world = w; w.node_tree.nodes['Background'].inputs[0].default_value = (.36, .40, .46, 1); w.node_tree.nodes['Background'].inputs[1].default_value = .8
L.area('Window', (1.1, -1.0, .55), (0, 0, -.03), .8, 26, 4900); L.area('Rim', (-.8, .7, .5), (0, 0, 0), .5, 8, 5600); L.area('Fill', (-1.2, -1.3, .1), (0, 0, -.05), 1.2, 7, 6200)
FACES = dict(rest={}, jaw=dict(jaw=1.), shock=dict(jaw=.45, narrow=.7, lid=-.9, brow_up=.9, brow_in=.7, brow_out=.4), blink=dict(lid=1.), half=dict(lid=.5),
             laugh=dict(jaw=.60, smile_L=.80, smile_R=.68, happy=1., cheek=1., lip_up=1.05, lip_down=.3, lip_in=.6, bite=1., wide_L=.4, wide_R=.5, brow_up=.35), glad=dict(jaw=.48, smile=.92, look_z=24, lid=-.42, cheek=.8, low=.5, lip_up=.18, brow_up=.38, brow_in=.4, bite=.35, wide_L=.2, wide_R=.2), up=dict(look_z=26, lid=-.6, brow_up=.5, smile=.45), worry=dict(brow_in=.80, brow_up=.15, jaw=.15, lip_up=.12, lip_down=.12, frown_L=.70, frown_R=.60, wide_L=.40, wide_R=.10, square_L=.95, square_R=.70, lid=-.45, cross=5),
             down=dict(look_z=-24, lid=.42), side=dict(look_x=24, lid=-.3))
cam = L.camera('Cam', (0, -2, 0), (0, 0, 0), 85); s.camera = cam
VIEWS = dict(back=(150, 12), front=(0, 0), three=(38, 4), side=(90, 0), low=(20, -25), high=(-20, 32), left=(-42, 2), near=(0, 0), nearl=(-38, 2))
mats = person.materials()
for who in whos.split(','):
    t = time.time(); q = person.Person(who, cast.PEOPLE[who], cast.LOOK[who], mats); print('PERSON', who, len(q.h.co), 'points', round(time.time() - t, 1), 's')
    if '-nohair' not in rest:
        t = time.time(); bust = lambda p: solid.joins(.05, H.limb(p, (0, .04, -.16), (0, .05, -.30), .045, .055), H.limb(p, (-.12, .055, -.315), (.12, .055, -.315), .055, .055), H.egg(p, (0, .05, -.45), (.16, .095, .17))); hs = hair.STYLE[who](q.h, hair.material(who + ' hair'), *([bust] if who == 'mum' else []))
        for o in hs: o.parent = q.root
        print('HAIR', who, sum(len(o.data.curves) for o in hs), 'hairs', round(time.time() - t, 1), 's')
    for f in faces.split(','):
        q.set(**{k: 0 for k in q.CONTROLS}); q.set(**FACES[f]); bpy.context.view_layer.update()
        for v in views.split(','):
            a, b = map(math.radians, VIEWS[v]); d, z = (.72, -.045) if v.startswith('near') else (1.42, -.010)
            cam.location = (math.sin(a) * math.cos(b) * d, -math.cos(a) * math.cos(b) * d, z + math.sin(b) * d); L.aim(cam, (0, .01 if not v.startswith('near') else -.03, z))
            s.render.filepath = f'{out}/{who}-{v}-{f}.png'; bpy.ops.render.render(write_still=True)
    for o in [q.root] + list(q.root.children_recursive): bpy.data.objects.remove(o)
print('DONE')
