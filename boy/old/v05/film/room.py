"""The room: floor, rug, kitchen, walls, sofa, table, chair, tree, curtain. Places come from the measured corners in measure.json, all forms are our own."""
import math
import bpy
import numpy as np
from mathutils import Matrix
import look as L
import props as Q
from head import A, bump, ease, egg, join, limb, rad, unit
from solid import curve, joins, mesh, rope, surface
from stage import ROOM, at

hexa = Q.hexa
block, plain, once, wood = Q.block, Q.plain, Q.once, Q.wood


def group(name, parts):
    r = L.link(bpy.data.objects.new(name, None))
    for p in parts:
        if p.parent is None: p.parent = r
    return r


# ---------- many copies of one small thing ----------
def scatter(name, source, p, rot, scale, tone=None):
    """Copies of one object on points. rot (n, 3) Euler angles, scale (n,). The copies only exist while rendering."""
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(p))
    me.vertices.foreach_set('co', np.asarray(p, np.float32).ravel())
    me.attributes.new('turn', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.asarray(rot, np.float32).ravel())
    me.attributes.new('size', 'FLOAT', 'POINT').data.foreach_set('value', np.broadcast_to(scale, len(p)).astype(np.float32).copy())
    me.attributes.new('tone', 'FLOAT', 'POINT').data.foreach_set('value', (np.ones(len(p)) if tone is None else tone).astype(np.float32))
    ob = L.link(bpy.data.objects.new(name, me))
    g, n = L.node_group(name + ' copies')
    gi, go = n.add('NodeGroupInput'), n.add('NodeGroupOutput')
    info = n.add('GeometryNodeObjectInfo', {'As Instance': True}, transform_space='ORIGINAL')
    info.inputs['Object'].default_value = source
    attr = lambda k, t: n.add('GeometryNodeInputNamedAttribute', {'Name': k}, data_type=t).outputs[0]
    r = n.add('FunctionNodeEulerToRotation', {0: attr('turn', 'FLOAT_VECTOR')}).outputs[0]
    i = n.add('GeometryNodeInstanceOnPoints', {'Points': gi.outputs[0], 'Instance': info.outputs['Geometry'], 'Rotation': r, 'Scale': attr('size', 'FLOAT')})
    st = n.add('GeometryNodeStoreNamedAttribute', {'Geometry': i.outputs[0], 'Name': 'tone', 'Value': attr('tone', 'FLOAT')}, data_type='FLOAT', domain='INSTANCE')
    g.links.new(st.outputs[0], go.inputs[0])
    ob.modifiers.new('Copies', 'NODES').node_group = g
    source.hide_render = True
    source.hide_viewport = True
    return ob


def tone_mix(n, dark, light, kind='INSTANCER'):
    f = n.add('ShaderNodeAttribute', attribute_name='tone', attribute_type=kind).outputs['Fac']
    return n.add('ShaderNodeMix', {'Factor': f, 'A': (*hexa(dark), 1), 'B': (*hexa(light), 1)}, data_type='RGBA').outputs['Result']


# ---------- floor ----------
def tiles():
    m, n, b = L.material('Terracotta tiles', rough=.52, Specular_IOR_Level=.36, Coat_Weight=.05, Coat_Roughness=.4)
    p = n.add('ShaderNodeNewGeometry').outputs['Position']
    q = n.add('ShaderNodeMapping', {0: p, 1: (.13, .055, 0)}).outputs[0]
    k = n.add('ShaderNodeTexBrick', {'Vector': q, 'Scale': 1., 'Mortar Size': .0045, 'Mortar Smooth': .5, 'Bias': 0., 'Brick Width': .46, 'Row Height': .46, 'Color1': (*hexa('#7f4735'), 1), 'Color2': (*hexa('#8e5644'), 1), 'Mortar': (*hexa('#4c3229'), 1)}, offset=0.)
    z = n.add('ShaderNodeTexNoise', {'Vector': p, 'Scale': 3.5, 'Detail': 7., 'Roughness': .65}).outputs[0]
    v = n.add('ShaderNodeMapRange', {0: z, 1: .3, 2: .7, 3: .80, 4: 1.14}).outputs[0]
    c = n.add('ShaderNodeVectorMath', {0: k.outputs[0], 'Scale': v}, operation='SCALE').outputs[0]
    n.tree.links.new(c, b.inputs['Base Color'])
    h = n.add('ShaderNodeMath', {0: k.outputs[1], 1: -1., 2: n.add('ShaderNodeMath', {0: z, 1: .25}, operation='MULTIPLY').outputs[0]}, operation='MULTIPLY_ADD').outputs[0]
    n.tree.links.new(n.add('ShaderNodeBump', {'Height': h, 'Strength': .5, 'Distance': .004}).outputs[0], b.inputs['Normal'])
    ob = L.mesh_object('floor', [(-14, -4, 0), (9, -4, 0), (9, 20, 0), (-14, 20, 0)], [(0, 1, 2, 3)], material=m)
    return ob


RUG = (-3.6, .54, 2.24, 7.6)  # left, right, front, back
SKEW = (.17, .10)  # the rug lies a little askew: its right side runs away to the right, its front side runs away too


def lie(x, y): return x + SKEW[0] * (y - RUG[2]), y + SKEW[1] * (x - RUG[1])


def rug():
    """Woven from thick loops: each stitch is a small bent roll of yarn, real geometry on a flat cloth."""
    m, n, b = L.material('Rug yarn', rough=.92, Specular_IOR_Level=.12, Sheen_Weight=.25)
    n.tree.links.new(tone_mix(n, '#382820', '#957860'), b.inputs['Base Color'])
    p = n.add('ShaderNodeTexCoord').outputs['Object']
    z = n.add('ShaderNodeTexNoise', {'Vector': n.add('ShaderNodeMapping', {0: p, 3: (90., 700., 700.)}).outputs[0], 'Scale': 1., 'Detail': 2.}).outputs[0]
    n.tree.links.new(n.add('ShaderNodeBump', {'Height': z, 'Strength': .6, 'Distance': .0015}).outputs[0], b.inputs['Normal'])
    t = np.linspace(0, 1, 9)
    c = np.stack([.0008 * np.sin((t - .5) * math.pi), (t - .5) * .0440, .0020 + .0075 * np.sin(math.pi * t) ** .7], -1)  # a long loop that runs away from the lens
    a = rope('rug_stitch', c, .0054 * (.55 + .45 * np.sin(math.pi * np.clip(t * .9 + .05, 0, 1))), m, 8)
    x0, x1, y0, y1 = RUG
    dx, dy = .0122, .0440
    nx, ny = int((x1 - x0) / dx), int((y1 - y0) / dy)
    i, j = np.meshgrid(np.arange(nx), np.arange(ny))
    rng = np.random.default_rng(3)
    x = x0 + (i + .5 * (j % 2)) * dx + rng.normal(0, .0005, i.shape)
    y = y0 + j * dy + rng.normal(0, .0012, i.shape) + .010 * np.sin(x * 1.7) * ((j < 13) * (1 - j / 13))
    x, y = lie(x, y)
    p = np.stack([x, y, .002 + 0 * x], -1).reshape(-1, 3)
    r = np.stack([0 * x, 0 * x, SKEW[1] + rng.normal(0, .05, x.shape)], -1).reshape(-1, 3)
    tone = np.clip(.5 + .16 * np.sin(p[:, 1] * 9) + .08 * np.sin(p[:, 0] * 5 + p[:, 1] * 3) + rng.normal(0, .17, len(p)) + .10 * ((i + j // 2) % 2 - .5).ravel(), 0, 1)
    ob = scatter('rug', a, p, r, rng.uniform(.92, 1.10, len(p)), tone)
    base = L.mesh_object('rug_base', [(*lie(x, y), .006) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))], [(0, 1, 2, 3)], material=plain('Rug base', '#281b13', .95))
    s = np.linspace(0, 1, 260)
    front, right = lie(x0 + (x1 - x0) * s, y0 - .004 + .010 * np.sin((x0 + (x1 - x0) * s) * 1.7)), lie(x1 + .003 + .004 * np.sin(12 * s), y0 + (y1 - y0) * s)
    edge = [rope(f'rug_edge_{k}', np.stack([*q, np.full(260, .006)], -1), .0036, plain('Rug edge', '#3c2c21', .95), 8) for k, q in (('front', front), ('right', right))]
    return group('rug_all', [ob, base] + edge)


# ---------- walls and kitchen ----------
def paint(name, color, rough=.75, spot=.05):
    def make():
        m, n, b = L.material(name, hexa(color), rough, Specular_IOR_Level=.25)
        p = n.add('ShaderNodeNewGeometry').outputs['Position']
        z = n.add('ShaderNodeTexNoise', {'Vector': p, 'Scale': 1.3, 'Detail': 5.}).outputs[0]
        k = n.add('ShaderNodeMapRange', {0: z, 1: .3, 2: .7, 3: 1 - spot, 4: 1 + spot}).outputs[0]
        rgb = n.add('ShaderNodeRGB')
        rgb.outputs[0].default_value = (*hexa(color), 1)
        n.tree.links.new(n.add('ShaderNodeVectorMath', {0: rgb.outputs[0], 'Scale': k}, operation='SCALE').outputs[0], b.inputs['Base Color'])
        return m
    return once(name, make)


def wall():
    """Blue-gray wall with the wide round opening to the kitchen, a slim window niche and the hook rail."""
    y, arch, top, r = ROOM['wall'], ROOM['arch'], 4.6, 1.32
    high = 4.06
    m, dark = paint('Wall blue', '#6f7f98'), paint('Wall blue shade', '#93a5b5')
    out = []
    x1, x2 = ROOM['stripl'], ROOM['stripr']
    # the wall as a flat outline with a round corner, 35 cm thick
    a = np.linspace(0, math.pi / 2, 24)
    line = [(arch, 0)] + [(arch - r + r * math.cos(t), high - r + r * math.sin(t)) for t in a] + [(-11, high), (-11, top), (x1, top), (x1, 0)]
    n = len(line)
    v = [(x, y, z) for x, z in line] + [(x, y + .35, z) for x, z in line]
    f = [tuple(range(n))[::-1], tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    w = L.mesh_object('wall', v, f, material=m)
    w.data.polygons.foreach_set('use_smooth', [False] * len(f))
    out.append(w)
    s = ROOM['silll']
    out += [block('wall_low', (x2 - x1, .35, s), dark, 0, ((x1 + x2) / 2, y + .175, s / 2)), block('wall_right', (4.6, .35, top), dark, 0, (x2 + 2.3, y + .175, top / 2)),
            block('sill', (x2 - x1 + .06, .42, .04), paint('Sill', '#c9c6c4'), .004, ((x1 + x2) / 2, y + .12, s + .01)), block('niche_back', (x2 - x1 + .02, .02, top), once('Bright niche', lambda: glow('Bright niche', '#cfd9e4', 1.1)), 0, ((x1 + x2) / 2, y + .36, top / 2))]
    out.append(block('skirting', (4.6 + x2 - arch, .02, .12), paint('Skirting', '#8b95a2'), .003, ((arch + x2 + 4.6) / 2, y - .012, .06)))
    # rail with hooks, a hanging cloth and a small pouch
    oak = wood('Rail wood', '#8a5b40', '#b58262', 1.)
    xl, xr, zt, zb = ROOM['raill'], 1.005, 2.645, 2.375  # height and right end from F120
    c = (xl + xr) / 2
    out += [block('rail_board', (xr - xl, .03, zt - zb), oak, .006, (c, y - .02, (zt + zb) / 2)), block('rail_shelf', (xr - xl + .03, .17, .026), oak, .006, (c, y - .085, zt)), block('rail_foot', (xr - xl, .05, .105), oak, .008, (c, y - .035, zb + .052))]
    out += [block(f'rail_side{x:.1f}', (.024, .15, zt - zb), oak, .006, (x, y - .078, (zt + zb) / 2)) for x in (xl + .012, xr - .012)]
    for i in range(5):
        x = xl + (xr - xl) * (i + .5) / 5
        p, q = Q.lathe([(.0001, 0), (.020, .002), (.022, .010), (.012, .022), (.011, .07), (.0001, .07)], 20)
        out.append(mesh(f'peg{i}', p @ A([[1, 0, 0], [0, 0, 1], [0, -1, 0]]).T * A(1, -1, 1) + A(x, y - .058, zb + .055), q, oak))
    out += [cloth(xl + (xr - xl) * .5, y - .12, zb + .05), pouch(xl + (xr - xl) * .85, y - .12, zb + .05)]
    out += plant((x1 + x2) / 2, y + .06, s + .03)
    # a picture frame half behind the tree
    out += [block('frame', (.5, .03, .75), wood('Frame wood', '#6d4630', '#8f6245'), .006, (2.44, y - .02, 3.05)), block('frame_paper', (.42, .032, .67), paint('Frame paper', '#c6b7a8'), 0, (2.44, y - .022, 3.05))]
    return group('wall_all', out)


def glow(name, color, power):
    m = bpy.data.materials.new(name)
    n = L.Nodes(m.node_tree)
    for q in list(n.tree.nodes): n.tree.nodes.remove(q)
    o = n.add('ShaderNodeOutputMaterial')
    n.tree.links.new(n.add('ShaderNodeEmission', {0: (*hexa(color), 1), 1: power}).outputs[0], o.inputs[0])
    return m


def cloth(x, y, z):
    """A long pale towel on a peg: gathered at the top, open folds below."""
    n, k = 60, 90
    u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, k))
    wide = np.interp(v, [0, .08, .3, .7, 1], [.018, .040, .100, .160, .165])
    fold = np.interp(v, [0, .1, .4, 1], [.020, .030, .045, .038])
    low = .98 - .26 * np.abs(u - .15) ** 1.2 + .03 * np.sin(u * 7)  # held at one corner, so the lower edge hangs in points
    p = np.stack([x + u * wide + .012 * np.sin(v * 5), y - fold * np.sin(u * 8.5 + v * .9 + .5) * .75 - .02, z + .03 - v * low], -1)
    m, nn, b = L.material('Towel', hexa('#b9ad98'), .9, Sheen_Weight=.3)
    q = nn.add('ShaderNodeUVMap', uv_map='UVMap').outputs[0]  # a mixed weave of pale and gray-green yarn
    w = nn.add('ShaderNodeTexNoise', {'Vector': nn.add('ShaderNodeMapping', {0: q, 3: (26., 90., 1.)}).outputs[0], 'Scale': 1., 'Detail': 3., 'Roughness': .7}).outputs[0]
    k = nn.add('ShaderNodeMapRange', {0: w, 1: .40, 2: .60}).outputs[0]
    nn.tree.links.new(nn.add('ShaderNodeMix', {'Factor': k, 'A': (*hexa('#847b66'), 1), 'B': (*hexa('#cfc3ad'), 1)}, data_type='RGBA').outputs['Result'], b.inputs['Base Color'])
    nn.tree.links.new(nn.add('ShaderNodeBump', {'Height': w, 'Strength': .7, 'Distance': .003}).outputs[0], b.inputs['Normal'])
    from dress import grid
    ob = grid('towel', p, m, np.stack([u, v], -1))
    return ob


def pouch(x, y, z):
    leather = plain('Pouch', '#94674b', .6)
    def f(p):  # a soft flat bag: wider and fuller at the bottom, two corners at the top
        k = np.clip((p[:, 2] - (z - .75)) / .28, 0, 1)
        q = np.abs((p - A(x, y - .03, z - .61)) / np.stack([.150 - .025 * k, .052 - .026 * k, .140 + .030 * np.abs(p[:, 0] - x) / .13 * k], -1))
        return ((q ** 4).sum(1) ** .25 - 1) * .05
    p, q = surface(f, (x - .2, y - .12, z - .82), (x + .2, y + .06, z - .40), .012)
    b = mesh('pouch', p, q, leather)
    flap = rope('pouch_flap', curve([(x - .122, y - .062, z - .47), (x - .05, y - .072, z - .545), (x + .02, y - .080, z - .60), (x + .06, y - .074, z - .555), (x + .122, y - .062, z - .47)], 40), .005, plain('Pouch edge', '#7c543d', .6), 8)
    s1 = rope('pouch_strap', curve([(x - .118, y - .03, z - .46), (x - .055, y - .02, z - .21), (x, y, z + .01), (x + .055, y - .02, z - .21), (x + .118, y - .03, z - .46)], 60), .006, plain('Pouch edge', '#7c543d', .6), 8)
    return group('pouch_all', [b, flap, s1])


def plant(x, y, z):
    m, n, b = L.material('Plant', hexa('#5f9e48'), .45, Subsurface_Weight=.15, Subsurface_Radius=(.01, .02, .004))
    rng = np.random.default_rng(12)
    P, F, k = [], [], 0
    for i in range(40):
        a, long, up = rng.uniform(0, 2 * math.pi), rng.uniform(.34, .62), rng.uniform(.45, 1.15)
        t = np.linspace(0, 1, 9)
        d = A(math.cos(a), math.sin(a) * .7, 0)
        c = A(x, y, z + .12) + d * (long * .75 * t ** 1.3)[:, None] + A(0, 0, 1) * (long * up * (t - .55 * t ** 2.4))[:, None]
        w = .034 * np.sin(math.pi * np.clip(t * .94 + .03, 0, 1)) ** .8
        s = unit(np.cross(d, A(0, 0, 1.)))
        P += [np.stack([c + s * w[:, None], c - A(0, 0, .006), c - s * w[:, None]], 1).reshape(-1, 3)]
        for j in range(8):
            o = k + j * 3
            F += [(o, o + 3, o + 4, o + 1), (o + 1, o + 4, o + 5, o + 2)]
        k += 27
    leaves = mesh('plant_leaves', np.concatenate(P), np.array(F), m)
    p, q = Q.lathe([(.0001, 0), (.075, 0), (.095, .15), (.088, .15), (.08, .13), (.0001, .13)], 32)
    return [leaves, mesh('plant_pot', p + A(x, y, z), q, paint('Pot', '#b9b2aa'))]


def kitchen():
    y, r = ROOM['kitchen'], ROOM
    olive, line = paint('Kitchen olive', '#7c8b81', .55, .03), paint('Kitchen gap', '#5a644c')
    oak, pale = wood('Kitchen oak', '#b38c5c', '#d2ae7e', .8, .5), wood('Kitchen board', '#cfab7c', '#e6cca4', .6, .5)
    steel = plain('Oven steel', '#5c5a60', .34, Metallic=.8)
    black = plain('Oven black', '#0c0a0c', .08, Coat_Weight=1.)
    out = []
    top = 4.187
    xs = [-7.066, -6.098, r['fridgel'] - .06, r['ovenl'] - .03, r['split']]
    for i, (a, b) in enumerate(zip(xs, xs[1:])):
        if i == 2:  # the fridge niche with a cupboard above
            out.append(block('olive_over', (b - a - .02, .6, top - r['fridgez'] - .06), olive, .008, ((a + b) / 2, y + .3, (top + r['fridgez'] + .05) / 2)))
            continue
        if i == 3:
            out += [block('olive_top', (b - a - .02, .6, top - r['ovenz'] - .10), olive, .008, ((a + b) / 2, y + .3, (top + r['ovenz'] + .10) / 2)), block('olive_low', (b - a - .02, .6, 1.95), olive, .008, ((a + b) / 2, y + .3, .975))]
            continue
        out.append(block(f'olive{i}', (b - a - .012, .6, top), olive, .008, ((a + b) / 2, y + .3, top / 2)))
    out.append(block('kitchen_back', (5.2, .1, top), line, 0, (-5.1, y + .55, top / 2)))
    for x, z in ((-4.456, 3.531), (-3.276, 2.992)): out.append(block('handle', (.36, .03, .022), plain('Brass', '#b08d57', .35, Metallic=1.), .004, (x, y - .025, z)))
    # fridge: a smooth blue box with round edges
    blue = plain('Fridge blue', '#3f80d0', .22, Coat_Weight=.6, Coat_Roughness=.08)
    w = r['fridger'] - r['fridgel']
    out.append(block('fridge', (w, .62, r['fridgez']), blue, .10, ((r['fridger'] + r['fridgel']) / 2, y + .24, r['fridgez'] / 2)))
    out.append(block('fridge_gap', (w + .02, .02, .02), line, 0, ((r['fridger'] + r['fridgel']) / 2, y - .075, 2.35)))
    # oven
    x0, x1, z1 = r['ovenl'], r['ovenr'], r['ovenz']
    c = (x0 + x1) / 2
    out += [block('oven', (x1 - x0, .5, z1 - 1.95), black, .01, (c, y + .24, (z1 + 1.95) / 2)), block('oven_front', (x1 - x0, .03, .20), steel, .008, (c, y - .02, z1 - .10)), block('oven_bar', (.80, .03, .028), steel, .01, (c, y - .06, z1 - .30))]
    out.append(block('oven_screen', (.24, .01, .07), black, .002, (c, y - .037, z1 - .10)))
    for s in (-1, 1): out.append(block(f'oven_knob{s}', (.05, .03, .05), black, .015, (c + s * .22, y - .045, z1 - .10)))
    # oak cupboards, the lit strip, the worktop
    a, b = r['split'], 1.4
    w = .557
    for i in range(8): out.append(block(f'oak{i}', (r['woodz'] - r['strip'] - .02, .5, w - .010), oak, .005, (a + w * (i + .5), y + .2, (r['woodz'] + r['strip']) / 2), (0, rad(90), 0)))  # narrow doors, the grain runs up
    out.append(block('oak_over', (b - a + .5, .3, .20), paint('White wall', '#d3cac6', .8, .02), 0, ((a + b) / 2 + .2, y + .22, r['woodz'] + .08)))
    out.append(block('oak_back', (b - a + .5, .05, 1.4), pale, 0, ((a + b) / 2 + .2, y + .5, 2.15)))
    out.append(block('strip_light', (b - a + .3, .05, .03), once('Strip glow', lambda: glow('Strip glow', '#ffc27c', 8.)), 0, ((a + b) / 2 + .2, y + .06, r['strip'] - .03)))
    out.append(block('worktop', (b - a + .5, .75, .06), paint('Worktop', '#d8c8b0', .4), .008, ((a + b) / 2 + .2, y + .2, 1.62)))
    out.append(block('hood', (.98, .4, .05), paint('Hood', '#b9b4ae', .35), .01, (-1.566, y + .1, r['strip'] - .03)))
    # a pot with wooden spoons on the worktop
    p, q = Q.lathe([(.0001, 0), (.10, 0), (.118, .30), (.115, .50), (.10, .50), (.10, .20), (.0001, .20)], 32)
    c = A(-.746, y - .10, 1.65)
    out.append(mesh('spoon_pot', p + c, q, paint('Crockery', '#d8d0c6', .35)))
    for i, (dx, dy, l) in enumerate(((-.16, .02, .74), (-.08, -.03, .80), (.01, .04, .78), (.08, -.02, .72), (.15, .03, .76))):
        t = np.linspace(0, 1, 24)
        out.append(rope(f'spoon{i}', c + A(dx * .3, dy, .22) + t[:, None] * A(dx * .75, dy, l - .22), .010 + .030 * bump(t, .90, .10), wood('Spoon wood', '#a87c4e', '#cfa674'), 10))
    # white wall over the kitchen, ceiling, the left wall with a door
    white = paint('White wall', '#d3cac6', .8, .02)
    out += [block('soffit', (16, .3, 2.6), white, 0, (-3, y + .22, top + 1.3)), block('ceiling', (26, 26, .1), paint('Ceiling', '#d8d0cd', .85, .02), 0, (-3, 9, 5.0))]
    # the left wall runs to the kitchen. Its open door shows the thick frame and a dark hall behind
    x, thick, d0, d1, dz, side = -7.066, .37, 16.0, 17.37, 3.88, paint('Left wall', '#e6dfda', .8, .02)
    c = x - thick / 2
    out += [block('left_wall', (thick, d0 - 9., 5.), side, 0, (c, (9. + d0) / 2, 2.5)), block('left_wall_over', (thick, d1 - d0, 5. - dz), side, 0, (c, (d0 + d1) / 2, (5. + dz) / 2)), block('left_wall_end', (thick, .60, 5.), side, 0, (c, d1 + .30, 2.5))]
    trim = paint('Door frame', '#d8cec8', .5)
    out += [block('door_trim', (.05, .12, dz + .10), trim, .006, (x, d0 - .02, (dz + .10) / 2)), block('door_trim2', (.05, d1 - d0 + .10, .12), trim, .006, (x, (d0 + d1) / 2, dz + .02))]
    out += [block('hall', (.1, 12., 4.4), wood('Hall door', '#3a251b', '#5a3a29', .7), 0, (-8.6, 20.5, 2.2)), block('hall_print', (.02, .30, .46), paint('Frame paper', '#c6b7a8'), 0, (-8.52, 18.9, 2.95))]
    # two lamps
    shade = paint('Lamp shade', '#737a69', .4, .02)
    brass = plain('Brass', '#b08d57', .35, Metallic=1.)
    p, q = Q.lathe([(.0001, .285), (.062, .285), (.072, .27), (.074, .235), (.105, .215), (.180, .185), (.240, .135), (.277, .070), (.295, 0), (.283, .003), (.262, .068), (.225, .125), (.165, .170), (.0001, .195)], 64)
    for i, x in enumerate((r['lampl'], r['lampr'])):
        c = A(x, r['lampy'], r['lampz'])
        out += [mesh(f'lamp{i}', p + c, q, shade), rope(f'lamp_cord{i}', [c + A(0, 0, .46), c + A(0, 0, 2.2)], .007, plain('Lamp cord', '#4a4a46', .6), 8)]
        u, v = Q.lathe([(.0001, .46), (.014, .455), (.030, .42), (.036, .36), (.040, .285), (.0001, .284)], 24)
        out.append(mesh(f'lamp_cap{i}', u + c, v[:, ::-1], brass))
    return group('kitchen_all', out)


def shelves(xa, xb, xc):
    """Open shelves right of the oak doors, only seen behind the Boy: books, jars, bowls and a warm light line round the lower part. xa, xb: the shelves, xc: end of the dark side panel."""
    y, r = ROOM['kitchen'] - .06, ROOM
    dark, oak = wood('Shelf back', '#8a7260', '#a88b74', .8), wood('Shelf oak', '#a8845a', '#c9a678', .8)
    top, low, mid = 4.187, r['strip'], (xa + xb) / 2
    w, out, rng = xb - xa, [], np.random.default_rng(77)
    out.append(block('shelf_back', (w, .02, top - 1.65), dark, 0, (mid, y + .04, (top + 1.65) / 2)))
    zs = (low + .02, low + .50, low + .98)
    for i, z in enumerate(zs + (top - .02,)): out.append(block(f'shelf_board{i}', (w, .30, .035), oak, .004, (mid, y - .10, z)))
    for i, x in enumerate((xa, xb)): out.append(block(f'shelf_side{i}', (.035, .32, top - 1.65), oak, .004, (x, y - .10, (top + 1.65) / 2)))
    shine = once('Strip glow', lambda: glow('Strip glow', '#ffc27c', 8.))
    out += [block('shelf_light', (w - .06, .03, .025), shine, 0, (mid, y - .02, low - .02)), block('shelf_light_side', (.025, .03, low - 1.72), shine, 0, (xb - .045, y - .02, (low + 1.66) / 2))]
    x = xa + .10
    for i, c in enumerate(('#d9d2c6', '#8f8a84', '#c9bba6', '#e2dcd2', '#77706a')):  # standing books
        t, h = rng.uniform(.035, .06), rng.uniform(.27, .36)
        out.append(block(f'shelf_book{i}', (t, .20, h), paint('Book ' + c, c, .7), .004, (x + t / 2, y - .12, zs[2] + .02 + h / 2)))
        x += t + .006
    jar = lambda k, x, z, s, c: mesh(f'shelf_jar{k}', Q.lathe(A([(.0001, 0), (.055, 0), (.062, .03), (.060, .12), (.045, .145), (.047, .17), (.0001, .17)]) * s, 28)[0] + A(x, y - .12, z), Q.lathe(A([(.0001, 0), (.055, 0), (.062, .03), (.060, .12), (.045, .145), (.047, .17), (.0001, .17)]) * s, 28)[1], paint('Jar ' + c, c, .35))
    for k, (u, z, s, c) in enumerate(((.18, 1, 1.3, '#cdbfae'), (.34, 1, 1.5, '#b7a592'), (.56, 1, 1.2, '#d8cdbf'), (.74, 1, 1.4, '#a8937d'), (.62, 2, 1.4, '#bdb2a6'), (.84, 2, 1.1, '#d6ccc0'))): out.append(jar(k, xa + w * u, zs[z] + .018, s, c))
    p, q = Q.lathe([(.0001, 0), (.07, 0), (.17, .10), (.185, .14), (.175, .14), (.15, .09), (.0001, .02)], 36)
    for k in range(3): out.append(mesh(f'shelf_bowl{k}', p + A(xa + w * .76, y - .14, 1.655 + .035 * k), q, paint('Crockery', '#d8d0c6', .35)))
    out.append(block('shelf_panel', (xc - xb, .34, 5.), paint('Shelf panel', '#5f6a78', .7, .03), .004, ((xb + xc) / 2 + .02, y - .10, 2.5)))
    return group('shelves_all', out)


# ---------- soft furniture ----------
def fabric(name, color, scale=1., rough=.9, sheen=.35, light=None, deep=.0012):
    """Coarse woven cover from object space, so all parts of one piece match."""
    def make():
        m, n, b = L.material(name, hexa(color), rough, Specular_IOR_Level=.15, Sheen_Weight=sheen, Sheen_Roughness=.5)
        p = n.add('ShaderNodeNewGeometry').outputs['Position']
        q = n.add('ShaderNodeSeparateXYZ', {0: p})
        mt = lambda op, a, b_=0.: n.add('ShaderNodeMath', {0: a, 1: b_}, operation=op).outputs[0]
        k = 2 * math.pi / (.0042 * scale)
        w = mt('ADD', mt('SINE', mt('MULTIPLY', mt('ADD', q.outputs[0], mt('MULTIPLY', q.outputs[1], .7)), k)), mt('SINE', mt('MULTIPLY', q.outputs[2], k)))
        z = n.add('ShaderNodeTexNoise', {'Vector': p, 'Scale': 160. / scale, 'Detail': 4.}).outputs[0]
        big = n.add('ShaderNodeTexNoise', {'Vector': p, 'Scale': 6., 'Detail': 4.}).outputs[0]
        f = n.add('ShaderNodeMapRange', {0: mt('ADD', mt('MULTIPLY', z, .6), mt('MULTIPLY', big, .4)), 1: .30, 2: .70}).outputs[0]
        c = n.add('ShaderNodeMix', {'Factor': f, 'A': (*(hexa(color) * .78), 1), 'B': (*(hexa(light) if light else np.clip(hexa(color) * 1.22, 0, 1)), 1)}, data_type='RGBA').outputs['Result']
        n.tree.links.new(c, b.inputs['Base Color'])
        n.tree.links.new(n.add('ShaderNodeBump', {'Height': mt('ADD', mt('MULTIPLY', w, .18), z), 'Strength': .55, 'Distance': deep}).outputs[0], b.inputs['Normal'])
        return m
    return once(name, make)


def pad(name, lo, hi, mat, power=7., sag=0., crease=0., seed=1, seam=None, n=54):
    """An upholstered block: a box with round corners and a soft crown, with a few pulls in the cloth and a seam."""
    lo, hi = A(lo), A(hi)
    c, r = (lo + hi) / 2, (hi - lo) / 2
    k = np.linspace(-1, 1, n)
    k = np.sign(k) * np.abs(k) ** .72
    u, v = np.meshgrid(k, k)
    P, F, o = [], [], 0
    for ax in range(3):
        for s in (-1, 1):
            q = np.empty((n, n, 3))
            q[..., ax], q[..., (ax + 1) % 3], q[..., (ax + 2) % 3] = s, u, v
            q = q / (np.abs(q) ** power).sum(-1, keepdims=True) ** (1 / power)
            i = np.arange(n * n).reshape(n, n) + o
            f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
            P.append(q.reshape(-1, 3)); F.append(f if s > 0 else f[:, ::-1]); o += n * n
    q = np.concatenate(P)
    p = c + q * r
    rng = np.random.default_rng(seed)
    if sag: p[:, 2] -= sag * ease(.2, 1., q[:, 2]) * (1 - q[:, 0] ** 2) * (1 - np.clip(q[:, 1], -1, 1) ** 2)
    if crease:
        for _ in range(9):
            a, d = rng.uniform(-1, 1, 3) * A(.9, .9, .6), unit(rng.normal(size=3))
            w = np.exp(-(((q - a) @ d) / .06) ** 2 - (((q - a) ** 2).sum(1) / .35))
            p -= unit(q) * (w * crease)[:, None]
    ob = mesh(name, p, np.concatenate(F), mat)
    m = ob.modifiers.new('Weld', 'WELD')
    m.merge_threshold = .0004
    return ob


def cushion(name, w, h, fat, mat, seed=1, n=70, pinch=.10, uv=1.):
    """Loose cushion, front to -Y, middle at 0: full in the middle, thin and pulled in at the edges, with small pulls from the corners."""
    u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(-1, 1, n))
    rng = np.random.default_rng(seed)
    edge = lambda t: 1 - pinch * (1 - t ** 2)
    x, z = u * edge(v) * w / 2, v * edge(u) * h / 2
    r = (1 - np.abs(u) ** 2.6) * (1 - np.abs(v) ** 2.6)
    t = np.clip(r, 0, 1) ** .55 * fat / 2
    wr = 0
    for sx in (-1, 1):
        for sz in (-1, 1):
            a, d = np.arctan2(v - sz, u - sx), np.hypot(u - sx, v - sz)
            wr = wr + np.sin(a * rng.uniform(16, 22) + rng.uniform(0, 6)) * np.exp(-((d - .35) / .28) ** 2)
    wr = wr * .012 * fat / .14
    out = []
    i = np.arange(n * n).reshape(n, n)
    f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    m = np.stack([(u + 1) / 2, (v + 1) / 2], -1).reshape(-1, 2) * uv
    a = np.stack([x, -(t + wr * r), z], -1).reshape(-1, 3)
    b = np.stack([x, t + np.roll(wr, 7, 1) * r, z], -1).reshape(-1, 3)
    ob = mesh(name, np.concatenate([a, b]), np.concatenate([f, f[:, ::-1] + n * n]), mat, np.concatenate([m[f], m[f[:, ::-1]]]))
    k = ob.modifiers.new('Weld', 'WELD')
    k.merge_threshold = .0008
    return ob


def patterned(name, rows, scale=(1, 1), rough=.92):
    """Woven cover with our own small picture."""
    def make():
        import wear
        im = wear.picture(name, rows)
        m, n, b = L.material(name, rough=rough, Specular_IOR_Level=.12, Sheen_Weight=.35)
        q = n.add('ShaderNodeUVMap', uv_map='UVMap').outputs[0]
        t = n.add('ShaderNodeTexImage', {0: n.add('ShaderNodeMapping', {0: q, 3: (*scale, 1)}).outputs[0]}, interpolation='Linear')
        t.image = im
        s = n.add('ShaderNodeSeparateXYZ', {0: q})
        mt = lambda op, a, b_=0.: n.add('ShaderNodeMath', {0: a, 1: b_}, operation=op).outputs[0]
        w = mt('MULTIPLY', mt('SINE', mt('MULTIPLY', s.outputs[0], 700.)), mt('SINE', mt('MULTIPLY', s.outputs[1], 520.)))
        k = mt('ADD', mt('MULTIPLY', w, .10), 1.)
        n.tree.links.new(n.add('ShaderNodeVectorMath', {0: t.outputs[0], 'Scale': k}, operation='SCALE').outputs[0], b.inputs['Base Color'])
        n.tree.links.new(n.add('ShaderNodeBump', {'Height': w, 'Strength': .5, 'Distance': .0012}).outputs[0], b.inputs['Normal'])
        return m
    return once(name, make)


def stripes():
    """Our own woven stripes: thin bands, a pale row of small diamonds, a zigzag, 160 x 160 dots."""
    red, sand, brown, pale = hexa('#86484a'), hexa('#a07a6b'), hexa('#6c4038'), hexa('#c0a590')
    im = np.tile(sand, (160, 160, 1))
    x = np.arange(160)
    for r0 in range(0, 160, 40):
        im[r0:r0 + 4] = red; im[r0 + 6:r0 + 7] = brown
        im[r0 + 9:r0 + 20] = pale  # the diamond row
        for c in x:
            for k in range(-4, 5):
                if abs(k) + abs(c % 10 - 5) in (4, 0, 1): im[r0 + 14 + k, c] = brown
        im[r0 + 22:r0 + 23] = brown; im[r0 + 25:r0 + 29] = red
        z = np.abs(x % 8 - 4)
        for c in x: im[r0 + 31 + z[c]:r0 + 33 + z[c], c] = brown
    return im


def orange():
    base, pale = hexa('#c4622f'), hexa('#e2b694')
    im = np.tile(base, (64, 64, 1))
    y, x = np.mgrid[0:64, 0:64]
    a = np.minimum(np.abs((x + y) % 16 - 8), np.abs((x - y) % 16 - 8))
    im[a >= 6] = pale
    im[(np.abs(x % 16 - 8) + np.abs(y % 16 - 8)) < 2] = pale
    return im


def sofa():
    r = ROOM
    f, soft, d = fabric('Sofa cloth', '#586a80', light='#708398'), fabric('Sofa seat cloth', '#5a6a7f', light='#71829a'), plain('Sofa under', '#1d2027', .95)
    xl, xr, y0, y1 = -2.98, r['armr'], r['army'] - .10, r['sofay'] + .42
    aw = .30
    out = [pad('sofa_arm_R', (xr - aw, y0, .16), (xr, y1, r['armz'] + .01), f, 9., crease=.004, seed=3), pad('sofa_arm_L', (xl, y0, .16), (xl + aw, y1, r['armz'] + .01), f, 9., crease=.004, seed=4)]
    out.append(pad('sofa_base', (xl + .04, y0 + .04, .16), (xr - .04, y1 - .02, .36), f, 14.))
    sx = [xl + aw - .01, r['seam'] - .52, r['seam'] + .0, xr - aw + .01]
    sx = [xl + aw - .01, (xl + aw + r['seam']) / 2 + .1, xr - aw - .85 + .0, xr - aw + .01]
    seat = [(xl + aw - .01, -1.72), (-1.71, r['seam'] + .02), (r['seam'] + .03, xr - aw + .01)]
    for i, (a, b) in enumerate(seat): out.append(pad(f'sofa_seat{i}', (a, y0 - .02, .335), (b, r['sofay'] - .05, .575), soft, 8., sag=.010, crease=.006, seed=10 + i))
    back = [(xl + aw - .05, -1.72), (-1.71, r['seam'] + .005), (r['seam'] + .015, r['sofar'] + .013)]
    for i, (a, b) in enumerate(back):
        o = pad(f'sofa_back{i}', (a, r['sofay'] - .10, .50), (b, r['sofay'] + .20, r['sofaz'] - .005), f, 9., crease=.008, seed=20 + i)
        out.append(o)
    out.append(pad('sofa_frame', (xl + .05, r['sofay'] + .12, .2), (xr - .44, y1, r['sofaz'] - .06), f, 10.))
    out.append(pad('sofa_frame_low', (xl + .05, r['sofay'] + .12, .2), (xr - .05, y1, r['armz'] - .03), f, 10.))
    for x in (xl + .12, xr - .075):
        for y in (y0 + .12, y1 - .12):
            p, q = Q.lathe([(.0001, 0), (.030, 0), (.042, .17), (.0001, .17)], 24)
            out.append(mesh(f'sofa_leg{x:.1f}{y:.1f}', p + A(x, y, 0), q, wood('Leg wood', '#5a3a28', '#7d553b')))
    out.append(block('sofa_dark', (xr - xl - .3, y1 - y0 - .3, .02), d, 0, ((xl + xr) / 2, (y0 + y1) / 2, .155)))
    # cushions
    s = cushion('cushion_stripes', .56, .52, .20, patterned('Stripes', stripes(), (1., 1.)), 2)
    s.location, s.rotation_euler = (-.176, r['sofay'] - .26, .848), (rad(-16), rad(9), rad(6))
    o = cushion('cushion_ochre', .50, .46, .20, fabric('Ochre cloth', '#7e6242', light='#a2835a'), 5)
    o.location, o.rotation_euler = (.205, r['sofay'] - .33, .785), (rad(-20), rad(15), rad(-12))
    a = cushion('cushion_orange1', .48, .46, .18, patterned('Orange', orange(), (1., 1.)), 7)
    a.location, a.rotation_euler = (-1.86, r['sofay'] - .27, .80), (rad(-14), rad(6), rad(-4))
    b = cushion('cushion_orange2', .46, .44, .18, patterned('Orange', orange(), (1., 1.)), 8)
    b.location, b.rotation_euler = (-2.70, r['sofay'] - .25, .80), (rad(-12), rad(-10), rad(8))
    out += [s, o, a, b] + throw(xl, aw, y0, r)
    return group('sofa_all', out)


def throw(xl, aw, y0, r):
    """Chunky knitted throw over the left arm and one on the seat, made of thick yarn loops."""
    m, n, b = L.material('Throw yarn', hexa('#cdb592'), .95, Sheen_Weight=.4)
    z = n.add('ShaderNodeTexNoise', {'Vector': n.add('ShaderNodeTexCoord').outputs['Object'], 'Scale': 220., 'Detail': 3.}).outputs[0]
    n.tree.links.new(n.add('ShaderNodeBump', {'Height': z, 'Strength': .6, 'Distance': .003}).outputs[0], b.inputs['Normal'])
    out = []
    def knit(name, place, rows, cols):
        """place(u, v) gives a point and an outward direction."""
        k = 10
        for j in range(rows):
            a = np.arange(cols * k + 1) / k
            th = (a % 1) * 2 * math.pi
            u = (a + .19 * np.sin(2 * th)) / cols
            v = (j + .5 - .80 * np.cos(th)) / rows
            p, o = place(u, np.clip(v, 0, 1))
            out.append(rope(f'{name}{j}', p + o * (.011 - .010 * np.cos(2 * th))[:, None], .0125, m, 7))
    def over(u, v):
        s = (v - .26) * 2.05  # over the arm from the outside to the inside
        x = xl + aw / 2
        w = aw / 2 + .012
        top = r['armz'] + .015
        ang = np.clip(s / (w * 1.25), -math.pi / 2, math.pi / 2)
        px = x + np.sin(ang) * w
        pz = top - w * .55 * (1 - np.cos(ang))
        extra = np.abs(s) - w * 1.25 * math.pi / 2
        pz = pz - np.maximum(extra, 0)
        nrm = np.stack([np.sin(ang), 0 * ang, np.cos(ang)], -1)
        y = y0 - .02 + u * .72 + .02 * np.sin(s * 5)
        fold = .020 * np.sin(u * 15 + s * 5) + .014 * np.sin(u * 27 - s * 9 + 1.)  # loose folds
        on = np.maximum(.60 - pz, 0) * (s > 0)  # inside it ends on the seat and spreads there
        px, pz = px + on * .9, np.where(s > 0, np.maximum(pz, .60 + .03 * np.sin(u * 11 + on * 20)), np.maximum(pz, .10))
        return np.stack([px + nrm[:, 0] * fold, y, pz + (nrm[:, 2] + .5 * (on > 0)) * (fold + .02)], -1), unit(nrm)
    knit('throw_arm', over, 34, 12)
    def heap(u, v):
        x = -1.92 + u * .62
        s = v * 1.5
        y = y0 + .42 - .50 * np.minimum(s, .9) - .02 * np.sin(u * 9)
        z = .60 + .06 * np.sin(u * 7 + 1) * np.sin(s * 5) + .05 * np.sin(s * 9 + u * 4)
        fall = ease(.80, 1.0, s)
        z = z * (1 - fall) + (.55 - (s - .85)) * fall
        return np.stack([x, y, np.maximum(z, .06)], -1), unit(np.stack([0 * u, -fall, 1.1 - fall], -1))
    knit('throw_seat', heap, 26, 11)
    return out


def table():
    """Low oak table with splayed legs and a shelf. Its right front corner is the origin on the floor, it runs to -X."""
    oak = wood('Table oak', '#9b6236', '#c98f58', .9, .34, .3)
    w, d, h = 1.95, .74, ROOM['tablez']
    out = [block('table_top', (w, d, .032), oak, .009, (-w / 2, d / 2, h - .016)), block('table_apron', (w - .22, d - .16, .055), oak, .004, (-w / 2, d / 2, h - .057)),
           block('table_shelf', (w - .30, d - .18, .026), oak, .006, (-w / 2, d / 2, .165))]
    for x, sx in ((-.12, 1), (-w + .12, -1)):
        for y, sy in ((.09, -1), (d - .09, 1)):
            b = block(f'table_leg{x}{y}', (.052, .040, h - .035), oak, .010, (x + sx * .030, y + sy * .012, (h - .035) / 2))
            b.data.transform(Matrix.Shear('XY', 4, (0, 0))) if False else None
            b.rotation_euler = (sy * rad(3), -sx * rad(7), 0)
            out.append(b)
    for x, col in ((-.12, 0), (-w + .12, 0)):
        out.append(block(f'table_brace{x}', (.04, d - .16, .035), oak, .006, (x + (.012 if x > -1 else -.012), d / 2, .140)))
    return group('table_all', out)


def books():
    out = []
    for i, (x, w, d, h, c, t) in enumerate(((-.36, .25, .19, .024, '#6e2a20', 2), (-.35, .25, .20, .030, '#3f6e30', -1), (-.355, .225, .19, .030, '#8e2c1c', 3), (-.355, .215, .17, .006, '#b98238', 3))):
        z = .178 + [0, .025, .056, .087][i]
        b = Q.book(f'book{i}', (w, d, h), c)
        b.location, b.rotation_euler = (x, .26, z), (0, 0, rad(t))
        out.append(b)
    for i, (x, w, d, h, c) in enumerate(((-.93, .52, .30, .046, '#46553a'), (-.98, .50, .28, .056, '#86603f'))):
        b = Q.book(f'big_book{i}', (w, d, h), c)
        b.location = (x, .25, .178 + [0, .047][i])
        out.append(b)
    return group('books_all', out)


def chair():
    """Lounge chair with sloped wooden arms. The right front leg stands at 0 (seen from the sitter's front: its left), the front looks to -Y, it runs to -X."""
    oak = wood('Chair wood', '#8a5a38', '#b37c50', 1.1, .32, .35)
    sage = fabric('Chair sage', '#3f4738', light='#505845')
    w, d = .64, .74
    out = []
    def bar(name, pts, wide, thick, n=30):
        t0 = np.concatenate([[0, .002, .006, .012], np.linspace(.025, .975, n - 8), [.988, .994, .998, 1.]])  # round ends
        c, end = curve(pts, 501)[np.round(t0 * 500).astype(int)] + (t0 - np.round(t0 * 500) / 500)[:, None], np.sqrt(np.clip(1 - (1 - np.minimum(np.minimum(t0, 1 - t0) / .012, 1)) ** 2, .0004, 1))
        ob = rope(name, c, 1., oak, 16)
        me = ob.data
        from solid import points
        v = points(me).reshape(n, 16, 3)
        o = v - c[:, None]
        t = unit(np.gradient(c, axis=0))
        s = A(1., 0, 0)
        up = np.cross(t, s)
        a, b = (o * s).sum(-1), (o * up[:, None]).sum(-1)
        sq = lambda q: np.sign(q) * np.abs(q) ** .55
        wd = np.interp(t0, np.linspace(0, 1, n), np.broadcast_to(wide, (n,)))[:, None] / 2 * end[:, None]
        v = c[:, None] + s * (sq(a) * wd)[..., None] + up[:, None] * (sq(b) * thick / 2 * end[:, None])[..., None]
        me.vertices.foreach_set('co', v.astype(np.float32).ravel())
        me.update()
        return ob
    for i, x in enumerate((0, -w)):
        inner = x - .034 if x == 0 else x + .034  # the posts of the back stand on the inner side of the legs
        out += [bar(f'chair_front{i}', [(x, .045, 0), (x, .02, .33), (x, .0, .680)], np.interp(np.linspace(0, 1, 30), [0, 1], [.036, .052]), .055), bar(f'chair_rear{i}', [(x, d + .13, 0), (x, d + .06, .33), (x, d - .01, .650)], np.interp(np.linspace(0, 1, 30), [0, 1], [.036, .050]), .058),
                bar(f'chair_post{i}', [(inner, d - .24, .26), (inner, d - .06, .56), (inner, d + .19, .97)], .034, .050),
                bar(f'chair_arm{i}', [(x, -.09, .704), (x, .10, .701), (x, .46, .690), (x, d + .07, .688)], np.interp(np.linspace(0, 1, 30), [0, .12, .5, 1], [.058, .080, .070, .056]), .036), bar(f'chair_side{i}', [(x, .02, .275), (x, d + .06, .225)], .030, .072)]
    out += [block('chair_rail', (w, .035, .08), oak, .008, (-w / 2, .02, .275)), block('chair_rail2', (w, .035, .07), oak, .008, (-w / 2, d + .02, .235))]
    seat = pad('chair_seat', (-w + .03, -.05, 0), (-.03, d - .14, .175), sage, 8., sag=.012, crease=.006, seed=31)
    seat.location, seat.rotation_euler = (0, 0, .315), (rad(-5), 0, 0)
    back = pad('chair_back', (-w + .06, 0, 0), (-.06, .165, .68), sage, 10., crease=.007, seed=32)
    back.location, back.rotation_euler = (0, d - .27, .40), (rad(-31), 0, 0)
    c = cushion('chair_cushion', .44, .36, .16, fabric('Chair cushion', '#4c3731', light='#5f473e'), 9)
    c.location, c.rotation_euler = (-.34, d - .30, .62), (rad(-30), rad(6), rad(5))
    return group('chair_all', out + [seat, back, c])


# ---------- tree ----------
def tree():
    """A tall fir grown by rule: whorls of branches, side twigs in a fan, needles as copies of one small sprig."""
    m, n, b = L.material('Needles', rough=.55, Specular_IOR_Level=.3, Subsurface_Weight=.0)
    c = tone_mix(n, '#25472e', '#93a75c')
    n.tree.links.new(c, b.inputs['Base Color'])
    bark = plain('Bark', '#4b3626', .9)
    rng = np.random.default_rng(17)
    # the sprig: a stem with needles all round, longer in the middle
    k, L0 = 230, .110
    t = np.sort(rng.uniform(0, 1, k))
    a = np.arange(k) * 2.4 + rng.normal(0, .3, k)
    side = np.stack([np.cos(a), 0 * a, np.sin(a) * .75 + .15], -1)
    d = unit(side * .95 + A(0, .62, 0))
    root = np.stack([0 * t, t * L0, 0 * t], -1)
    ln = .023 * (1 - .40 * t ** 3) * rng.uniform(.8, 1.15, k)
    w = unit(np.cross(d, A(0, 1., .3))) * .00070
    P = np.stack([root + w, root - w, root + d * (ln * .7)[:, None] - w * .8, root + d * (ln * .7)[:, None] + w * .8, root + d * ln[:, None]], 1).reshape(-1, 3)
    i = np.arange(k)[:, None] * 5
    F = np.concatenate([i + A([0, 1, 2, 3]).astype(int), i + A([3, 2, 4, 4]).astype(int)])
    sprig = mesh('sprig', P, F, m)
    pts, rot, size, tone, bones = [], [], [], [], []
    top = 4.35
    z = .42
    while z < top - .1:
        h = z / top
        long = min(1.45 * (1 - h) + .04, 1.22)  # a full cone, down to the low branches
        count = max(6, int(13 * (1 - h) + 5))
        off = rng.uniform(0, 6.3)
        for q in range(count):
            az = off + q * 2 * math.pi / count + rng.normal(0, .16)
            l = long * rng.uniform(.80, 1.08)
            up = .34 + .34 * h + rng.normal(0, .06)
            out = A(math.cos(az), math.sin(az), 0)
            s = np.linspace(0, 1, 12)
            line = A(0, 0, z + rng.normal(0, .03)) + out * (l * s)[:, None] + A(0, 0, 1.) * (l * (up * s - .22 * s ** 2 + .16 * s ** 3))[:, None]
            bones.append((line, .012 * (1 - .75 * s) * (l / 1.2) ** .5))
            lat = np.cross(out, A(0, 0, 1.))
            m_ = int(l / .030)
            for j in range(m_):
                f = (j + rng.uniform(.1, .9)) / m_
                if f < .10: continue
                p = np.array([np.interp(f, s, line[:, c]) for c in range(3)])
                sl = .30 * l * (1 - f) ** .8 * rng.uniform(.6, 1.1) + .05
                sg = 1 if j % 2 else -1
                dirn = unit(out * .75 + lat * sg * rng.uniform(.65, 1.05) + A(0, 0, rng.normal(.02, .14)))
                steps = max(1, int(sl / .054))
                for e in range(steps):
                    pp = p + dirn * (e * .054) - A(0, 0, .02) * (e / 6) ** 2
                    dd = unit(dirn + rng.normal(0, .16, 3))
                    pts.append(pp)
                    yaw, pitch = math.atan2(-dd[0], dd[1]), math.asin(np.clip(dd[2], -1, 1))
                    rot.append((pitch, rng.uniform(-.4, .4), yaw))
                    size.append(rng.uniform(.80, 1.20))
                    fresh = ease(.2, 1., (e + 1) / max(steps, 1)) * .42 + .30 * f
                    tone.append(np.clip(.10 + fresh + rng.normal(0, .10), 0, 1))
            for e in np.linspace(.25, 1., max(3, int(l / .055))):  # the branch itself
                p = np.array([np.interp(e, s, line[:, c]) for c in range(3)])
                dd = unit(out + A(0, 0, up - .6 * e + .6 * e ** 2) + rng.normal(0, .10, 3))
                pts.append(p); rot.append((math.asin(np.clip(dd[2], -1, 1)), rng.uniform(-3, 3), math.atan2(-dd[0], dd[1]))); size.append(rng.uniform(.9, 1.25)); tone.append(np.clip(.15 + .5 * e + rng.normal(0, .1), 0, 1))
        z += .110 * (1 - .35 * h)
    copies = scatter('tree_needles', sprig, A(pts), A(rot), A(size), A(tone))
    n_, P, F, = 0, [], []
    wood_ = [rope(f'tree_branch{i}', l, r, bark, 6) for i, (l, r) in enumerate(bones)]
    bpy.ops.object.select_all(action='DESELECT')
    for o in wood_: o.select_set(True)
    bpy.context.view_layer.objects.active = wood_[0]
    bpy.ops.object.join()
    trunk = rope('tree_trunk', [(0, 0, 0), (0, 0, top * .5), (0, 0, top)], A([.045, .03, .006]), bark, 14)
    p, q = Q.lathe([(.0001, 0), (.17, 0), (.21, .32), (.195, .33), (.18, .30), (.0001, .29)], 40)
    pot = mesh('tree_pot', p, q, paint('Tree pot', '#8a6a50'))
    g = group('tree_all', [copies, wood_[0], trunk, pot])
    print('TREE', len(pts), 'sprigs')
    return g


def curtain():
    """Pale curtain and the bright window at the right edge of the room."""
    m, n, b = L.material('Curtain', hexa('#dcc8ae'), .85, Sheen_Weight=.2, Subsurface_Weight=.2, Subsurface_Radius=(.03, .02, .015), Emission_Color=(*hexa('#e0b98c'), 1), Emission_Strength=.10)  # a little light of its own: the window behind shines through
    from dress import grid
    y = np.linspace(0, 1, 260)
    z = np.linspace(0, 1, 30)
    v, u = np.meshgrid(y, z)
    x = 3.42 + .075 * np.sin(v * 2 * math.pi * 11) + .02 * np.sin(v * 31) + .03 * u
    p = np.stack([x, 6.6 + v * 2.6, .02 + u * 4.6], -1)
    a = grid('curtain', p, m, np.stack([v, u], -1))
    win = block('window', (.02, 3.0, 3.3), once('Window glow', lambda: glow('Window glow', '#fff2de', 9.)), 0, (3.95, 9.0, 2.3))
    return group('curtain_all', [a, win])


def shot_floor_things():
    pass
