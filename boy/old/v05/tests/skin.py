"""The Boy's freckled skin. blender --python skin.py -- <out folder> [-quick]
1. skin_material() gives a real material, with freckles only when asked. 2. The Boy of the film has that material and freckles on nose and cheeks, none on the chin. 3. F053 rendered with and without them differs on the cheeks only by small dark spots.
-quick stops after 1. The off-switch off/freckle-helper.patch must make 1 fail."""
import os, sys, time
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(here, '..', 'film'), os.path.join(here, '..', '..', 'lib')]
import bpy
import numpy as np
import look as L
import cast, film, moves, person
from solid import points
out, *flags = sys.argv[sys.argv.index('--') + 1:]


def check(name, ok, note=''):
    print('CHECK', 'pass' if ok else 'FAIL', name, note)
    if not ok: raise SystemExit(7)


L.new_scene()
for who, look in cast.LOOK.items():
    m = person.skin_material(who + ' test skin', look.get('freckles', 0.))
    check(f'{who}: skin_material gives a material', isinstance(m, bpy.types.Material), type(m).__name__)
    dots = [n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeTexVoronoi']
    check(f'{who}: freckle nodes only when asked', bool(dots) == bool(look.get('freckles')), f'{len(dots)} Voronoi nodes, freckles {look.get("freckles", 0.)}')
if '-quick' in flags: print('DONE'); sys.exit()
os.makedirs(out, exist_ok=True)
f = film.Film((3,), ('boy',), False, True, 64); moves.flush(); s = f.scene
q = f.people['boy'].head
m = q.skin.material_slots[0].material
check('the Boy of the film wears the freckled skin', isinstance(m, bpy.types.Material) and any(n.bl_idname == 'ShaderNodeTexVoronoi' for n in m.node_tree.nodes), m.name)
a = q.skin.data.attributes['freckle'].data
v = np.empty(len(a)); a.foreach_get('value', v)
p = points(q.skin.data)
d = cast.BOY
near = lambda c, r: np.linalg.norm(p - np.array(c, float), axis=1) < r
nose, chin = v[near(d['nose_tip'][0], .02)].max(), v[near(d['chin'][0], .03)].max()
check('freckles on the nose, none on the chin', nose > .2 and chin < .02, f'nose {nose:.2f}, chin {chin:.2f}')
s.render.resolution_x, s.render.resolution_y, s.render.use_motion_blur = 1920, 1080, False
r = s.render; u, t0, w, h = 960, 200, 560, 660
r.use_border = r.use_crop_to_border = True
r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = u / 1920, (u + w) / 1920, 1 - (t0 + h) / 1080, 1 - t0 / 1080


def shoot(name):
    t = time.time(); r.filepath = f'{out}/{name}.png'; bpy.ops.render.render(write_still=True); print('FRAME', name, round(time.time() - t, 1), 's')
    i = bpy.data.images.load(r.filepath); c = np.empty(len(i.pixels), np.float32); i.pixels.foreach_get(c); bpy.data.images.remove(i)
    return c.reshape(-1, 4)[:, :3]


s.frame_set(53)
on = shoot('053')
v0 = v.copy(); a.foreach_set('value', np.zeros(len(a), np.float32)); q.skin.data.update_tag()
off = shoot('053-without')
a.foreach_set('value', v0.astype(np.float32))
k = (off - on).mean(-1) * 255
share = float((k > 6).mean())
check('the freckles show in the picture as small darker spots', .002 < share < .08 and k.max() > 14, f'{share * 100:.2f}% of the crop is more than 6 of 255 darker, most {k.max():.0f}')
print('DONE')
