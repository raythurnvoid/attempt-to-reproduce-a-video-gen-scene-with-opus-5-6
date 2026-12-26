"""The corner mark: two editable words and a small penguin of a few tapered strokes on a white edge. Only its place and size are measured (about 215 x 110 pixels at the top right)."""
import math
import bpy
import numpy as np
import look as L
from head import A
from solid import curve

PX = .001  # one picture pixel in this small scene
WHITE, BLACK, RED, BLUE, DEEP = (4.2, 4.2, 4.6), (.012, .010, .010), (.86, .008, .003), (.012, .16, .62), (.006, .006, .20)


def flat(name, color, top=None, middle=0., reach=1.):
    """One plain colour, or with top: that colour in the middle of the word and the first colour at both ends."""
    m = bpy.data.materials.new(name)
    t = m.node_tree
    t.nodes.clear()
    n = L.Nodes(t)
    e = n.add('ShaderNodeEmission', {'Color': (*color, 1), 'Strength': 1.})
    if top:
        g = n.add('ShaderNodeSeparateXYZ', {0: n.add('ShaderNodeNewGeometry').outputs['Position']}).outputs[0]
        d = n.add('ShaderNodeMath', {0: n.add('ShaderNodeMath', {0: g, 1: middle}, operation='SUBTRACT').outputs[0]}, operation='ABSOLUTE').outputs[0]
        k = n.add('ShaderNodeMapRange', {'Value': d, 'From Min': reach, 'From Max': reach * .15}, interpolation_type='SMOOTHSTEP').outputs[0]
        t.links.new(n.add('ShaderNodeMix', {'Factor': k, 'A': (*color, 1), 'B': (*top, 1)}, data_type='RGBA').outputs['Result'], e.inputs['Color'])
    o = n.add('ShaderNodeOutputMaterial')
    t.links.new(e.outputs[0], o.inputs[0])
    return m


def build():
    """A scene of its own: orthographic camera, clear background, the same picture size as the film."""
    s = bpy.data.scenes.new('Corner mark')
    s.render.film_transparent = True
    s.render.resolution_x, s.render.resolution_y = 1920, 1080
    s.render.engine = 'CYCLES'
    s.cycles.samples, s.cycles.device, s.cycles.use_adaptive_sampling, s.cycles.pixel_filter_type, s.cycles.filter_width = 64, 'GPU', False, 'BLACKMAN_HARRIS', 1.9
    link = lambda o: (s.collection.objects.link(o), o)[1]
    c = link(bpy.data.objects.new('Mark camera', bpy.data.cameras.new('Mark camera')))
    c.data.type, c.data.ortho_scale, c.location = 'ORTHO', 1920 * PX, (0, 0, 2)
    s.camera = c
    at = lambda u, v, z=0.: ((u - 960) * PX, (540 - v) * PX, z)
    mats = dict(white=flat('Mark white', WHITE), black=flat('Mark black', BLACK), red=flat('Mark red', RED), blue=flat('Mark blue', DEEP, BLUE, at(1772, 0)[0], 72 * PX), line=flat('Mark line', DEEP))

    view = s.view_layers[0]

    def form(name, co, faces, mats_, index=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata(np.round(co, 7).tolist(), [], faces)
        for m in mats_: me.materials.append(m)
        if index is not None: me.polygons.foreach_set('material_index', index)
        return link(bpy.data.objects.new(name, me))

    def discs(name, p, r, mats_, index=None, n=28):
        """Round spots along an edge: together they make it wider with round corners."""
        a = np.linspace(0, 2 * math.pi, n, endpoint=False)
        co = (p[:, None] + np.stack([np.cos(a), np.sin(a), 0 * a], -1)[None] * r).reshape(-1, 3)
        return form(name, co, (np.arange(len(p))[:, None] * n + np.arange(n)[None]).tolist(), mats_, index)

    def word(text, u, v, tall, long, mats_, fat, edge, name, colors=None, turn=1.6):
        """Letters of the font inside Blender with round corners, on a white edge. u, v: left end of the base line, tall: height of a capital, long: width of the word, all in picture pixels.
        The text object stays in the scene, hidden, for later changes."""
        def make(t):
            cu = bpy.data.curves.new(name, 'FONT')
            cu.body, cu.size, cu.space_character, cu.resolution_u, cu.fill_mode, cu.dimensions = t, 1., .97, 8, 'FRONT', '2D'
            o = link(bpy.data.objects.new(name + ' text', cu))
            view.update()
            return o, cu
        o, cu = make(text[0])
        cap = max(p[1] for p in o.bound_box)
        bpy.data.objects.remove(o)
        o, cu = make(text)
        for m in mats_: cu.materials.append(m)
        for i, k in enumerate(colors or []): cu.body_format[i].material_index = k
        o.hide_render = True
        me = bpy.data.meshes.new_from_object(o)
        co = A([q.co[:] for q in me.vertices])
        size = tall * PX / cap
        x0, x1 = co[:, 0].min(), co[:, 0].max()
        a = math.radians(turn)
        x, y = (co[:, 0] - x0) * long * PX / (x1 - x0), co[:, 1] * size
        o.location, o.rotation_euler, o.scale = at(u, v), (0, 0, a), (long * PX / (x1 - x0), size, 1.)
        p = np.stack([x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), 0 * x + .02], -1) + A(at(u, v))
        faces, inks = [list(q.vertices) for q in me.polygons], [q.material_index for q in me.polygons]
        form(name, p, faces, mats_, inks)
        used = {}
        for q, ink in zip(faces, inks):
            for i, j in zip(q, q[1:] + q[:1]): used.setdefault((min(i, j), max(i, j)), []).append(ink)
        rim = [(i, j, k[0]) for (i, j), k in used.items() if len(k) == 1]  # an edge with one face is the outline of a letter
        spots, ink = [], []
        for i, j, k in rim:
            m = max(1, math.ceil(np.linalg.norm(p[j] - p[i]) / (.7 * PX)))
            spots += [p[i] + (p[j] - p[i]) * t / m for t in range(m)]
            ink += [k] * m
        discs(name + ' corners', A(spots), fat * PX, mats_, ink)
        discs(name + ' edge', A(spots)[::3] - A(0, 0, .02), edge * PX, [mats['white']])
    for text, u, v, tall, long, inks, col in (('Kinder', 1677, 88, 38, 143, [mats['black'], mats['red']], [0, 1, 1, 1, 1, 1]), ('P\u0131ngu\u0131', 1679, 133.5, 38, 156, [mats['blue']], None)):
        word(text, u, v, tall, long, inks, 2.3, 10.5, 'Mark ' + text, col)

    def stroke(name, rows, mat, z, more=0.):
        """A tapered stroke. rows: picture place and half width in pixels."""
        cu = bpy.data.curves.new(name, 'CURVE')
        cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u, cu.use_fill_caps = '3D', PX, 5, 12, True
        sp = cu.splines.new('BEZIER')
        sp.bezier_points.add(len(rows) - 1)
        for b, (u, v, r) in zip(sp.bezier_points, rows):
            b.co, b.radius, b.handle_left_type, b.handle_right_type = at(u, v), r + more, 'AUTO', 'AUTO'
        o = link(bpy.data.objects.new(name, cu))
        o.scale, o.location = (1, 1, .001), (0, 0, z)
        cu.materials.append(mat)
        return o
    # the penguin in a box of 1 x 1: a round head, the back as one side of an egg, a short beak, a flipper and an eye. Only the box is placed on the picture
    u0, v0, w, h = 1827, 55, 50, 88
    arc = lambda c, r, a0, a1, wide: [(u0 + (c[0] + r[0] * math.cos(math.radians(a))) * w, v0 + (1 - c[1] - r[1] * math.sin(math.radians(a))) * h, q) for a, q in zip(np.linspace(a0, a1, len(wide)), wide)]
    back = arc((.48, .84), (.27, .13), 175, 40, (1.4, 2.6, 3.6)) + arc((.34, .42), (.58, .46), 42, -66, (4.3, 4.9, 4.5, 3.8, 2.6))
    for i, rows in enumerate((back,)):
        stroke(f'Mark penguin {i}', rows, mats['line'], .03)
        p = curve(A(rows), 60)
        for r in np.unique(np.round(p[:, 2])): discs(f'Mark penguin edge {i} {r:.0f}', A([at(*q[:2]) for q in p[np.round(p[:, 2]) == r]]), (r + 6.5) * PX, [mats['white']])
    stroke('Mark penguin body', arc((.42, .46), (.10, .34), 90, -90, (11., 16., 18., 15., 9.)), mats['white'], .0)
    stroke('Mark penguin neck', [(u0 - .16 * w, v0 + .36 * h, 11.), (u0 + .30 * w, v0 + .36 * h, 15.)], mats['white'], .0)
    stroke('Mark penguin face', [(u0 + .20 * w, v0 + .20 * h, 8.), (u0 + .62 * w, v0 + .22 * h, 13.)], mats['white'], .0)
    # filled shapes: the beak, the raised flipper that is also the accent of the last letter, the eye with its light
    spot = lambda x, y, z=.03: A(at(u0 + x * w, v0 + y * h, z))
    fill = lambda name, rows: form('Mark penguin ' + name, curve(A([spot(*q) for q in rows + rows[:1]]), 60)[:-1], [list(range(59))], [mats['line']])
    fill('beak', [(.25, .085), (.08, .135), (-.12, .175), (.08, .195), (.20, .235), (.27, .25), (.25, .17)])
    fill('flipper', [(-.20, .525), (-.12, .44), (.02, .375), (.16, .35), (.20, .355), (.18, .42), (.12, .515), (-.06, .54)])
    discs('Mark penguin eye', spot(.45, .150)[None], 2.6 * PX, [mats['line']])
    discs('Mark penguin eye light', spot(.435, .143, .034)[None], .9 * PX, [mats['white']])
    return s
