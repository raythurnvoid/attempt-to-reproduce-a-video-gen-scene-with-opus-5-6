"""Things in the film: star topper, glass balls, light string, tinsel, green garland, cardboard box with our own drawing, toy car, pencil, scissors, paper, books, table."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
import look as L
from head import A, bump, ease, egg, join, limb, rad, unit
from solid import curve, joins, mesh, rope, surface
from slipper import _ball

hexa = lambda c: A(L.linear(c))
DONE = {}
COLORS = dict(red='#8c0205', green='#02561d', blue='#042f96', yellow='#b56300')


def once(name, make):
    if name not in DONE:
        DONE[name] = make()
    return DONE[name]


def plain(name, color, rough=.6, **kw):
    return once(name, lambda: L.material(name, hexa(color), rough, **kw)[0])


def join_meshes(name, parts, mats):
    """parts: list of (points, faces of equal size, material number, colour or None)."""
    from solid import mesh as make
    n, P, F, M = 0, [], [], []
    for p, f, m in parts:
        P.append(np.asarray(p)); F.append(np.asarray(f) + n); M += [m] * len(f); n += len(p)
    ob = make(name, np.concatenate(P), np.concatenate(F), None)
    for m in mats: ob.data.materials.append(m)
    ob.data.polygons.foreach_set('material_index', np.array(M, np.int32))
    return ob


def lathe(prof, n=48):
    """Turned form from (radius, height) pairs. Returns points and quads."""
    prof = A(prof)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    p = np.stack([prof[:, :1] * np.cos(a), prof[:, :1] * np.sin(a), np.repeat(prof[:, 1:], n, 1)], -1)
    i = np.arange(len(prof) * n).reshape(-1, n)
    return p.reshape(-1, 3), np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)


def block(name, size, mat, bevel=.004, at=(0, 0, 0), rot=(0, 0, 0)):
    x, y, z = A(size) / 2
    ob = L.mesh_object(name, [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)],
                       [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)], material=mat)
    if bevel:
        m = ob.modifiers.new('Bevel', 'BEVEL')
        m.width, m.segments = bevel, 3
        w = ob.modifiers.new('Normals', 'WEIGHTED_NORMAL')
    ob.location, ob.rotation_euler = at, rot
    return ob


# ---------- gold star ----------
def gold():
    def make():
        m, n, b = L.material('Star gold', hexa('#ecba62'), .33, Metallic=1., Coat_Weight=.15, Coat_Roughness=.1)
        z = n.add('ShaderNodeTexNoise', {'Vector': n.add('ShaderNodeTexCoord').outputs['Object'], 'Scale': 300., 'Detail': 2.}).outputs[0]
        n.tree.links.new(n.add('ShaderNodeBump', {'Height': z, 'Strength': .06, 'Distance': .0005}).outputs[0], b.inputs['Normal'])
        # the glow for the moment the star lights up. It is keyed on the object as 'glow'.
        g = n.add('ShaderNodeAttribute', attribute_name='glow', attribute_type='OBJECT').outputs['Fac']
        b.inputs['Emission Color'].default_value = (*hexa('#ffb012'), 1)
        n.tree.links.new(g, b.inputs['Emission Strength'])
        return m
    return once('gold', make)


def star(name='star', size=.105):
    """Five points with sharp ridges, both sides alike, on a slim cone. The centre is 0, the front looks to -Y, the cone goes down."""
    r0, deep = size * .42, size * .24
    a = np.arange(10) * math.pi / 5 + math.pi / 2
    r = np.where(np.arange(10) % 2 == 0, size, r0)
    ring = np.stack([np.cos(a) * r, 0 * a, np.sin(a) * r], -1)
    v = np.concatenate([ring, [[0, -deep, 0], [0, deep, 0]]])
    f = [(10, i, (i + 1) % 10) for i in range(10)] + [(11, (i + 1) % 10, i) for i in range(10)]
    ob = L.mesh_object(name, v, f, material=gold())
    ob.data.polygons.foreach_set('use_smooth', [False] * len(f))
    m = ob.modifiers.new('Bevel', 'BEVEL')
    m.width, m.segments, m.limit_method, m.angle_limit = size * .010, 2, 'ANGLE', .2
    p, q = lathe([(.0060, 0), (.0072, -.004), (.0080, -.010), (.0162, -.074), (.0174, -.078), (.0178, -.0815), (.0164, -.0822), (.0146, -.079), (.0074, -.030), (.0001, -.028)], 40)
    k = size / .105
    c = mesh(name + '_cone', p * k * A(1.28, 1.28, 1.10) + A(0, 0, -size * .22), q, gold())
    c.parent = ob
    ob['glow'] = 0.
    c['glow'] = 0.
    ob.id_properties_ui('glow').update(min=0., max=40.)
    return ob


# ---------- balls ----------
def ball_mat(kind):
    def make():
        c, metal, rough, bump_ = dict(red=('#b80d14', .85, .29, .42), gold=('#cfa768', 1., .40, .40), silver=('#b4b1ad', 1., .33, .80), frost=('#a50c18', .85, .33, 1.))[kind]
        coat, fine = dict(gold=(.05, 460.), frost=(.12, 460.), silver=(.05, 460.)).get(kind, (.16, 460.))
        m, n, b = L.material('Ball ' + kind, hexa(c), rough, Metallic=metal, Coat_Weight=coat, Coat_Roughness=.06)
        p = n.add('ShaderNodeTexCoord').outputs['Object']
        v = n.add('ShaderNodeTexVoronoi', {'Vector': p, 'Scale': fine}).outputs[0]
        z = n.add('ShaderNodeTexNoise', {'Vector': p, 'Scale': 60., 'Detail': 3.}).outputs[0]
        h = n.add('ShaderNodeMath', {0: v, 1: z}, operation='MULTIPLY').outputs[0]
        n.tree.links.new(n.add('ShaderNodeBump', {'Height': h, 'Strength': bump_, 'Distance': .0018 if kind == 'frost' else .0007}).outputs[0], b.inputs['Normal'])
        return m
    return once('ball ' + kind, make)


def cap_mat():
    return plain('Ball cap', '#d6a54c', .25, Metallic=1.)


def ball(name, kind, r=.034):
    """Glass ball, middle at 0, with a small metal cap and a loop on top."""
    ob = _ball(name, (0, 0, 0), r, ball_mat(kind), 36, 56)
    k = r / .034
    prof = [(.0001, .0425), (.0060, .0425), (.0072, .0415), (.0074, .0345), (.0082, .0335), (.0080, .0325)]
    p, q = lathe(A(prof) * k, 30)
    a = np.arange(30) * 2 * math.pi / 30
    p = p * np.stack([1 + .05 * np.sin(np.tile(a, len(prof)) * 10)] * 2 + [np.ones(len(p))], -1)
    cap = mesh(name + '_cap', p, q[:, ::-1], cap_mat())
    t = np.linspace(-.35, math.pi + .35, 22)
    loop = rope(name + '_loop', np.stack([np.cos(t) * .0042, 0 * t, .0462 + np.sin(t) * .0048], -1) * k, .0006 * k, cap_mat(), 8)
    cap.parent = loop.parent = ob
    return ob


# ---------- lights ----------
def bulb_mat(color):
    def make():
        m, n, b = L.material('Bulb ' + color, hexa(COLORS[color]), .13, Specular_IOR_Level=.24)
        g = n.add('ShaderNodeAttribute', attribute_name='glow', attribute_type='OBJECT').outputs['Fac']
        # brighter in the middle of the drop, where the wire is
        p = n.add('ShaderNodeTexCoord').outputs['Object']
        e = {'red': '#ff0802', 'green': '#00a822', 'blue': '#0446ff', 'yellow': '#ff8a00'}[color]
        lw = n.add('ShaderNodeLayerWeight', {'Blend': .35}).outputs['Facing']
        core = n.add('ShaderNodeMath', {0: 1., 1: lw}, operation='SUBTRACT').outputs[0]
        k = n.add('ShaderNodeMath', {0: g, 1: n.add('ShaderNodeMath', {0: core, 1: 2.2}, operation='POWER').outputs[0]}, operation='MULTIPLY').outputs[0]
        # a small white spot in the middle: the hot wire
        spot = n.add('ShaderNodeMapRange', {0: core, 1: .955, 2: .998}, interpolation_type='SMOOTHSTEP').outputs[0]
        mix = n.add('ShaderNodeMix', {0: spot, 6: (*hexa(e), 1), 7: (*(hexa(e) * .55 + A(1., .90, .70) * .45), 1)}, data_type='RGBA').outputs[2]
        more = n.add('ShaderNodeMath', {0: n.add('ShaderNodeMath', {0: g, 1: g}, operation='MULTIPLY').outputs[0], 1: .22}, operation='MULTIPLY').outputs[0]  # only a lit wire is much brighter than its glass
        k = n.add('ShaderNodeMath', {0: spot, 1: more, 2: n.add('ShaderNodeMath', {0: k, 1: .17}, operation='MULTIPLY').outputs[0]}, operation='MULTIPLY_ADD').outputs[0]
        n.tree.links.new(mix, b.inputs['Emission Color'])
        n.tree.links.new(k, b.inputs['Emission Strength'])
        return m
    return once('bulb ' + color, make)


def wire_mat():
    return plain('Light wire', '#16423d', .42, Coat_Weight=.2)


BULB = [(.0001, .0440), (.0018, .0425), (.0040, .0385), (.0068, .0320), (.0089, .0245), (.0094, .0185), (.0084, .0120), (.0066, .0075), (.0060, .0050)]
SOCKET = [(.0062, .0062), (.0072, .0058), (.0074, -.0060), (.0066, -.0070), (.0060, -.0120), (.0034, -.0150), (.0001, -.0155)]


def lights(name, pts, normal, *, gap=.135, first=.04, wire=.0030, size=1., seed=1, colors=('red', 'green', 'yellow', 'blue'), n=400, reach=.62, start=0, count=None, aside=(.35, 1.25)):
    """A light string along points. normal(points) gives the side the bulbs lean to. Bulbs of one colour are one object with the value 'glow'."""
    line = curve(pts, n)
    out = [rope(name + '_wire', line, wire, wire_mat(), 10)]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(line, axis=0), axis=1))])
    rng = np.random.default_rng(seed)
    at = np.arange(first, s[-1] - .02, gap)
    if count: at = (np.arange(count) + .5) / count * s[-1]  # the same number of bulbs on every form of the string
    at = at + rng.uniform(-.16, .16, len(at)) * (s[-1] / count if count else gap)
    P = np.stack([np.interp(at, s, line[:, k]) for k in range(3)], -1)
    T = unit(np.stack([np.interp(at, s, np.gradient(line, axis=0)[:, k]) for k in range(3)], -1))
    N = unit(normal(P))
    S = unit(np.cross(T, N))
    turn = rng.uniform(*aside, len(at)) * np.where(np.arange(len(at)) % 2, 1, -1)
    D = unit(N * np.cos(turn)[:, None] + S * np.sin(turn)[:, None] * 1.1 + T * rng.uniform(-.35, .35, (len(at), 1)))
    U = unit(np.cross(D, T))
    V = np.cross(D, U)
    bp, bq = lathe(A(BULB) * size, 22)
    sp, sq = lathe(A(SOCKET) * size, 16)
    place = lambda p, i: P[i] + D[i] * (.0140 * size) + p[:, :1] * U[i] + p[:, 1:2] * V[i] + p[:, 2:] * D[i]
    parts = [(place(sp, i), sq, 0) for i in range(len(at))]
    out.append(join_meshes(name + '_sockets', parts, [wire_mat()]))
    spots = []
    for c, color in enumerate(colors):
        idx = [i for i in range(len(at)) if (i + start) % len(colors) == c]
        if not idx: continue
        ob = join_meshes(f'{name}_{color}', [(place(bp, i), bq, 0) for i in idx], [bulb_mat(color)])
        ob['glow'] = 0.
        ob.id_properties_ui('glow').update(min=0., max=200.)
        out.append(ob)
        spots += [(P[i] + D[i] * .034 * size, color) for i in idx]
    return out, spots


# ---------- tinsel ----------
def tinsel_mat(name, color, rough=.24, metal=.85, coat=0., through=0.):
    def make():
        m, n, b = L.material(name, hexa(color), rough, Metallic=metal, Specular_IOR_Level=.8, Coat_Weight=coat, Coat_Roughness=.12)
        r = n.add('ShaderNodeAttribute', attribute_name='tone').outputs['Fac']
        mix = n.add('ShaderNodeVectorMath', {0: n.add('ShaderNodeRGB').outputs[0], 'Scale': r}, operation='SCALE')
        mix.inputs[0].links[0].from_socket.default_value = (*hexa(color), 1)
        n.tree.links.new(mix.outputs[0], b.inputs['Base Color'])
        if through:  # thin foil lets some light through, so the inner strips are lit too
            t = n.add('ShaderNodeBsdfTranslucent', {'Color': (*hexa(color), 1)})
            n.tree.links.new(n.add('ShaderNodeMixShader', {0: through, 1: b.outputs[0], 2: t.outputs[0]}).outputs[0], next(o for o in n.tree.nodes if o.type == 'OUTPUT_MATERIAL').inputs['Surface'])
        return m
    return once(name, make)


def tinsel(name, pts, *, r=.032, per=9000, seed=1, mat=None, n=300, closed=False, width=.0013, bend=.35, line=None, core='#8e0f16', count=None, short=.55, lean=.45):
    """A flexible core with many thin shiny strips. Each strip is a flat ribbon of three parts, a little bent and turned."""
    line = curve(pts, n, closed) if line is None else line
    mat = mat or tinsel_mat('Tinsel red', '#c4121b', .20)
    d = np.linalg.norm(np.diff(line, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(d)])
    rng = np.random.default_rng(seed)
    m = round((count or int(per * s[-1])) / L.THIN)
    width = width * min(L.THIN, 8.) ** .6
    u = np.sort(rng.uniform(0, s[-1], m))
    c = np.stack([np.interp(u, s, line[:, k]) for k in range(3)], -1)
    T = unit(np.stack([np.interp(u, s, np.gradient(line, axis=0)[:, k]) for k in range(3)], -1))
    q = rng.normal(size=(m, 3))
    out = unit(q - T * (q * T).sum(1)[:, None])
    D = unit(out + T * rng.normal(0, lean, m)[:, None])
    side = unit(np.cross(D, T + rng.normal(0, .8, (m, 3))))
    big = r * rng.uniform(short, 1.12 if short < .8 else 1.04, m)[:, None] * (1 - .22 * (rng.uniform(0, 1, m) < .3)[:, None])
    k = rng.normal(0, bend, (m, 3))
    t = A(0, .5, 1.)[:, None, None]
    mid = c + D * big * t + k * big * t ** 2 * .45 - A(0, 0, 1) * big * t ** 2 * .10
    w = side * width / 2
    twist = np.cross(D, side) * width / 2
    a = mid + np.stack([w, w * .8 + twist * .5, w * .35 + twist * .5])
    b = mid - np.stack([w, w * .8 + twist * .5, w * .35 + twist * .5])
    p = np.stack([a[0], b[0], a[1], b[1], a[2], b[2]], 1).reshape(-1, 3)
    i = np.arange(m)[:, None] * 6
    f = np.concatenate([i + A([0, 1, 3, 2]).astype(int), i + A([2, 3, 5, 4]).astype(int)])
    ob = mesh(name, p, f, mat)
    ob.data.polygons.foreach_set('use_smooth', [False] * len(f))
    ob.data.attributes.new('tone', 'FLOAT', 'POINT').data.foreach_set('value', np.repeat(rng.uniform(.45, 1.35, m), 6).astype(np.float32))
    wire = rope(name + '_core', line, r * .26, plain('Tinsel core ' + core, core, .35), 10)  # a full red middle, so no dark band shows between the strips
    return [ob, wire]


# ---------- box ----------
def paint_box(w=880, h=760):
    """Our own child drawing for the box: the word Addobbi, a line, a fir, a shooting star and a small penguin. Felt pen strokes as soft discs along lines."""
    im = np.zeros((h, w, 4), np.float32)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rng = np.random.default_rng(31)

    def pen(pts, color, size=6., close=False, dark=.9):
        p = curve(np.array(pts, float), max(8, int(len(pts) * 26)), close) if len(pts) > 2 else np.linspace(pts[0], pts[1], 40)
        p = p + np.cumsum(rng.normal(0, .35, p.shape), 0) * .35
        c = np.array(L.linear(color), np.float32)
        for (x, y), r in zip(p, size * rng.uniform(.82, 1.12, len(p))):
            x0, x1, y0, y1 = int(max(x - r - 2, 0)), int(min(x + r + 3, w)), int(max(y - r - 2, 0)), int(min(y + r + 3, h))
            if x0 >= x1 or y0 >= y1: continue
            a = np.clip(r + .5 - np.hypot(xx[y0:y1, x0:x1] - x, yy[y0:y1, x0:x1] - y), 0, 1) * dark
            t = im[y0:y1, x0:x1]
            new = np.maximum(t[..., 3], a)
            k = (a / np.maximum(new, 1e-4))[..., None] * (a > .01)[..., None]
            t[..., :3] = t[..., :3] * (1 - k) + c * k
            t[..., 3] = new

    def fill(pts, color, step=9, size=5.5, dark=.72):
        """Fills an area with slanted pen strokes."""
        p = np.array(pts, float)
        for o in np.arange(-w, w + h, step):
            a, b = np.array([o, 0.]), np.array([o - h * .55, float(h)])
            hit = []
            for i in range(len(p)):
                c, d = p[i], p[(i + 1) % len(p)]
                M = np.array([b - a, c - d]).T
                if abs(np.linalg.det(M)) < 1e-6: continue
                t, u = np.linalg.solve(M, c - a)
                if 0 <= u < 1: hit.append(t)
            hit.sort()
            for t0, t1 in zip(hit[::2], hit[1::2]):
                pen([a + (b - a) * t0, a + (b - a) * t1], color, size, dark=dark)

    violet, red, green, yellow, brown, orange, blue = '#4a2a78', '#c8232a', '#2f8a3c', '#d9b21c', '#6b4326', '#d9731f', '#2857b8'
    # letters A d d o b b i, drawn as pen lines in a box of 1 x 1 each
    x, y0, s = 215., 48., 74.
    def put(lines, wide):
        nonlocal x
        for l in lines: pen([(x + a * s * 1.10, y0 + b * s * 1.42 + rng.normal(0, 1.5)) for a, b in l], violet, 8.4)
        x += wide * s * 1.10
    put([[(0, 1.35), (.28, .6), (.50, -.10), (.72, .6), (.95, 1.38)], [(.14, .85), (.5, .82), (.86, .84)]], 1.18)
    d = [[(.62, .55), (.35, .42), (.08, .72), (.12, 1.18), (.42, 1.32), (.64, 1.05), (.62, .55)], [(.66, -.18), (.64, .5), (.68, 1.34)]]
    put(d, .94); put(d, .94)
    put([[(.35, .48), (.06, .72), (.10, 1.18), (.42, 1.34), (.68, 1.05), (.60, .60), (.35, .48)]], .92)
    q = [[(.08, -.16), (.09, .6), (.08, 1.32)], [(.10, .75), (.40, .46), (.68, .78), (.60, 1.22), (.30, 1.36), (.09, 1.16)]]
    put(q, .90); put(q, .90)
    put([[(.12, .50), (.13, 1.32)], [(.12, .18), (.14, .20), (.12, .22)]], .4)
    pen([(325, 262), (455, 238), (600, 230), (720, 226)], red, 7.); pen([(720, 226), (560, 258), (510, 272)], red, 6.5); pen([(510, 272), (620, 262), (720, 266)], red, 6.)
    # fir
    # three steps, each wider than the one above, drawn with an unsteady hand
    side = [(0, 350)] + [q for k in range(3) for q in ((52 + 44 * k, 427 + 82 * k), (24 + 44 * k, 429 + 82 * k))][:-1]
    tree = [(332 + x + rng.normal(0, 4), y + rng.normal(0, 4)) for x, y in side] + [(332 - x + rng.normal(0, 4), y + rng.normal(0, 4)) for x, y in side[:0:-1]]
    fill(tree, green, 8); pen(tree, '#1f6a2c', 4.5, True)
    fill([(312, 597), (348, 597), (348, 636), (312, 636)], brown, 7); pen([(312, 597), (312, 636), (348, 636), (348, 597)], brown, 4)
    for a, b, c in ((330, 400, red), (300, 440, yellow), (365, 470, blue), (320, 500, red), (270, 520, blue), (385, 520, red), (345, 435, orange), (295, 495, yellow)):
        pen([(a, b + 45), (a + 2, b + 47)], c, 9.5)
    def five(cx, cy, r, color, turn=0., line='#a9830f'):
        a = np.arange(10) * math.pi / 5 - math.pi / 2 + turn
        k = np.where(np.arange(10) % 2 == 0, r, r * .45)
        p = np.stack([cx + np.cos(a) * k, cy + np.sin(a) * k], -1)
        fill(p, color, 6, 4.5)
        for i in range(10): pen([p[i], p[(i + 1) % 10]], line, 3.6)
    five(330, 335, 30, orange, .1); five(228, 340, 17, yellow, .3); five(700, 470, 14, yellow)
    # shooting star with a tail
    ray = lambda deg, long, off=0.: (550 + long * math.cos(rad(deg)) - off * math.sin(rad(deg)), 400 - long * math.sin(rad(deg)) - off * math.cos(rad(deg)))
    tail = [ray(32, 30, 22), ray(36, 130), ray(36, 245), ray(31, 215), ray(26, 238), ray(21, 208), ray(16, 230), ray(18, 120), ray(24, 30, -22)]
    fill(tail, yellow, 8, dark=.62)
    for a, b in ((ray(g, 35), ray(g, 225)) for g in (33, 26, 19)): pen([a, ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 16), b], '#b99212', 4)
    five(540, 425, 64, yellow, -.2)
    # small penguin
    oval = lambda cx, cy, rx, ry, n: [(cx + rx * math.sin(a) * (1 - .22 * math.cos(a)), cy - ry * math.cos(a)) for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    body = oval(728, 574, 80, 106, 12)
    fill(body, violet, 8, dark=.75)
    inner = oval(728, 602, 48, 60, 10)
    im_cut = np.array(inner, float)
    from_poly = lambda P: np.sum([((P[i][1] > yy) != (P[i - 1][1] > yy)) & (xx < (P[i - 1][0] - P[i][0]) * (yy - P[i][1]) / (P[i - 1][1] - P[i][1] + 1e-6) + P[i][0]) for i in range(len(P))], 0) % 2 == 1
    im[from_poly(im_cut)] *= np.array([1, 1, 1, 0], np.float32)
    pen(body, violet, 4.6, True)
    for a, b in ((706, 516), (748, 516)): pen([(a, b), (a + 1, b + 1)], '#f0e6d8', 11); pen([(a, b), (a + 1, b + 1)], '#20122e', 5)
    pen([(714, 536), (728, 554), (742, 536)], orange, 6); pen([(696, 682), (716, 688)], orange, 8); pen([(740, 688), (760, 682)], orange, 8)
    # a big red mark in one corner
    fill([(796, 757), (802, 560), (788, 420), (806, 250), (876, 236), (876, 757)], red, 7, 7, .8)
    return im


def cardboard():
    def make():
        im = bpy.data.images.new('Child drawing', 880, 760, alpha=True, float_buffer=True)
        im.colorspace_settings.name = 'Linear Rec.709'
        px = paint_box()
        im.pixels.foreach_set(px[::-1].ravel())
        im.pack()
        out = []
        for k in ('Cardboard', 'Cardboard drawing'):
            m, n, b = L.material(k, hexa('#a87c55'), .88, Specular_IOR_Level=.18)
            p = n.add('ShaderNodeTexCoord').outputs['Object']
            c = n.add('ShaderNodeTexNoise', {'Vector': p, 'Scale': 7., 'Detail': 6., 'Roughness': .65}).outputs[0]
            g = n.add('ShaderNodeTexNoise', {'Vector': n.add('ShaderNodeMapping', {0: p, 3: (9., 9., 160.)}).outputs[0], 'Scale': 1., 'Detail': 2.}).outputs[0]
            f = n.add('ShaderNodeMath', {0: g, 1: .10, 2: n.add('ShaderNodeMath', {0: c, 1: .90}, operation='MULTIPLY').outputs[0]}, operation='MULTIPLY_ADD').outputs[0]
            r = n.add('ShaderNodeMapRange', {0: f, 1: .34, 2: .66}).outputs[0]
            base = n.add('ShaderNodeMix', {'Factor': r, 'A': (*hexa('#977150'), 1), 'B': (*hexa('#bd9871'), 1)}, data_type='RGBA').outputs['Result']
            if k != 'Cardboard':
                t = n.add('ShaderNodeTexImage', {0: n.add('ShaderNodeVectorMath', {0: n.add('ShaderNodeUVMap', uv_map='UVMap').outputs[0], 1: (0., .085, 0.)}, operation='ADD').outputs[0]}, extension='CLIP')
                t.image = im
                base = n.add('ShaderNodeMix', {'Factor': t.outputs['Alpha'], 'A': base, 'B': t.outputs['Color']}, data_type='RGBA').outputs['Result']
            n.tree.links.new(base, b.inputs['Base Color'])
            n.tree.links.new(n.add('ShaderNodeBump', {'Height': f, 'Strength': .20, 'Distance': .002}).outputs[0], b.inputs['Normal'])
            out.append(m)
        out.append(L.material('Tape', hexa('#e4d2b6'), .20, Alpha=.30, Coat_Weight=.9, Coat_Roughness=.08)[0])
        return out
    return once('cardboard', make)


BOX = (.42, .56, .385)  # wide, deep, high


def box(name='box', flaps=None):
    """Open cardboard box. The bottom middle is 0, the drawing looks to -Y, the open side is up. flaps: angles in degrees for front, back, left, right."""
    plain_, drawn, tape = cardboard()
    w, d, h = BOX
    flaps = flaps or dict(front=-176, back=-176, left=3, right=-6)  # front and back are folded inside
    root = L.link(bpy.data.objects.new(name, None))
    rng = np.random.default_rng(8)

    def panel(tag, o, u, v, mat, uv=False, n=14, sag=.004):
        """Board from corner o with sides u and v, slightly uneven, 4 mm thick."""
        a, b = np.meshgrid(np.linspace(0, 1, n), np.linspace(0, 1, n))
        o, u, v = A(o), A(u), A(v)
        nrm = unit(np.cross(u, v))
        wob = sag * (np.sin(a * 5 + rng.uniform(0, 6)) * np.sin(b * 4 + rng.uniform(0, 6)))
        p = o + a[..., None] * u + b[..., None] * v + nrm * wob[..., None] * (4 * a * (1 - a) * b * (1 - b) + .15)[..., None]
        i = np.arange(n * n).reshape(n, n)
        f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
        m = np.stack([a, b], -1).reshape(-1, 2)
        ob = mesh(f'{name}_{tag}', p.reshape(-1, 3), f, mat, m[f])
        s = ob.modifiers.new('Thick', 'SOLIDIFY')
        s.thickness, s.offset = .0045, -1
        e = ob.modifiers.new('Soft edge', 'BEVEL')
        e.width, e.segments, e.limit_method = .0012, 2, 'ANGLE'
        ob.parent = root
        return ob
    x, y = w / 2, d / 2
    panel('front', (-x, -y, 0), (w, 0, 0), (0, 0, h), drawn)
    panel('back', (x, y, 0), (-w, 0, 0), (0, 0, h), plain_)
    panel('left', (-x, y, 0), (0, -d, 0), (0, 0, h), plain_)
    panel('right', (x, -y, 0), (0, d, 0), (0, 0, h), plain_)
    panel('bottom', (-x, y, 0), (w, 0, 0), (0, -d, 0), plain_)
    f = d / 2 * .92
    up = lambda deg, out: (A(out) * math.sin(rad(deg)) + A(0, 0, 1.) * math.cos(rad(deg))) * f
    tuck = lambda k: .009 if abs(flaps[k]) > 120 else 0.  # a flap that is folded inside lies behind its wall
    panel('flap_front', (-x, -y + tuck('front'), h), (w, 0, 0), up(flaps['front'], (0, -1, 0)), plain_, sag=.010)
    panel('flap_back', (x, y - tuck('back'), h), (-w, 0, 0), up(flaps['back'], (0, 1, 0)), plain_, sag=.010)
    panel('flap_left', (-x, y, h), (0, -d, 0), up(flaps['left'], (-1, 0, 0)), plain_, sag=.010)
    panel('flap_right', (x, -y, h), (0, d, 0), up(flaps['right'], (1, 0, 0)), plain_, sag=.010)
    for t, (o, u, v) in enumerate((((-x * .98, -y - .0018, h * .87), (w * .96, 0, 0), (0, 0, h * .12)), ((-x - .0018, -y + .10, h * .25), (0, -.10, 0), (0, 0, .045)), ((-x - .001, -y - .0018, h * .25), (.030, 0, 0), (0, 0, .045)), ((-x - .0015, -y + .06, h * .74), (0, -.060, 0), (0, 0, .055)),
                                   ((-.03, -y - .0015, 0), (.055, 0, 0), (0, 0, .09)), ((-x - .0015, .03, .0), (0, -.06, 0), (0, 0, h * .9)))):
        q = panel(f'tape{t}', o, u, v, tape, n=9, sag=.0016)
        q.modifiers['Thick'].thickness = .0004
    return root


# ---------- small things ----------
def pencil(name='pencil', long=.135):
    """Tip at 0, the rubber end up +Z."""
    r = .0052
    hexr = lambda n: [(r, 0)]
    p1, q1 = lathe([(.0001, 0), (.0012, .004), (r * .99, .021)], 6 * 6)
    p0, q0 = lathe([(.0001, 0), (.0013, .0042)], 24)
    p2, q2 = lathe([(r, .021), (r, long - .020)], 6)
    p3, q3 = lathe([(r * 1.02, long - .020), (r * 1.08, long - .0185), (r * 1.0, long - .017), (r * 1.08, long - .0155), (r * 1.0, long - .014), (r * 1.08, long - .0125), (r * 1.0, long - .010)], 30)
    p4, q4 = lathe([(r * .98, long - .010), (r * 1.0, long - .003), (r * .7, long - .0004), (.0001, long)], 30)
    ob = join_meshes(name, [(p1, q1, 1), (p0 * A(1.05, 1.05, 1) - A(0, 0, .0002), q0, 0), (p2, q2, 2), (p3, q3, 3), (p4, q4, 4)],
                     [plain('Pencil lead', '#241f22', .4), plain('Pencil wood', '#d9b182', .7), plain('Pencil yellow', '#eda01c', .35, Coat_Weight=.4), plain('Pencil metal', '#b9b3a8', .3, Metallic=1.), plain('Pencil rubber', '#dd7f86', .8)])
    return ob


def scissors(name='scissors', open_=16.):
    """Pivot at 0, blades to +Y, handles to -Y, flat in XY."""
    steel, black = plain('Scissor steel', '#6d6f76', .28, Metallic=1.), plain('Scissor handle', '#17171b', .38, Coat_Weight=.3)
    root = L.link(bpy.data.objects.new(name, None))
    for s in (1, -1):
        g = L.link(bpy.data.objects.new(f'{name}_half_{s}', None))
        g.parent, g.rotation_euler = root, (0, 0, s * rad(open_ / 2))
        blade = L.mesh_object(f'{name}_blade_{s}', [(-s * .001, -.012, 0), (s * .010, -.012, 0), (s * .0085, .040, 0), (s * .0008, .092, 0), (-s * .001, .092, 0)], [(0, 1, 2, 3, 4)], material=steel)
        m = blade.modifiers.new('Thick', 'SOLIDIFY'); m.thickness, m.offset = .0016, s
        a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
        ring = np.stack([-s * .021 + np.cos(a) * .0135, -.066 + np.sin(a) * .0195, 0 * a], -1)
        rim = rope(f'{name}_ring_{s}', ring, .0040, black, 12, True)
        arm = rope(f'{name}_arm_{s}', curve([(s * .004, -.004, s * .0008), (-s * .003, -.026, 0), (-s * .012, -.048, 0)], 14), np.linspace(.0052, .0042, 14), black, 12)
        for o in (blade, rim, arm): o.parent = g
    p, q = lathe([(.0001, .0034), (.0036, .0032), (.0042, .0022), (.0042, -.0022), (.0036, -.0032), (.0001, -.0034)], 24)
    pin = mesh(name + '_pin', p, q[:, ::-1], steel)
    pin.parent = root
    return root


def felt():
    def make():
        m, n, b = L.material('Red paper', hexa('#a50d18'), .9, Specular_IOR_Level=.08)
        z = n.add('ShaderNodeTexNoise', {'Vector': n.add('ShaderNodeTexCoord').outputs['Object'], 'Scale': 900., 'Detail': 3.}).outputs[0]
        n.tree.links.new(n.add('ShaderNodeBump', {'Height': z, 'Strength': .25, 'Distance': .0004}).outputs[0], b.inputs['Normal'])
        return m
    return once('felt', make)


def paper_star(name, r=.085, seed=1, curl=.006):
    """A star cut from red paper, lying in XY."""
    rng = np.random.default_rng(seed)
    a = np.arange(10) * math.pi / 5 + math.pi / 2
    k = np.where(np.arange(10) % 2 == 0, r, r * .43) * rng.uniform(.95, 1.05, 10)
    ring = np.stack([np.cos(a) * k, np.sin(a) * k], -1)
    m, rows = 6, 7
    t = np.arange(10 * m) / m
    edge = np.stack([np.interp(t, np.arange(11), np.append(ring[:, c], ring[0, c])) for c in (0, 1)], -1)
    v = np.concatenate([[[0., 0.]]] + [edge * (j + 1) / rows for j in range(rows)])
    i = np.arange(rows * 10 * m).reshape(rows, -1) + 1
    f = [(0, a, b) for a, b in zip(i[0], np.roll(i[0], -1))] + np.stack([i[:-1], i[1:], np.roll(i, -1, 1)[1:], np.roll(i, -1, 1)[:-1]], -1).reshape(-1, 4).tolist()
    f = [tuple(int(c) for c in q) for q in f]
    z = curl * (np.hypot(*v.T) / r) ** 2 * (np.sin(np.arctan2(v[:, 1], v[:, 0]) * 2 + rng.uniform(0, 6)) + .6)
    ob = L.mesh_object(name, np.stack([v[:, 0], v[:, 1], z], -1).tolist(), f, material=felt())
    m = ob.modifiers.new('Thick', 'SOLIDIFY'); m.thickness = .0014
    return ob


def sheet(name, w, h, mat, n=14, wave=.002, seed=1):
    rng = np.random.default_rng(seed)
    a, b = np.meshgrid(np.linspace(-.5, .5, n), np.linspace(-.5, .5, n))
    z = wave * np.sin(a * 4 + rng.uniform(0, 6)) * np.cos(b * 3 + rng.uniform(0, 6))
    i = np.arange(n * n).reshape(n, n)
    f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    ob = mesh(name, np.stack([a * w, b * h, z], -1).reshape(-1, 3), f, mat, np.stack([a + .5, b + .5], -1).reshape(-1, 2)[f])
    m = ob.modifiers.new('Thick', 'SOLIDIFY'); m.thickness = .0006
    return ob


def drawing(name='drawing'):
    """The Boy's sheet with a few pencil lines."""
    root = sheet(name, .20, .15, plain('Paper', '#e9e6e2', .85), wave=.0012, seed=5)
    k = plain('Pencil line', '#5a5560', .8)
    for i, p in enumerate(([(-.06, .02), (-.04, .045), (-.01, .03), (-.02, 0), (-.05, -.005), (-.06, .02)], [(.0, .0), (.02, .035), (.05, .03), (.06, 0), (.03, -.02), (0, 0)], [(-.05, -.03), (-.01, -.022), (.04, -.035)], [(-.02, .05), (.01, .055), (.03, .048)])):
        c = curve([(x, y, .0009) for x, y in p], 60)
        o = rope(f'{name}_line{i}', c, .0006, k, 5)
        o.parent = root
    return root


def car(name='car'):
    """Small rounded wooden toy car, front to -X."""
    red, pale, glass = plain('Car red', '#b5121a', .22, Coat_Weight=.8, Coat_Roughness=.05), plain('Car wood', '#d9b48a', .5), plain('Car window', '#2f5d78', .12, Coat_Weight=1.)
    root = L.link(bpy.data.objects.new(name, None))
    f = lambda p: joins(.016, np.maximum(egg(p, (0, 0, .040), (.092, .043, .030)), -9), egg(p, (.010, 0, .068), (.048, .037, .034)))
    def cut(p):
        q = f(p)
        for x in (-.052, .052):
            for y in (-.040, .040): q = -join(-q, limb(p, (x, y - .010, .024), (x, y + .010, .024), .024, .024), .004)
        return -join(-q, p[:, 2] - .014, .006)
    p, q = surface(cut, (-.11, -.06, 0), (.11, .06, .12), .0036)
    body = mesh(name + '_body', p, q, red)
    win, wq = surface(lambda p: np.maximum(np.maximum(f(p) - .0008, -(f(p) + .004)), np.maximum(np.abs(p[:, 2] - .076) - .011, np.abs(np.abs(p[:, 0] - .010) - .022) - .015)), (-.08, -.05, .055), (.08, .05, .11), .0026)
    parts = [body, mesh(name + '_windows', win, wq, glass)]
    p, q = lathe([(.0001, .0085), (.010, .0085), (.0185, .0070), (.0208, .0045), (.0208, -.0045), (.0185, -.0070), (.0001, -.0070)], 36)
    for x in (-.052, .052):
        for y in (-1, 1):
            w = mesh(f'{name}_wheel_{x}_{y}', p @ A([[1, 0, 0], [0, 0, 1], [0, -1, 0]]).T * A(1, y, 1) + A(x, y * .038, .021), q if y > 0 else q[:, ::-1], pale)
            parts.append(w)
    for o in parts: o.parent = root
    return root


def book(name, size, color, seed=1):
    """Closed book lying flat, spine to -Y, lower side at 0."""
    w, d, h = size
    root = L.link(bpy.data.objects.new(name, None))
    cover = plain('Book ' + color, color, .55, Coat_Weight=.15)
    page = once('pages', lambda: L.material('Book pages', hexa('#d8c7ab'), .8)[0])
    for o in (block(name + '_low', (w, d, .003), cover, .001, (0, 0, .0015)), block(name + '_top', (w, d, .003), cover, .001, (0, 0, h - .0015)), block(name + '_spine', (w, .004, h), cover, .0015, (0, -d / 2 + .001, h / 2)), block(name + '_pages', (w - .010, d - .010, h - .006), page, .001, (0, .002, h / 2))):
        o.parent = root
    return root


def wood(name, dark, light, scale=1., rough=.42, coat=.15):
    """Fine straight grain along the object's own X."""
    def make():
        m, n, b = L.material(name, hexa(light), rough, Coat_Weight=coat, Coat_Roughness=.25)
        p = n.add('ShaderNodeTexCoord').outputs['Object']
        q = n.add('ShaderNodeMapping', {0: p, 3: (1.6 * scale, 26. * scale, 26. * scale)}).outputs[0]
        a = n.add('ShaderNodeTexNoise', {'Vector': q, 'Scale': 1.4, 'Detail': 7., 'Roughness': .62, 'Distortion': .9}).outputs[0]
        r = n.add('ShaderNodeMapRange', {0: a, 1: .30, 2: .72}).outputs[0]
        c = n.add('ShaderNodeMix', {'Factor': r, 'A': (*hexa(dark), 1), 'B': (*hexa(light), 1)}, data_type='RGBA').outputs['Result']
        n.tree.links.new(c, b.inputs['Base Color'])
        n.tree.links.new(n.add('ShaderNodeBump', {'Height': a, 'Strength': .15, 'Distance': .001}).outputs[0], b.inputs['Normal'])
        return m
    return once(name, make)
