"""Opens saved files with nothing else and checks that the Boy's face can still be edited. blender --python check.py -- <file.blend> ...
For each pose number on the head it reads how far the finished skin moves and how open mouth and eyes are."""
import sys, bpy, numpy as np
bad = 0
for path in sys.argv[sys.argv.index('--') + 1:]:
    bpy.ops.wm.open_mainfile(filepath=path, use_scripts=False)
    skin, root = bpy.data.objects['boy_skin'], bpy.data.objects['boy_head']
    skin.hide_viewport = root.hide_viewport = False
    keys = [k.name for k in skin.data.shape_keys.key_blocks]
    print('FILE', path.split('/')[-2] + '/' + path.split('/')[-1], '| points', len(skin.data.vertices), '| four-sided', sum(len(p.vertices) == 4 for p in skin.data.polygons), 'of', len(skin.data.polygons), '| changes', [m.type for m in skin.modifiers], '| shapes', keys)
    print('IMAGES', [i.name for i in bpy.data.images if i.type == 'IMAGE'], '| linked files', len(bpy.data.libraries))
    broken = [d.data_path for o in (skin.data.shape_keys,) for d in o.animation_data.drivers if not d.driver.is_valid]
    if broken: bad += 1; print('BROKEN drivers', broken)
    root.animation_data_clear()
    def points(**kw):
        for k in ('up', 'oh', 'shut', 'smile', 'onset', 'laugh'): root[k] = float(kw.get(k, 0))
        root.update_tag(); bpy.context.view_layer.update()
        e = skin.evaluated_get(bpy.context.evaluated_depsgraph_get()); m = e.to_mesh(); a = np.empty(len(m.vertices) * 3, np.float32); m.vertices.foreach_get('co', a); e.to_mesh_clear(); return a.reshape(-1, 3)
    calm = points()
    for k in ('up', 'oh', 'shut', 'smile', 'onset', 'laugh'):
        d = np.linalg.norm(points(**{k: 1}) - calm, axis=1) * 1000
        print('POSE', k, 'moves', int((d > .5).sum()), 'of', len(d), 'points, most', round(float(d.max()), 1), 'mm')
        if d.max() < 2: bad += 1; print('BROKEN pose', k)
print('RESULT', 'fail' if bad else 'pass')
if bad: raise SystemExit(7)
