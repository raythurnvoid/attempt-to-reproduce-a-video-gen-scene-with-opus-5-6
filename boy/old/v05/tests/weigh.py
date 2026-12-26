"""What takes the memory. blender --python weigh.py -- <frame> <who,who|none> [-nothings] [-light=N]: builds the film, lists the heaviest objects as they are rendered, renders one small picture and prints the memory after every step."""
import os, sys
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(here, '..', 'film'), os.path.join(here, '..', '..', 'lib')]; sys.path.append(here)
import bpy
from memo import memory
import film, moves
import look as L
frame, who, *flags = sys.argv[sys.argv.index('--') + 1:]
frame, who = int(frame), tuple(q for q in who.split(',') if q != 'none')
L.THIN = next((float(f[7:]) for f in flags if f.startswith('-light=')), 1.)
memory('start')
f = film.Film((next(s for s, (a, b) in moves.SHOTS.items() if a <= frame <= b),), who, '-nothings' not in flags, True, 4)
moves.flush()
memory('built')
s = f.scene
s.frame_set(frame)
g = bpy.context.evaluated_depsgraph_get()
memory('evaluated')
rows, many = {}, {}
for i in g.object_instances:
    o = i.object
    if not i.show_self or o.type not in ('MESH', 'CURVES') or o.hide_render: continue
    n = o.name.split('.')[0]
    many[n] = many.get(n, 0) + 1
    if n in rows: continue
    d = o.data
    rows[n] = ('hair points', sum(len(c.points) for c in ()) or len(d.points)) if o.type == 'CURVES' else ('triangles', len(d.loops) - 2 * len(d.polygons))
for n, (kind, c) in sorted(rows.items(), key=lambda r: -r[1][1])[:24]: print(f'HEAVY {n}: {c / 1000:.0f} thousand {kind}, used {many[n]} times')
for kind in ('triangles', 'hair points'): print('ALL', kind, round(sum(c for k, c in rows.values() if k == kind) / 1e6, 2), 'million')
for im in bpy.data.images: print('PICTURE', im.name, tuple(im.size), 'float' if im.is_float else 'byte')
s.render.resolution_x, s.render.resolution_y, s.render.filepath = 480, 270, os.path.join(bpy.app.tempdir, 'weigh.png')
bpy.ops.render.render(write_still=True)
memory('rendered')
print('DONE')
