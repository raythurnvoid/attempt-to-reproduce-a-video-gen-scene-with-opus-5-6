"""The corner mark alone, large, on grey. blender --python mark.py -- <out.png>"""
import pathlib
import sys
sys.dont_write_bytecode = True
home = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = map(str, (home / 'film', home.parent / 'lib'))
import bpy
import mark

scene = mark.build()
bpy.context.window.scene = scene
grey = scene.world = bpy.data.worlds.new('grey')
grey.node_tree.nodes['Background'].inputs[0].default_value = (.25, .22, .21, 1)
scene.render.film_transparent = False
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Base Contrast'
box = dict(border_min_x=1650 / 1920, border_max_x=1910 / 1920, border_min_y=1 - 160 / 1080, border_max_y=1 - 30 / 1080, use_border=True, use_crop_to_border=True)
for name, value in box.items():
    setattr(scene.render, name, value)
scene.render.filepath = sys.argv[-1]
bpy.ops.render.render(write_still=True)
print('DONE')
