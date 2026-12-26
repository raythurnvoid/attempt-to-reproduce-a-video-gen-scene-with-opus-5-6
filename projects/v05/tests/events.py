"""When things really happen in the film, measured on the built scene, for the sound check. blender --python events.py -- <out.json>: builds all shots without hair and reads bones, keys and distances frame by frame."""
import json, os, sys
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(here, '..', 'film'), os.path.join(here, '..', '..', 'lib')]; sys.path.append(here)
import bpy
import numpy as np
from memo import memory
import film, moves
import look as L
out = sys.argv[sys.argv.index('--') + 1]
L.THIN = 6.
f = film.Film((1, 2, 3, 4, 5, 6), ('mum', 'boy', 'dad', 'bird', 'walker') if hasattr(film.Film, 'walker') else ('mum', 'boy', 'dad', 'bird'), True, False, 4)
moves.flush()
s = f.scene
bird, star = f.pip, f.set['star']
rows = {k: [] for k in ('foot_L', 'foot_R', 'star', 'tips', 'camera', 'beak', 'glow', 'jaw_mum', 'jaw_boy', 'jaw_dad', 'lid_mum', 'lid_boy', 'lid_dad', 'box')}
for n in range(302):
    s.frame_set(n)
    g = bpy.context.evaluated_depsgraph_get()
    place = lambda o: [round(v, 5) for v in o.evaluated_get(g).matrix_world.translation]
    for t in 'LR': rows['foot_' + t].append(place(bird.foot[t]))
    rows['star'].append(place(star)); rows['box'].append(place(f.set['box']))
    r = bird.rig.evaluated_get(g)
    a, b = (r.matrix_world @ r.pose.bones['flip_c_' + t].tail for t in 'LR')
    rows['tips'].append(round((a - b).length, 5))
    rows['camera'].append(place(s.camera) + [round(s.camera.data.evaluated_get(g).lens, 3)])
    rows['beak'].append(round(bird.root.evaluated_get(g)['beak'], 4))
    rows['glow'].append(round(max(o.evaluated_get(g).get('glow', 0.) for o in f.glows), 4))
    for k in ('mum', 'boy', 'dad'):
        e = f.people[k].head.root.evaluated_get(g)
        rows['jaw_' + k].append(round(e['jaw'], 4)); rows['lid_' + k].append(round(e['lid_L'], 4))
json.dump(rows, open(out, 'w'))
memory('end')
print('EVENTS', len(rows['tips']))
