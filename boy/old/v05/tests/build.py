"""Builds shots of the film and draws them with the simple Workbench view: places, sizes and motion, no light. It needs little memory.
blender --python build.py -- <out folder> <frame,frame> [height] [who,who or none] [-hair] [-nothings] [-bare] [-lay] [-pull=1]
-bare: a flat rug and no tree. They are thousands of copies and need most of the memory here.
-lay: also prints how high the hands of Mum and the Boy are over the table top, in mm (below 0 = inside it), and which part of each hand is over the table."""
import os, sys, time
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(here, '..', 'film'), os.path.join(here, '..', '..', 'lib')]
import bpy
import film, moves
out, frames, *rest = sys.argv[sys.argv.index('--') + 1:]
flags = [r for r in rest if r.startswith('-')]; rest = [r for r in rest if not r.startswith('-')]
size = int(rest[0]) if rest else 540
who = tuple(w for w in rest[1].split(',') if w != 'none') if len(rest) > 1 else ('mum', 'boy', 'dad', 'bird')
frames = [int(f) for f in frames.split(',')]
shots = tuple(sorted({next(s for s, (a, b) in moves.SHOTS.items() if a <= f <= b) for f in frames}))
os.makedirs(out, exist_ok=True); t = time.time()
if '-bare' in flags:
    import room
    room.tree = lambda: room.group('tree_all', [])
    room.rug = lambda: room.group('rug_all', [film.L.mesh_object('rug_flat', [(*room.lie(x, y), .008) for x, y in ((room.RUG[0], room.RUG[2]), (room.RUG[1], room.RUG[2]), (room.RUG[1], room.RUG[3]), (room.RUG[0], room.RUG[3]))], [(0, 1, 2, 3)], material=room.plain('Rug flat', '#8f735c', .95))])
film.Film.pull = next((float(r[6:]) for r in flags if r.startswith('-pull=')), None)
f = film.Film(shots, who, '-nothings' not in flags, '-hair' in flags, 16); moves.flush(); s = f.scene
print('BUILD of shots', shots, 'took', round(time.time() - t, 1), 's,', len(bpy.data.objects), 'objects')
s.render.engine = 'BLENDER_WORKBENCH'; s.compositing_node_group = None; s.render.use_motion_blur = False
v = s.display.shading; v.light, v.color_type, v.show_shadows, v.show_cavity = 'STUDIO', 'MATERIAL', False, True
s.view_settings.view_transform, s.view_settings.look = 'Standard', 'None'
s.render.resolution_x, s.render.resolution_y = size * 16 // 9, size
for m in bpy.data.materials:  # the plain view shows one colour per material
    b = next((n for n in m.node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'), None) if m.node_tree else None
    if b: m.diffuse_color = (*[min(1., max(.0, c)) ** .6 for c in b.inputs['Base Color'].default_value[:3]], 1.)


def lay(n):
    import numpy as np
    g, top = bpy.context.evaluated_depsgraph_get(), np.array(bpy.data.objects['table_top'].matrix_world.inverted())
    half = np.abs(np.array(bpy.data.objects['table_top'].bound_box)).max(0)
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.hide_render or not o.name.startswith(('mum_', 'boy_')) or not any(k in o.name for k in ('_hand_', '_second_')): continue
        e = o.evaluated_get(g); me = e.to_mesh(); p = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', p); m = top @ np.array(e.matrix_world)
        q = p.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]; e.to_mesh_clear()
        on = (np.abs(q[:, :2]) < half[:2]).all(1); h = (q[:, 2] - half[2]) * 1000
        w = np.array(o.matrix_world)[:3, 3]
        print('LAY', n, o.name.ljust(24), 'over the table', f'{on.mean() * 100:3.0f} %', f'lowest there {h[on].min():6.1f} mm, highest {h[on].max():6.1f}' if on.any() else 'none', 'at', w.round(3).tolist(), 'from the back edge', f'{(half[1] - q[:, 1].max()) * 1000:.0f} .. {(half[1] - q[:, 1].min()) * 1000:.0f} mm', flush=True)


for n in frames:
    t = time.time(); s.frame_set(n); s.render.filepath = f'{out}/{n:03d}.png'; bpy.ops.render.render(write_still=True); lay(n) if '-lay' in flags else None; print('FRAME', n, round(time.time() - t, 1), 's')
print('DONE')
