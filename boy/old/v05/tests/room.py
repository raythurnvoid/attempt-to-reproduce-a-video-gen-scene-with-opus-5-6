"""The room through the film cameras. blender --python room.py -- <out folder> room <frame,frame> [height] [samples]"""
import math, os, sys, time
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(here, '..', 'film'), os.path.join(here, '..', '..', 'lib')]
import bpy, numpy as np, look as L, room, stage, light
out, poses, views, *rest = sys.argv[sys.argv.index('--') + 1:]
size, samples = int(rest[0]) if rest else 560, int(rest[1]) if len(rest) > 1 else 64
os.makedirs(out, exist_ok=True)
s = L.new_scene(); light.engine(s, samples)
s.render.use_motion_blur = False
s.render.resolution_x, s.render.resolution_y = size * 16 // 9, size
t = time.time()
for k in ('tiles', 'rug', 'wall', 'kitchen', 'sofa', 'tree', 'curtain'):
    getattr(room, k)(); print('ROOM', k, round(time.time() - t, 1), 's')
bpy.data.objects['tree_all'].location = (2.33, 8.5, 0)
tb = room.table(); bk = room.books(); bk.parent = tb
ch = room.chair()
light.daylight()
cam = L.link(bpy.data.objects.new('Cam', bpy.data.cameras.new('Cam'))); cam.data.sensor_width = 36.; cam.data.clip_end = 60; s.camera = cam
for v in views.split(','):
    f = int(v); stage.place(cam, stage.VIEWS[f])
    tb.location = (-.469, 3.732, 0) if f < 18 else (-.452, 3.90, 0)
    ch.location, ch.rotation_euler = ((1.42, 5.25, 0), (0, 0, math.radians(-38))) if f < 18 else ((1.23, 3.72, 0), (0, 0, math.radians(-52)))
    t = time.time(); s.render.filepath = f'{out}/room-{v}.png'; bpy.ops.render.render(write_still=True); print('FRAME', v, round(time.time() - t, 1), 's')
print('DONE')
