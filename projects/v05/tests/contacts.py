"""How far things are from the floor in the finished shapes. blender --python contacts.py -- <out.json> <frames>: builds shots 1, 4 and 6 without hair and measures the lowest point of feet, hands, slippers and things. Millimetres over the floor or the rug, below 0 = inside it."""
import json, os, sys
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(here, '..', 'film'), os.path.join(here, '..', '..', 'lib')]; sys.path.append(here)
import bpy
import numpy as np
from memo import memory
import film, moves, room
import look as L
out, frames = sys.argv[sys.argv.index('--') + 1:][:2]
frames = [int(v) for v in frames.split(',')]
L.THIN = 6.
f = film.Film(tuple(sorted({moves.shot_of(n) if hasattr(moves, 'shot_of') else next(k for k, (a, b) in moves.SHOTS.items() if a <= n <= b) for n in frames})), ('mum', 'boy', 'dad', 'bird'), True, False, 4)
moves.flush()
x0, x1, y0, y1 = room.RUG
corner = [np.array(room.lie(x, y)) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]


def on_rug(p):
    ok = np.ones(len(p), bool)
    for a, b in zip(corner, corner[1:] + corner[:1]):
        d = b - a
        ok &= d[0] * (p[:, 1] - a[1]) - d[1] * (p[:, 0] - a[0]) > 0
    return ok


HIGH = .0095  # the top of the rug loops
WATCH = {'Dad palm L': 'dad_sit_hand_L', 'Dad palm R': 'dad_sit_hand_R', 'Dad slipper L': 'dad_sit_slipper_L', 'Dad slipper R': 'dad_sit_slipper_R', 'Dad jeans': 'dad_sit_jeans', 'penguin foot L': 'Pip_foot_L', 'penguin foot R': 'Pip_foot_R', 'star': 'star', 'box': 'box', 'tinsel': 'lap_tinsel', 'tinsel loop': 'loop_tinsel', 'balls': 'ball_', 'garland': 'fir_garland', 'chair': 'chair', 'table': 'table', 'car': 'car', 'leg lights': 'leg_lights'}


def lowest(obs, g):
    best = None
    for o in obs:
        if o.type != 'MESH' or o.hide_render: continue
        e = o.evaluated_get(g)
        me = e.to_mesh()
        if not len(me.vertices): e.to_mesh_clear(); continue
        c = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', c)
        m = np.array(e.matrix_world)
        p = c.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
        h = p[:, 2] - np.where(on_rug(p[:, :2]), HIGH, 0.)
        i = int(h.argmin())
        if best is None or h[i] < best[0]: best = (float(h[i]), p[i].round(3).tolist(), o.name, int((h < .002).sum()))
        e.to_mesh_clear()
    return best


rows = {}
for n in frames:
    f.scene.frame_set(n)
    g = bpy.context.evaluated_depsgraph_get()
    rows[n] = {}
    for name, start in WATCH.items():
        obs = [o for o in bpy.data.objects if o.name.startswith(start)]
        obs = {c for o in obs for c in (o, *o.children_recursive)}
        r = lowest(obs, g)
        rows[n][name] = r
        if r: print('CONTACT', n, name.ljust(15), f'{r[0] * 1000:7.1f} mm', r[1], r[2], 'points near the floor:', r[3])
json.dump(rows, open(out, 'w'))
memory('end')
