"""Render the chosen global frames inside Blender."""
import bpy
import sys
from pathlib import Path

folder, engine, size, frames = sys.argv[sys.argv.index('--') + 1:]
scene = bpy.context.scene
scene.render.engine = {
    'eevee': 'BLENDER_EEVEE', 'workbench': 'BLENDER_WORKBENCH',
    'optix': 'CYCLES', 'cpu': 'CYCLES'
}[engine]
if engine == 'optix':
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.refresh_devices()
    for device in prefs.devices:
        device.use = device.type == 'OPTIX'
    active = [d.name for d in prefs.devices if d.use]
    if not active:
        raise RuntimeError('No OptiX device. Choose cpu or eevee.')
    print('OptiX enabled:', active, flush=True)
    scene.cycles.device = 'GPU'
elif engine == 'cpu':
    scene.cycles.device = 'CPU'

scene.render.resolution_x, scene.render.resolution_y = (640, 360) if size == 'draft' else (1920, 1080)
scene.render.resolution_percentage = 100
scene.render.fps, scene.render.fps_base = 25, 1
scene.render.image_settings.media_type = 'IMAGE'
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGB'
scene.render.image_settings.color_depth = '8'
scene.render.image_settings.compression = 15
for frame in map(int, frames.split(',')):
    scene.frame_set(frame)
    scene.render.filepath = str(Path(folder) / f'{frame:03}.png')
    bpy.ops.render.render(write_still=True)
