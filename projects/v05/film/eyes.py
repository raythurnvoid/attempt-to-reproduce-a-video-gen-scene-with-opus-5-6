"""Eyeballs with a hollow iris under a clear bulge, lashes and brows. All built from numbers of the head design."""
import math
import bpy
import numpy as np
import look as L
from head import A, ease, bump, unit, mesh, rad


def materials():
    m, n, b = L.material('Eyeball', rough=.32, Specular_IOR_Level=.35, Subsurface_Weight=.12, Subsurface_Radius=(.004, .002, .0015), Subsurface_Scale=1.)
    n.tree.links.new(n.add('ShaderNodeAttribute', attribute_name='col').outputs['Color'], b.inputs['Base Color'])
    n.tree.links.new(n.add('ShaderNodeAttribute', attribute_name='glow').outputs['Fac'], b.inputs['Emission Strength'])
    n.tree.links.new(n.add('ShaderNodeAttribute', attribute_name='col').outputs['Color'], b.inputs['Emission Color'])
    c = bpy.data.materials.new('Clear film')
    t = c.node_tree
    n = L.Nodes(t)
    out = next(q for q in t.nodes if q.type == 'OUTPUT_MATERIAL')
    clear = n.add('ShaderNodeMath', {0: 1., 1: n.add('ShaderNodeAttribute', attribute_name='soft').outputs['Fac']}, operation='SUBTRACT').outputs[0]  # dark eyes mirror less of the bright room
    gl = n.add('ShaderNodeBsdfGlossy', {'Color': clear, 'Roughness': .045})
    fr = n.add('ShaderNodeFresnel', {'IOR': 1.38})
    mix = n.add('ShaderNodeMixShader', {0: fr.outputs[0], 1: n.add('ShaderNodeBsdfTransparent').outputs[0], 2: gl.outputs[0]})
    t.links.new(mix.outputs[0], out.inputs['Surface'])
    return dict(eye=m, film=c, lash=L.material('Lashes', L.linear('#2c1c18'), .55)[0], wet=L.material('Wet corner', L.linear('#d98f84'), .22, Subsurface_Weight=.3, Subsurface_Radius=(.003, .001, .001))[0])


def ball(name, r, look, mats):
    """One eyeball at its own origin, looking to -Y. look: iris (share of the radius), pupil (share of the iris), dark, light, white."""
    edge = math.asin(look['iris'])
    rows = np.concatenate([np.linspace(0, edge, 34), np.linspace(edge, math.pi, 40)[1:]])
    cols = 96
    t = np.linspace(0, 2 * math.pi, cols, endpoint=False)
    a = np.repeat(rows[:, None], cols, 1)
    k = np.clip(a / edge, 0, 1)
    inn = a <= edge + 1e-6
    depth = np.where(inn, r * math.cos(edge) - r * .085 * ease(1, .86, k) + r * .055 * k ** 2 * (k < 1), r * np.cos(a))
    wide = np.where(inn, r * look['iris'] * k, r * np.sin(a))
    p = np.stack([wide * np.cos(t), -depth, wide * np.sin(t)], -1)
    # Colours: dark pupil, streaks, a dark rim, white with a little warmth at the back.
    rng = np.random.default_rng(look.get('seed', 4))
    streak = sum(rng.uniform(.4, 1) * np.sin(t * f + rng.uniform(0, 6)) for f in (13, 21, 34, 47, 71)) / 3.2
    dark, light, white = (A(L.linear(look[q])) for q in ('dark', 'light', 'white'))
    pu = look['pupil']
    f = ease(pu * .98, .80, k) * (.72 + .28 * streak) + .22 * bump(k, pu + .16, .10) * (1 + .5 * streak)
    low = ease(.3, -.9, np.sin(t))[None] * .55 + .45  # more light in the lower half, as in a real lens
    c = dark + (light - dark) * np.clip(f * low, 0, 1.2)[..., None]
    c *= (1 - .78 * ease(.84, .99, k))[..., None]
    c *= ease(pu * .90, pu * 1.06, k)[..., None] * .97 + .03
    shade = ease(edge * .94, edge * 1.20, a)[..., None]  # a soft edge, no hard disc
    w = white * (1 - A(.10, .22, .24) * ease(.9, 1.7, a)[..., None])
    c = np.where(inn[..., None], c, w * shade + c * (1 - shade))
    i = np.arange(len(rows) * cols).reshape(len(rows), cols)
    q = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)
    ob = mesh(name, p.reshape(-1, 3), q[:, ::-1].tolist(), mats['eye'])
    paint(ob, c.reshape(-1, 3)[:len(ob.data.vertices)])
    g = ob.data.attributes.new('glow', 'FLOAT', 'POINT')
    g.data.foreach_set('value', (np.where(inn, look.get('glow', .10) * f * low, 0)).astype(np.float32).ravel())
    # The clear film over all of it, with a low bulge over the iris.
    rows = np.linspace(0, 1.9, 60)
    a = np.repeat(rows[:, None], cols, 1)
    R = r * (1.004 + look.get('bulge', .030) * np.clip(1 - (a / (edge * 1.18)) ** 2, 0, 1) ** 1.2)
    p = np.stack([R * np.sin(a) * np.cos(t), -R * np.cos(a), R * np.sin(a) * np.sin(t)], -1)
    i = np.arange(len(rows) * cols).reshape(len(rows), cols)
    q = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)
    f = mesh(name + '_film', p.reshape(-1, 3), q[:, ::-1].tolist(), mats['film'])
    f.data.attributes.new('soft', 'FLOAT', 'POINT').data.foreach_set('value', np.full(len(f.data.vertices), look.get('soft', 0.), np.float32))
    f.parent = ob
    f.visible_shadow = f.visible_diffuse = False
    return ob


def paint(ob, color, name='col'):
    c = ob.data.attributes.new(name, 'FLOAT_COLOR', 'POINT')
    rgba = np.ones((len(ob.data.vertices), 4), np.float32)
    rgba[:, :3] = color
    c.data.foreach_set('color', rgba.ravel())


def strands_mesh(pts, radius, sides=3):
    """Thin tapered hairs as one mesh. pts (n, k, 3), radius (k,) or (n, k). Returns points (n, k, sides, 3) and faces."""
    n, k, _ = pts.shape
    d = unit(np.gradient(pts, axis=1))
    ref = np.where(np.abs(d[..., 2:]) < .9, A(0, 0, 1.), A(1., 0, 0))
    u = unit(np.cross(d, ref))
    v = np.cross(d, u)
    t = np.arange(sides) * 2 * math.pi / sides
    r = np.broadcast_to(radius, (n, k))[..., None, None]
    p = pts[:, :, None] + r * (u[:, :, None] * np.cos(t)[:, None] + v[:, :, None] * np.sin(t)[:, None])
    i = np.arange(n * k * sides).reshape(n, k, sides)
    f = np.stack([i[:, :-1], np.roll(i, -1, 2)[:, :-1], np.roll(i, -1, 2)[:, 1:], i[:, 1:]], -1).reshape(-1, 4)
    return p.reshape(-1, 3), f


def lashes(h, look, seed=3):
    """Points of the lashes of the left eye for a set of lid rings, so the same lashes can follow every lid control."""
    rng = np.random.default_rng(seed)
    half = h.U // 2
    up_n, low_n = look.get('up', 70), look.get('low', 34)
    uu = np.sort(rng.uniform(.07, .99, up_n)) * half
    ul = (np.sort(rng.uniform(.12, .92, low_n)) * half + half) % h.U
    clump = np.concatenate([np.repeat(rng.normal(0, .10, up_n // 3 + 1), 3)[:up_n], rng.normal(0, .12, low_n)])
    size = np.concatenate([look.get('long', .0085) * (.55 + .45 * np.sin(math.pi * np.clip(uu / half, 0, 1) ** 1.5)) * rng.uniform(.8, 1.08, up_n), look.get('short', .0036) * rng.uniform(.7, 1.1, low_n)])
    u = np.concatenate([uu, ul])
    i, w = u.astype(int) % h.U, (u % 1)[:, None]
    is_up = np.arange(len(u)) < up_n
    out_side = (np.clip(np.where(is_up, uu.tolist() + [0] * low_n, h.U - u) / half, 0, 1) - .40)
    k = 6
    t = np.linspace(0, 1, k)

    def at(rings):
        a, b, c = (rings[q][i] * (1 - w) + rings[q][(i + 1) % h.U] * w for q in (0, 1, 4))
        out = unit(b - h.E)
        along = unit(b - c)  # points into the opening of the eye, over the lid edge
        lead = unit(out * 1.0 + along * .35 + h.er * (out_side * .9 + clump)[:, None])
        sign = np.where(is_up, 1., -1.)[:, None]
        curl = unit(np.where(is_up[:, None], h.eu * 1. + out * .35, -h.eu * .8 + out * .5))
        s = size[:, None, None] * t[None, :, None]
        bend = (t[None, :, None] ** 1.8) * size[:, None, None] * np.where(is_up, look.get('curl', .75), .35)[:, None, None]
        return b[:, None] + lead[:, None] * s * .9 + curl[:, None] * bend
    r = look.get('thick', .00026) * (1 - t) ** .7 + .00003
    return at, r


def brow_hairs(h, look, seed=8):
    """Roots, shape and side of the hairs of the left brow: they lie on the brow, grow up at the nose and sweep to the temple."""
    rng = np.random.default_rng(seed)
    b = h.d['brows']
    n, k = look.get('count', 520), 7
    q = rng.beta(1.15, 1.25, n)
    q = np.where(q < .06, q + .06 + .10 * rng.uniform(0, 1, n), q)  # no single hairs before the brow begins
    if look.get('start'): q = np.where(q < look['start'] * rng.uniform(0, 1, n), .25 + .6 * rng.uniform(0, 1, n), q)  # a brow that begins thin and soft
    line_x = np.interp(q, [0, .5, 1], [b['in'][0], b['top'][0], b['out'][0]])
    a = np.polyfit([b['in'][0], b['top'][0], b['out'][0]], [b['in'][1], b['top'][1], b['out'][1]], 2)
    thick = look.get('high', .0050) * (.72 + .55 * np.sin(math.pi * np.clip(q * .85 + .12, 0, 1))) * (1 - .55 * ease(.70, 1, q)) * np.minimum(1, .55 + q * 6)
    off = np.clip(rng.normal(0, .55, n), -1, 1)
    x, z = line_x, np.polyval(a, line_x) + off * thick
    size = look.get('long', .0125) * rng.uniform(.65, 1.1, n) * (1 - .35 * ease(.75, 1, q))
    turn = np.interp(q, [0, .12, .35, .75, 1], np.radians([78, 52, 24, 4, -18])) - off * rad(16) + rng.normal(0, rad(7), n)
    t = np.linspace(0, 1, k)
    slope = np.arctan(np.polyval(np.polyder(a), line_x))
    ang = turn[:, None] * (1 - .55 * t) + slope[:, None] * t * .8
    st = size[:, None] / (k - 1)
    X = x[:, None] + np.cumsum(np.cos(ang) * st, 1) - np.cos(ang[:, :1]) * st
    Z = z[:, None] + np.cumsum(np.sin(ang) * st, 1) - np.sin(ang[:, :1]) * st
    flat = np.stack([X, np.full_like(X, -.02), Z], -1).reshape(-1, 3)
    y = h.cast(flat, np.tile(A(0, -1., 0), (len(flat), 1)))[:, 1].reshape(X.shape)
    lift = look.get('stand', .0016) * np.sin(math.pi * np.minimum(t * .8 + .1, 1)) * rng.uniform(.5, 1.2, n)[:, None] - .0004
    return np.stack([X, y - lift, Z], -1), look.get('thick', .00033) * (1 - t * .85)
