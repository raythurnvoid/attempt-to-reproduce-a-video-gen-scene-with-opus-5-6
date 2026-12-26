"""Pictures from the film itself. blender --python film.py -- <out folder> <frame,frame> [height] [samples] [who,who] [-nohair] [-nothings] [-crop=u,v,w,h] [-pull=1] [-light=6] [-build] [-edit]
-build saves film.blend in the out folder and renders nothing. open.py renders from that file with much less memory. -edit also saves film-edit.blend, the same film with everything visible in the window."""
import os, sys, time
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(here, '..', 'film'), os.path.join(here, '..', '..', 'lib')]; sys.path.append(here)
import bpy
import film, moves
import look as L
from memo import memory
out, frames, *rest = sys.argv[sys.argv.index('--') + 1:]
flags = [r for r in rest if r.startswith('-')]; rest = [r for r in rest if not r.startswith('-')]
size, samples, who = int(rest[0]) if rest else 540, int(rest[1]) if len(rest) > 1 else 48, tuple(q for q in rest[2].split(',') if q != 'none') if len(rest) > 2 else ('mum', 'boy', 'dad', 'bird')
frames = [int(f) for f in frames.split(',')]
shots = tuple(sorted({next(s for s, (a, b) in moves.SHOTS.items() if a <= f <= b) for f in frames}))
os.makedirs(out, exist_ok=True); t = time.time()
L.THIN = next((float(r[7:]) for r in flags if r.startswith('-light=')), 1.)
film.Film.pull = next((float(r[6:]) for r in flags if r.startswith('-pull=')), None)
f = film.Film(shots, who, '-nothings' not in flags, '-nohair' not in flags, samples); moves.flush(); s = f.scene
print('FILM built in', round(time.time() - t, 1), 's')
s.render.resolution_x, s.render.resolution_y = size * 16 // 9, size
s.render.use_motion_blur = '-blur' in flags
for c in flags:
    if c.startswith('-crop='):
        u, v, w, h = map(float, c[6:].split(',')); r = s.render
        r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = u / 1920, (u + w) / 1920, 1 - (v + h) / 1080, 1 - v / 1080
memory('built')
for n in frames if '-build' not in flags else ():
    t = time.time(); s.frame_set(n); s.render.filepath = f'{out}/{n:03d}.png'; bpy.ops.render.render(write_still=True); print('FRAME', n, round(time.time() - t, 1), 's')
if '-edit' in flags: bpy.ops.wm.save_as_mainfile(filepath=f'{out}/film-edit.blend', copy=True)
if '-build' in flags:
    for o in bpy.data.objects: o.hide_viewport = o.type not in ('CAMERA', 'EMPTY', 'LIGHT', 'ARMATURE')  # so that Blender does not work out everything twice, once for the screen and once for the picture
    bpy.ops.wm.save_as_mainfile(filepath=f'{out}/film.blend')
memory('end')
print('DONE')
