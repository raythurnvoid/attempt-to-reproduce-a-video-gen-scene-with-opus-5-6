"""Make a generic test scene. Run only inside Blender."""
import bpy
import sys
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.world = bpy.data.worlds.new("Sky")
scene.world.color = (0.18, 0.21, 0.29)
scene.render.fps = 25
scene.frame_start, scene.frame_end = 0, 301
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = 100
scene.display.render_aa = 'OFF'
scene.display.shading.light = 'STUDIO'
scene.display.shading.color_type = 'MATERIAL'
scene.cycles.samples = 4
scene.eevee.taa_render_samples = 8

def paint(name, color):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*color, 1)
    bpy.context.object.data.materials.append(mat)

bpy.ops.object.camera_add(location=(0, -10, 4))
scene.camera = bpy.context.object
scene.camera.rotation_euler = (Vector((0, 0, 1.4)) - scene.camera.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.light_add(type='AREA', location=(-2, -2, 6))
bpy.context.object.data.energy = 600
bpy.context.object.data.shape = 'DISK'
bpy.context.object.data.size = 4
bpy.ops.mesh.primitive_cube_add(location=(0,0,-0.1), scale=(4,2,0.1))
paint('Base', (0.04,0.25,0.36))
bpy.ops.mesh.primitive_uv_sphere_add(radius=0.46)
paint('Ball', (0.96,0.26,0.035))
ball = bpy.context.object
bpy.ops.object.shade_smooth()
for frame in range(302):
    # Contact at 25, 75, 125, 175, 225 and 275.
    t = (frame % 50 - 25) / 25
    ball.location = (frame / 60 - 2.5, 0, 0.46 + 2.2 * (2 * abs(t) - t * t))
    ball.keyframe_insert(data_path='location', frame=frame)
scene.frame_set(0)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
