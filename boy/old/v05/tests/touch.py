"""Do things that should touch really touch, and do bodies stay out of each other? Reads a saved film file and measures the finished shapes.
blender --python touch.py -- <film.blend> <out.json> [-break=star] [-break=box]
gap: smallest distance between two things in mm. deep: how far points of the first thing lie inside the second one.
-break makes one fault on purpose in memory only: star = the star floats 60 mm higher, box = the box floats 60 mm higher. The test has to fail then."""
import json
import os
import sys
sys.dont_write_bytecode = True
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

words = sys.argv[sys.argv.index('--') + 1:]
fault = next((w[7:] for w in words if w.startswith('-break=')), None)
source, target = [w for w in words if w[0] != '-']
bpy.ops.wm.open_mainfile(filepath=source, use_scripts=False)
film, things = bpy.context.scene, bpy.data.objects
if fault in ('star', 'box'):
    for o in list(things[fault].children): o.location.z += .06 / things[fault].scale[2]
    if things[fault].type == 'MESH': things[fault].data.transform(__import__('mathutils').Matrix.Translation((0, 0, .06)))
used = {}


def form(names, frame):
    """Points and faces of a few objects in the world at a frame. names: starts of object names."""
    if film.frame_current != frame: film.frame_set(frame); used.clear()
    if names not in used:
        g, P, F, n = bpy.context.evaluated_depsgraph_get(), [], [], 0
        for o in things:
            if o.type != 'MESH' or not o.name.startswith(names) or o.hide_render: continue
            e = o.evaluated_get(g)
            me = e.to_mesh()
            if len(me.vertices):
                p = np.empty(len(me.vertices) * 3)
                me.vertices.foreach_get('co', p)
                m = np.array(e.matrix_world)
                P.append(p.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3])
                F += [[v + n for v in q.vertices] for q in me.polygons]
                n += len(me.vertices)
            e.to_mesh_clear()
        if not P: raise ValueError(f'nothing visible named {names} at F{frame}')
        P = np.concatenate(P)
        used[names] = P, BVHTree.FromPolygons([Vector(v) for v in P], F)
    return used[names]


def meet(a, b, frame, reach=.05):
    """gap and deep in mm between two groups of objects."""
    p, tree = form(a, frame)[0], form(b, frame)[1]
    gap, deep = reach, 0.
    for v in p[::max(1, len(p) // 9000)]:
        at, normal, _, d = tree.find_nearest(Vector(v), reach)
        if at is None: continue
        gap = min(gap, d)
        if (Vector(v) - at).dot(normal) < 0: deep = max(deep, d)
    return gap * 1000, deep * 1000


rows, wrong = [], []


def expect(what, frames, a, b, most_gap, most_deep):
    a, b = (tuple(v) if isinstance(v, list) else (v,) for v in (a, b))
    found = {f: meet(a, b, f) for f in frames}
    bad = [f for f, (g, d) in found.items() if (most_gap is not None and g > most_gap) or (most_deep is not None and d > most_deep)]
    rows.append(dict(what=what, ok=not bad, bad=bad, gap={f: round(g, 1) for f, (g, _) in found.items()}, deep={f: round(d, 1) for f, (_, d) in found.items()}))
    if bad: wrong.append(what)
    print('BAD ' if bad else 'OK  ', what, 'gap', rows[-1]['gap'], 'deep', rows[-1]['deep'])


expect('his right hand holds the box while he walks', (0, 3, 6), 'dad_walk_hand_R', 'box_', 4, None)
expect('his left hand holds the box while he walks', (0, 3, 6), 'dad_walk_hand_L', 'box_', 4, None)
expect('the penguin holds the star, shot 4', (197, 201, 205), ['Pip_flipper'], 'star', 12, None)
expect('the penguin holds the star, shot 5', (206, 212, 218, 224, 229), ['Pip_flipper'], 'star', 12, None)
expect('the star sits in his hair', (232, 240, 250, 251, 260, 276, 290, 301), 'star_cone', 'dad_skin', 40, 6)
expect('no flipper goes into his head', (222, 226, 229, 231, 233, 235, 238, 242), ['Pip_flipper'], 'dad_skin', None, 2)
expect('the clap: both flippers meet', (276, 284, 291, 299), 'Pip_flipper_L', 'Pip_flipper_R', 10, 12)
expect('Mum: hands lie on the table at the end', (262, 276, 290, 301), ['mum_hold_hand', 'mum_hold_second'], 'table_top', 25, 4)
expect('the Boy: hands lie on the table at the end', (262, 276, 290, 301), ['boy_hold_hand', 'boy_hold_second'], 'table_top', 45, 4)
expect('the Boy writes: hand near the table', (0, 8, 17, 120), 'boy_hold_hand_R', 'table_top', 45, 4)
expect('the string lies on his chest', (120, 276), ['dad_lights_0_wire', 'dad_lights_1_wire'], 'dad_sit_sweater', 4, 6)
expect('his palms press on the floor or rug', (85, 120, 276), 'dad_sit_hand', ['floor', 'rug_base'], 16, 8)
json.dump(dict(file=os.path.basename(source), fault=fault, rows=rows, wrong=wrong), open(target, 'w'), indent=1)
print('TOUCH', 'FAILED ' + '; '.join(wrong) if wrong else f'ok, {len(rows)} checks')
sys.stdout.flush()
if wrong: os._exit(3)
