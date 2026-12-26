"""The penguin slippers: thick plush shoes with a penguin face on the toes and a small red cap. Slipper space: heel at 0, toes to -Y, sole on z = 0."""
import math
import bpy
import numpy as np
import look as L
from head import A, bump, ease, egg, join, limb, unit
from solid import joins, mesh, surface

hexa = lambda c: A(L.linear(c))


def outline(p, grow=0.):
    """Distance to the sole's edge, seen from above."""
    q = p[:, :2] * A(1, 1)
    a = np.linalg.norm((q - A(0, -.045)) / A(.024 + grow, .040 + grow), axis=1)
    b = np.linalg.norm((q - A(.004, -.185)) / A(.044 + grow, .062 + grow), axis=1)
    c = limb(np.stack([q[:, 0], q[:, 1], 0 * q[:, 0]], -1), (0, -.045, 0), (.004, -.185, 0), .024 + grow, .042 + grow)
    return joins(.02, (a - 1) * .045, (b - 1) * .062, c)


def plush(p):
    head = egg(p, (.004, -.180, .058), (.069, .078, .061))
    for e in (-1, 1): head = join(head, egg(p, (e * .068, -.115, .040), (.013, .042, .025)), .008)  # small wings at the sides
    back = joins(.02, egg(p, (0, -.055, .034), (.050, .062, .030)), limb(p, (0, -.040, .03), (.004, -.15, .040), .040, .046))
    hole = egg(p, (0, -.055, .070), (.034, .060, .046))
    f = join(head, back, .025)
    f = -join(-f, hole, .014)
    return -join(-f, p[:, 2] - .010, .010)


def coat(ob, count, size, seed, mat, lay=(0, .5, -.4), color=None):
    """Short plush fibres on a mesh with colour from its points."""
    pts, no, uv = L.sample_surface(ob, count, seed)
    strands = L.coat(pts, no, np.broadcast_to(A(lay), pts.shape).copy(), size, .35, points=4, tuft=.35, tufts=count // 26, scatter=.28, seed=seed)
    return pts, strands


def slipper(name, side, mats, fur=26000):
    """Returns the slipper as one parent with its parts. side: L or R, mirrored."""
    root = L.link(bpy.data.objects.new(name, None))
    s = 1 if side == 'L' else -1
    parts = []

    def add(ob):
        ob.parent = root
        parts.append(ob)
        return ob
    flat = lambda p: np.maximum(outline(p, .004), np.abs(p[:, 2] - .0105) - .0105) - .003
    p, q = surface(flat, (-.09, -.28, -.012), (.09, .03, .035), .0042)
    sole = add(mesh(name + '_sole', p * A(s, 1, 1), q if s > 0 else q[:, ::-1], mats['sole']))
    # the plush body, black with a white face, eyes and an orange beak like the film's penguin
    p, q = surface(plush, (-.10, -.28, .0), (.10, .03, .14), .0034)
    face = A(.004, -.180, .058)
    d = unit((p - face) / A(.066, .076, .060))
    white = np.zeros(len(p))
    for e in (-1, 1):
        white = np.maximum(white, ease(1.08, .88, np.linalg.norm((d - unit(A(e * .36, -.86, .22))) / A(.46, 1., .52), axis=1)))
    white = np.maximum(white, ease(1.10, .92, np.linalg.norm((d - unit(A(0, -1., -.22))) / A(.78, 1., .50), axis=1)))
    white *= ease(-.115, -.130, p[:, 1])
    inside = ease(1.10, .98, np.linalg.norm((p - A(0, -.055, .070)) / A(.034, .060, .046), axis=1))
    black, cream, red = hexa('#2e1a2a'), hexa('#e8e2dc'), hexa('#a01418')
    c = black * (1 - white[:, None]) + cream * white[:, None]
    c = c * (1 - inside[:, None]) + red * inside[:, None]
    body = mesh(name + '_plush', p * A(s, 1, 1), q if s > 0 else q[:, ::-1], mats['plush'], np.zeros((len(q), 4, 2)))
    a = body.data.attributes.new('col', 'FLOAT_COLOR', 'POINT')
    a.data.foreach_set('color', np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel())
    add(body)
    pts, strands = coat(body, fur, .0052, 5, mats['fur'])
    from mathutils.kdtree import KDTree
    t = KDTree(len(p))
    P = p * A(s, 1, 1)
    for i, v in enumerate(P): t.insert(v, i)
    t.balance()
    near = A([t.find(v)[1] for v in pts]).astype(int)
    rng = np.random.default_rng(6)
    col = c[near][:, None] * rng.uniform(.75, 1.25, (fur, 1, 1)) * np.linspace(.7, 1.1, 4)[None, :, None]
    add(L.curves(name + '_fur', strands, np.linspace(.00022, .00006, 4), np.clip(col, 0, 1), mats['fur']))
    ball = lambda n, at, r, m: add(_ball(f'{name}_{n}', A(at) * A(s, 1, 1), r, m))
    for e in (-1, 1):
        n = unit(A(e * .40, -.86, .34))
        ball(f'eye{e}', face + n * A(.066, .076, .060) * 1.02, .0075, mats['eye'])
    # beak: a soft cone
    b0 = face + unit(A(0, -1., .04)) * A(.066, .076, .060)
    p, q = surface(lambda p: joins(.006, limb(p, b0 + A(0, .012, .002), b0 + A(0, -.016, -.002), .0125, .0045), egg(p, b0 + A(0, .004, 0), (.015, .010, .009))), b0 - .03, b0 + .03, .002)
    add(mesh(name + '_beak', p * A(s, 1, 1), q if s > 0 else q[:, ::-1], mats['beak']))
    # small red cap with a white rim and a ball
    top = face + unit(A(.10, .10, 1.)) * A(.066, .076, .060)
    up = unit(A(.10, .22, 1.))
    tip = top + up * .046 + A(.018, .020, 0)
    p, q = surface(lambda p: joins(.008, limb(p, top, top + up * .030, .036, .026), limb(p, top + up * .030, tip, .024, .007)), top - .06, tip + .05, .0034)
    add(mesh(name + '_cap', p * A(s, 1, 1), q if s > 0 else q[:, ::-1], mats['cap']))
    u = unit(np.cross(up, A(0, 1., 0)))
    v = np.cross(up, u)
    a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    ring = top + up * .004 + (u * np.cos(a)[:, None] + v * np.sin(a)[:, None]) * .037
    from solid import rope
    rim = add(rope(name + '_rim', ring * A(s, 1, 1), .0095, mats['white'], sides=14, closed=True))
    pom = ball('pom', tip, .0135, mats['white'])
    for o, k, z in ((rim, 6000, .0045), (pom, 2600, .0050)):
        pts, strands = coat(o, k, z, 8, mats['fur'], lay=(0, 0, -.2))
        add(L.curves(o.name + '_fur', strands, np.linspace(.0002, .00006, 4), hexa('#e9e4df'), mats['fur']))
    return root


def _ball(name, at, r, mat, rows=20, cols=32):
    v, u = np.meshgrid(np.linspace(0, math.pi, rows + 1), np.linspace(0, 2 * math.pi, cols, endpoint=False), indexing='ij')
    p = np.stack([np.sin(v) * np.cos(u), np.sin(v) * np.sin(u), np.cos(v)], -1) * r + A(at)
    i = np.arange((rows + 1) * cols).reshape(rows + 1, cols)
    f = np.stack([i[:-1], i[1:], np.roll(i[1:], -1, 1), np.roll(i[:-1], -1, 1)], -1).reshape(-1, 4)
    w = np.stack([np.stack([np.tile(np.arange(cols), rows) / cols, np.repeat(np.arange(rows), cols) / rows], -1)] * 4, 1)
    w = w + A([[0, 0], [0, 1 / rows], [1 / cols, 1 / rows], [1 / cols, 0]])
    return mesh(name, p.reshape(-1, 3), f, mat, w)


def materials():
    m = {}
    m['sole'] = L.material('Slipper sole', hexa('#291827'), .72, Specular_IOR_Level=.22)[0]
    p, n, b = L.material('Slipper plush', rough=.9, Specular_IOR_Level=.1)
    n.tree.links.new(n.add('ShaderNodeAttribute', attribute_name='col').outputs['Color'], b.inputs['Base Color'])
    m['plush'] = p
    m['fur'] = L.fiber_material('Slipper fur', .8, .15)
    m['eye'] = L.material('Slipper eye', hexa('#0b090c'), .12, Coat_Weight=1.)[0]
    m['beak'] = L.material('Slipper beak', hexa('#d97a2b'), .75, Sheen_Weight=.4)[0]
    m['cap'] = L.material('Slipper cap', hexa('#a5131a'), .85, Sheen_Weight=.5)[0]
    m['white'] = L.material('Slipper white', hexa('#e6e1db'), .9, Sheen_Weight=.4)[0]
    return m
