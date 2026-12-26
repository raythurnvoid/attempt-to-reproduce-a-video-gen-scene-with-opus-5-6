"""Pictures from a saved film file. blender --python open.py -- <film.blend> <out folder> <frame,frame> [height] [samples] [-blur]. Nothing is built here: only what the file holds."""
import os
import sys
import time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.split(os.path.abspath(__file__))[0])
import bpy
from memo import memory

words = sys.argv[sys.argv.index('--') + 1:]
blur = '-blur' in words
plain = [w for w in words if w[0] != '-']
height, samples = (int(v) for v in (plain[3:5] + ['540', '48'][len(plain) - 3:]))

memory('start')
bpy.ops.wm.open_mainfile(filepath=plain[0], use_scripts=False)
card = bpy.context.preferences.addons['cycles'].preferences
card.compute_device_type = 'OPTIX'
card.get_devices()
for device in card.devices:
    device.use = device.type == card.compute_device_type
memory('opened')

film = bpy.context.scene
film.cycles.samples = samples
film.cycles.denoising_use_gpu = True
picture = film.render
picture.compositor_device = 'GPU'
picture.resolution_y = height
picture.resolution_x = height * 16 // 9
picture.use_motion_blur = blur
print('DENOISER', film.cycles.denoiser, 'on the card' if film.cycles.denoising_use_gpu else 'on the processor')
os.makedirs(plain[1], exist_ok=True)
for number in plain[2].split(','):
    begin = time.monotonic()
    film.frame_start = film.frame_end = int(number)
    picture.filepath = os.path.join(plain[1], '###.png')
    bpy.ops.render.render(animation=True)
    print('FRAME', int(number), f'{time.monotonic() - begin:.1f} s')
    memory(f'frame {int(number)}')
print('DONE')
