"""Writes the film's camera and the Boy's head place for the test frames. blender --python dump.py -- <code folder>/v05 <out.json>"""
import json, os, sys
sys.dont_write_bytecode = True
code, out = sys.argv[sys.argv.index('--') + 1:]
sys.path[:0] = [os.path.join(code, 'film'), os.path.join(code, '..', 'lib')]
import bpy, film, moves
f = film.Film((3, 6), ('boy',), False, False, 4); moves.flush(); s = f.scene
b = f.people['boy']; r = b.head.root; rows = {}
for n in [53, 60, 70, *range(251, 302)]:
    s.frame_set(n); c = s.camera; d = c.data
    rows[n] = dict(cam=[list(q) for q in c.matrix_world], lens=d.lens, sensor=d.sensor_width, shift=[d.shift_x, d.shift_y], head=[list(q) for q in r.matrix_world],
                   face={k: float(r[k]) for k in b.head.CONTROLS})
json.dump(rows, open(out, 'w'), indent=1)
for o in bpy.data.objects:
    if o.type == 'LIGHT': print('LAMP', o.name, o.data.type, [round(v, 2) for v in o.matrix_world.translation], round(o.data.energy, 1), [round(v, 2) for v in o.data.color])
print('RES', s.render.resolution_x, s.render.resolution_y, s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure)
print('DONE')
