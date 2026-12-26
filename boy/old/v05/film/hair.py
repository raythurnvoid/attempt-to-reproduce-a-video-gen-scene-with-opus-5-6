"""Hair of the three people. Every lock starts on the scalp and grows step by step: it keeps its direction, bends towards a wanted direction, sinks with its
weight and stays outside the head and the body. Around each lock lie many fine hairs that come together at the tip. All in head space, one design per person."""
import math
import bpy
import numpy as np
import look as L
from head import A, ease, bump, unit, rad, egg, join, limb

hexa = lambda c: A(L.linear(c))


def material(name, rough=.30, radial=.42, coat=.0):
    m = bpy.data.materials.new(name)
    t = m.node_tree
    n = L.Nodes(t)
    out = next(q for q in t.nodes if q.type == 'OUTPUT_MATERIAL')
    b = n.add('ShaderNodeBsdfHairPrincipled', {'Roughness': rough, 'Radial Roughness': radial, 'Coat': coat, 'IOR': 1.5, 'Random Roughness': .1})
    b.parametrization = 'COLOR'
    t.links.new(n.add('ShaderNodeAttribute', attribute_name='col').outputs['Color'], b.inputs['Color'])
    t.links.new(b.outputs[0], out.inputs['Surface'])
    return m


class Scalp:
    """The head as a solid for the hair, with the body under it when it is given."""

    def __init__(self, h, body=None):
        self.h, self.body = h, body

    def far(self, p):
        shape = p.shape[:-1]
        f = self.h.mass(p.reshape(-1, 3), nose=False, socket=False).reshape(shape)
        if self.body is not None:
            f = np.minimum(f, self.body(p.reshape(-1, 3)).reshape(shape))
        return f

    def way(self, p, e=.0015):
        """Direction away from the skin."""
        return unit(np.stack([self.far(p + A(*(e if i == k else 0 for i in range(3)))) - self.far(p - A(*(e if i == k else 0 for i in range(3)))) for k in range(3)], -1))

    def at(self, s, turn):
        o, v = self.h.rays(np.asarray(s, float), np.asarray(turn, float))
        return self.h.cast(o, v, nose=False, socket=False)

    def grow(self, root, start, length, want, lift, steps=22, hold=9., hug=lambda t: 0.):
        """root (n, 3), start (n, 3), length (n,). want(p, t) gives the pull at a place, lift(t) the least distance to the skin, hug(t) how much a hair comes back to that distance. Returns paths and their outward side."""
        n = len(root)
        p, d, step = root.copy(), unit(start), (length / (steps - 1))[:, None]
        path, side = [p.copy()], [self.way(p)]
        for i in range(1, steps):
            t = i / (steps - 1)
            over = np.clip((self.far(p) - lift(t)) / .02, 0, 1.6)[:, None]
            d = unit(d + (want(p, t) - self.way(p) * over * hug(t)) * step * 100 / hold)
            q = p + d * step
            far, out = self.far(q), self.way(q)
            room = lift(t)
            push = np.maximum(room - far, 0)[:, None]
            q = q + out * push
            d = unit(unit(q - p) * .7 + d * .3)
            p = q
            path.append(p.copy())
            side.append(out)
        return np.stack(path, 1), np.stack(side, 1)

    def spread(self, path, side, count, wide, thick, seed, *, tip=.10, root=1., ragged=.18, frizz=.0008, keep=.0008, turn=0., middle=.75):
        """Fine hairs around every lock. wide and thick in metres per lock. Returns points (m, k, 3), the lock number and the place across the lock."""
        rng = np.random.default_rng(seed)
        n, k, _ = path.shape
        count = max(2, round(count / L.THIN))
        lock = np.repeat(np.arange(n), count)
        m = len(lock)
        r, a = np.sqrt(rng.uniform(0, 1, m)), rng.uniform(0, 2 * math.pi, m)
        u, v = r * np.cos(a), r * np.sin(a)
        t = np.linspace(0, 1, k)
        prof = np.interp(t, [0, .25, .65, 1], [root, 1., middle, tip])
        T = unit(np.gradient(path, axis=1))
        S = unit(np.cross(T, side))
        N = np.cross(S, T)
        w = np.broadcast_to(wide, (n,))[lock][:, None] * prof
        h = np.broadcast_to(thick, (n,))[lock][:, None] * np.interp(t, [0, .25, .65, 1], [.3, 1., middle, tip])
        ang = np.broadcast_to(turn, (n,))[lock][:, None] * t
        U, V = u[:, None] * np.cos(ang) - v[:, None] * np.sin(ang), u[:, None] * np.sin(ang) + v[:, None] * np.cos(ang)
        end = 1 - ragged * rng.uniform(0, 1, m) ** 1.6
        x = t[None] * end[:, None] * (k - 1)
        i = np.minimum(x.astype(int), k - 2)
        f = (x - i)[..., None]
        take = lambda q: q[lock[:, None], i] * (1 - f) + q[lock[:, None], i + 1] * f
        p = take(path) + take(S) * (U * w)[..., None] + take(N) * (V * h)[..., None]
        wob = np.cumsum(rng.normal(0, 1, (m, k, 3)), 1) * (t ** 1.2)[None, :, None] * frizz * .45
        p = p + wob
        far = self.far(p)
        p = p + self.way(p) * np.maximum(keep + .0025 * t[None] - far, 0)[..., None]
        first = p[:, 0]
        p[:, 0] = first - self.way(first) * (self.far(first) + .0010)[:, None]
        return p, lock, u


def object_(name, p, lock, u, mat, color, *, radius=.00006, seed=1, light=None, lock_tone=.16, hair_tone=.14, root_dark=.35, bold=.0, bold_by=2.6, fine=.72):
    """fine: how much thinner a hair is at its end. bold: share of thicker hairs, they show as single strands in the picture. color: (m, k, 3) or a function of (points, lock, share along). Thickness in metres."""
    rng = np.random.default_rng(seed)
    m, k, _ = p.shape
    t = np.linspace(0, 1, k)
    c = np.broadcast_to(color, (m, k, 3)).copy() if not callable(color) else color(p, lock, t)
    c = c * np.exp(rng.normal(0, lock_tone, lock.max() + 1))[lock][:, None, None] * np.exp(rng.normal(0, hair_tone, m))[:, None, None]
    c = c * (1 - root_dark * ease(.30, 0, t))[None, :, None]
    r = radius * min(L.THIN, 8.) ** .6 * (1 - fine * ease(.55, 1, t))[None] * rng.uniform(.8, 1.2, m)[:, None] * np.where(rng.uniform(0, 1, m) < bold, bold_by, 1.)[:, None]
    i = np.round(np.linspace(0, k - 1, max(5, round(k * L.POINTS)))).astype(int)  # the renderer draws a smooth curve, so about half of the points give the same hair for half of the memory
    ob = L.curves(name, p[:, i], r[:, i], np.clip(c[:, i], 0, 1), mat)
    return ob


def hang(where):
    """The long hair turns with the head at its roots and hangs from the body lower down. where: an empty on the body, at the place the head had when the hair was made."""
    g = bpy.data.node_groups.new('Hang ' + where.name, 'GeometryNodeTree')
    for way in ('INPUT', 'OUTPUT'): g.interface.new_socket('Geometry', in_out=way, socket_type='NodeSocketGeometry')
    n = L.Nodes(g)
    pos = n.add('GeometryNodeInputPosition').outputs[0]
    there = n.add('GeometryNodeObjectInfo', {'Object': where}, transform_space='RELATIVE').outputs['Transform']
    z = n.add('ShaderNodeSeparateXYZ', {0: pos}).outputs[2]
    low = n.add('ShaderNodeMapRange', {'Value': z, 'From Min': .0, 'From Max': -.17, 'To Min': 0., 'To Max': .92}, interpolation_type='SMOOTHSTEP').outputs[0]
    far = n.add('ShaderNodeMapRange', {'Value': n.add('GeometryNodeSplineParameter').outputs['Factor'], 'From Min': .15, 'From Max': .60}, interpolation_type='SMOOTHSTEP').outputs[0]
    k = n.add('ShaderNodeMath', {0: low, 1: far}, operation='MULTIPLY').outputs[0]
    new = n.add('ShaderNodeVectorMath', {0: n.add('FunctionNodeTransformPoint', {'Vector': pos, 'Transform': there}).outputs[0], 1: pos}, operation='SUBTRACT').outputs[0]
    out = n.add('GeometryNodeSetPosition', {'Geometry': n.add('NodeGroupInput').outputs[0], 'Offset': n.add('ShaderNodeVectorMath', {0: new, 'Scale': k}, operation='SCALE').outputs[0]}).outputs[0]
    g.links.new(out, n.add('NodeGroupOutput').inputs[0])
    return g


def through_all(P, steps):
    """A smooth line through the places of every lock: (n, k, 3) -> (n, steps, 3), even steps along each line."""
    Q = np.concatenate([2 * P[:, :1] - P[:, 1:2], P, 2 * P[:, -1:] - P[:, -2:-1]], 1)
    t = np.linspace(0, 1, 12, endpoint=False)[None, :, None]
    out = [.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3)
           for a, b, c, d in ((Q[:, i:i + 1], Q[:, i + 1:i + 2], Q[:, i + 2:i + 3], Q[:, i + 3:i + 4]) for i in range(Q.shape[1] - 3))]
    out = np.concatenate(out + [P[:, -1:]], 1)
    s = np.concatenate([np.zeros((len(P), 1)), np.cumsum(np.linalg.norm(np.diff(out, axis=1), axis=2), 1)], 1)
    return np.stack([np.stack([np.interp(np.linspace(0, w[-1], steps), w, o[:, k]) for k in range(3)], -1) for w, o in zip(s, out)])


def between(a, b, t):
    """The shortest way on a ball from direction a to direction b. t: (n, k)."""
    w = np.arccos(np.clip((a * b).sum(-1), -1, 1))[:, None]
    return (np.sin((1 - t) * w)[..., None] * a[:, None] + np.sin(t * w)[..., None] * b[:, None]) / np.sin(np.maximum(w, 1e-4))[..., None]


def way_to(polar, round_, sign=1.):
    """A direction from the middle of the head: polar angle from the top, then round the head from the face, in degrees."""
    p, r = np.broadcast_arrays(np.radians(polar), np.radians(round_))
    return np.stack([sign * np.sin(p) * np.sin(r), -np.sin(p) * np.cos(r), np.cos(p)], -1)


# How low the hair starts, all round: turn from the front in radians -> place on the chart (0 crown, 1 under the chin).
LINE = dict(dad=([0, .30, .55, .85, 1.10, 1.30, 1.6, 2.2, 3.2], [.215, .212, .200, .245, .385, .455, .500, .78, .90]),
            boy=([0, .4, .66, .85, .98, 1.07, 1.25, 1.42, 1.6, 2.2, 3.2], [.248, .246, .240, .275, .335, .455, .520, .490, .475, .76, .84]),
            mum=([0, .35, .7, 1.0, 1.3, 1.6, 2.2, 3.2], [.184, .193, .226, .322, .478, .600, .86, .95]))


def cap(who, h):
    """How much of the scalp shows through: 1 inside the hairline, 0 outside, with a soft uneven edge."""
    c = h.chart(h.co)
    s, turn = np.hypot(*c.T), np.abs(np.arctan2(c[:, 0], -c[:, 1]))
    edge = np.interp(turn, *LINE[who]) + .010 * np.sin(turn * 41 + 1) * np.sin(turn * 17)
    a, b = dict(dad=(.012, -.030), boy=(-.034, -.085), mum=(-.050, -.110))[who]
    if who == 'boy': edge = edge - .018 * bump(turn, 1.2, .28)  # in front of the ear the short hair is enough
    k = ease(edge + a, edge + b, s) * (h.co[:, 2] > -.13)
    for ear in ('ear_L', 'ear_R'):
        k[h.tag[ear]] = 0
    return k


def clear(sc, s, turn, *more):
    """Only the places that do not lie on or behind the ear shell."""
    p = sc.at(s, turn)
    e = sc.h.d['ear']
    gap = np.hypot((p[:, 1] - e['at'][0]) / .36, (p[:, 2] - e['at'][1]) / .52) / e['size']
    ok = gap > (1. if sc.h.name == 'dad' else .80)
    return [q[ok] for q in (s, turn, *more)]


# ---------- Dad: short grey sides, a dark tousled crown that rises and sweeps back to his left ----------
def dad(h, mat):
    sc, out = Scalp(h), []
    dark, grey, pale = hexa('#17151a'), hexa('#3b3a43'), hexa('#676872')
    line = lambda turn: np.interp(np.abs(turn), *LINE['dad'])
    M = h.mid
    skin = lambda v: h.cast(np.repeat(M[None], len(v), 0), v, nose=False, socket=False)

    def lay(name, way, lift, wide, thick, count, tone, flick, seed, tip=.05, curl=.0165):
        """Locks through a few places. way: (n, k, 3) directions from the middle of the head, lift: (n, k) metres over the skin, flick: metres that single tips stand out."""
        rng = np.random.default_rng(seed)
        n, k, _ = way.shape
        t = np.linspace(0, 1, k)
        out_ = unit(way[:, -1] + A(0, -.1, .5)) * (rng.uniform(0, 1, n) ** 2 * flick)[:, None] + rng.normal(0, .16, (n, 3)) * np.broadcast_to(flick, n)[:, None]
        P = np.stack([skin(way[:, i]) + way[:, i] * lift[:, i:i + 1] + out_ * float(ease(.62, 1., t[i])) for i in range(k)], 1)
        path = through_all(P, 28)
        side = np.stack([sc.way(path[:, i]) for i in range(28)], 1)
        s = np.linspace(0, 1, 28)[None]  # every lock swings to its own side once, so they cross and open
        swing = np.sin(2 * math.pi * rng.uniform(.6, 1.1, n)[:, None] * s + rng.uniform(0, 6.3, n)[:, None]) * ease(.05, .5, s) * rng.uniform(.2, 1., n)[:, None] * curl
        path = path + unit(np.cross(unit(np.gradient(path, axis=1)), side)) * swing[..., None]
        p, lock, u = sc.spread(path, side, count, wide * rng.uniform(.65, 1.3, n), thick, seed + 1, tip=tip, frizz=.0005, turn=rng.normal(0, .8, n), root=.85, ragged=.22)
        part = rng.normal(0, .13, n)[lock]
        few = (rng.uniform(0, 1, len(p)) < .08)[:, None] * .35
        def colour(p, lock, t):
            g = .08 + tone + part[:, None] + .62 * ease(.35, 1., t)[None] + .12 * ease(.02, .10, p[..., 0]) - .22 * np.abs(u)[:, None] ** 3 + few
            g = np.clip(g, 0, 1.5)[..., None]
            return np.where(g < 1, dark + (grey - dark) * g, grey + (pale - grey) * (g - 1) * 2)
        out.append(object_(f'dad_hair_{name}', p, lock, u, mat, colour, seed=seed + 2, radius=.000075, lock_tone=.24, hair_tone=.18, bold=.06))

    # rows of locks from his right temple over the brow to his left temple. Each rises from the hairline in a bow. On his right they go back, in the middle back and over, on his left they fall to the side
    row = [0, .22, .45, .62, .80, 1]
    for name, n, back, polar, round_, high, wide, tone, flick, seed in (
            ('under', 40, .035, [46, 34, 26, 30, 44, 53], [-128, -140, -190, -260, -275, -280], .024, .0125, -.12, .006, 301),
            ('front', 34, .004, [40, 28, 20, 25, 38, 49], [-120, -135, -200, -265, -278, -282], .050, .0110, -.06, .046, 311),
            ('second', 32, .070, [44, 34, 30, 34, 44, 54], [-125, -145, -200, -255, -270, -276], .056, .0100, .0, .058, 321),
            ('tuft', 26, .055, [40, 26, 18, 27, 38, 47], [-110, -110, -140, -285, -290, -290], .058, .0070, .04, .062, 361),
            ('crest', 26, .110, [34, 24, 13, 15, 25, 36], [-105, -115, -165, -262, -284, -288], .062, .0062, .02, .052, 371)):  # short tips that stand up along the top
        rng = np.random.default_rng(seed)
        q = (np.arange(n) + rng.uniform(.1, .9, n)) / n
        turn = np.interp(q, [0, 1], [-1.12, 1.0])
        d0 = unit(sc.at(line(turn) - back - rng.uniform(0, .020, n), turn) - M)
        d1 = way_to(np.interp(q, row, polar) + rng.normal(0, 3, n), np.interp(q, row, round_) + rng.normal(0, 5, n))
        t = np.linspace(0, 1, 8)
        way = between(d0, d1, np.repeat((t ** 1.25)[None], n, 0))
        way = unit(way + A(-.10, 0, 0) * (np.sin(math.pi * t) * (1 - t))[None, :, None])  # a slight C: first to his right, then over
        h_ = high * np.interp(q, [0, .15, .4, .7, 1], [.42, .74, 1., .84, .40]) * rng.uniform(.82, 1.16, n)
        lay(name, way, h_[:, None] * np.interp(t, [0, .14, .30, .6, .85, 1], [.03, .50, .92, 1.04, .90, .74])[None], wide, .0075, 190, tone, flick * np.interp(q, [0, .25, .55, 1], [.25, .60, 1., .85]), seed + 1)  # the tips stand out most on his left
    # the crown behind them and the back of the head
    for name, n, a, b, high, flick, seed in (('crown', 46, (4, 34), (46, 66), .034, .020, 331), ('back', 60, (30, 62), (74, 104), .016, .004, 341)):
        rng = np.random.default_rng(seed)
        r = rng.uniform(95, 265, n)
        t = np.linspace(0, 1, 6)
        way = between(way_to(rng.uniform(*a, n), r), way_to(rng.uniform(*b, n), 180 + (r - 180) * .85 - 14), np.repeat(t[None], n, 0))
        lay(name, way, high * rng.uniform(.8, 1.2, n)[:, None] * np.interp(t, [0, .2, .55, 1], [.03, .8, 1., .55])[None], .0135, .0070, 130, -.02, flick, seed + 1)
    # a few loose locks that bow out over his left temple and curl at the end
    n, rng = 7, np.random.default_rng(351)
    q = np.linspace(0, 1, n)
    turn = .62 + .26 * q
    d0 = unit(sc.at(line(turn) - .012, turn) - M)
    t = np.linspace(0, 1, 7)
    polar = np.degrees(np.arccos(d0[:, 2]))[:, None] + np.array([0, -4, -5, -2, 3, 7, 8.])[None] * rng.uniform(.8, 1.15, n)[:, None]
    round_ = np.degrees(np.arctan2(d0[:, 0], -d0[:, 1]))[:, None] + np.array([0, 5, 14, 23, 28, 27, 33.])[None] * rng.uniform(.85, 1.15, n)[:, None]
    lay('temple', way_to(polar, round_), np.array([.001, .017, .026, .024, .016, .011, .015])[None] * rng.uniform(.8, 1.2, n)[:, None], .0085, .0055, 150, .02, .004, 352)
    # three thin locks hang on the forehead and turn up at the end
    n, rng = 3, np.random.default_rng(381)
    turn = np.array([.52, .58, .66])
    d0 = unit(sc.at(line(turn) - .010, turn) - M)
    polar = np.degrees(np.arccos(d0[:, 2]))[:, None] + np.array([0, -5, -6, -3, 2, 6, 6.])[None] * np.array([.9, 1.1, 1.])[:, None]
    round_ = np.degrees(np.arctan2(d0[:, 0], -d0[:, 1]))[:, None] + np.array([0, 4, 9, 14, 20, 27, 33.])[None] * np.array([1., .85, .95])[:, None]
    lay('curl', way_to(polar, round_), np.array([.001, .013, .017, .014, .009, .008, .013])[None] * np.ones((n, 1)), .0055, .0045, 120, .06, .0, 382)
    # sides and back: short, dense, combed back and down
    rng = np.random.default_rng(70)
    n = 3300
    turn = rng.uniform(.62, math.pi, n) * rng.choice([-1, 1], n)
    low = line(turn)
    s = low - rng.uniform(0, 1, n) * np.maximum(low - .14, .03)
    s, turn, low = clear(sc, s, turn, low)
    n = len(s)
    root = sc.at(s, turn)
    def want(p, t):
        return np.stack([0 * p[:, 0], 1.0 + 0 * p[:, 0], -.40 - 1.1 * ease(.02, .10, p[:, 1])], -1)
    size = np.interp(s / low, [0, .55, 1], [.046, .034, .016]) * rng.uniform(.8, 1.2, n)
    ear = ease(.98, 1.12, np.abs(turn)) * ease(2.0, 1.8, np.abs(turn))  # over the ear the hair ends at the hairline
    size = size * (1 - ear) + np.minimum(size, (low - s) * .15 + .006 * rng.uniform(.5, 1.2, n)) * ear
    path, side = sc.grow(root, sc.way(root) * .8 + want(root, 0) * .6, size, want, lambda t: .0025 + .0065 * t, steps=12, hold=2.4, hug=lambda t: 1.)
    p, lock, u = sc.spread(path, side, 22, .0048, .0026, 71, tip=.22, frizz=.0004, ragged=.3)
    base = rng.normal(.86, .20, n)[lock]
    def colour(p, lock, t):
        g = np.clip(base[:, None] + .25 * t[None], 0, 1.15)[..., None]
        return dark * (1 - g) + (grey * .8 + pale * .2) * g
    out.append(object_('dad_hair_sides', p, lock, u, mat, colour, seed=73, radius=.000062, root_dark=.2))
    return out


# ---------- the Boy: a side part, a thick chestnut sweep to his left with loose tips, short round the ears ----------
def boy(h, mat):
    sc, out = Scalp(h), []
    dark, mid, warm = hexa('#1a0a0b'), hexa('#2f1515'), hexa('#472420')
    line = lambda turn: np.interp(np.abs(turn), *LINE['boy'])

    def put(name, s, turn, size, want, start, lift, wide, thick, count, seed, hold=3.4, tip=.08, base=0., hug=lambda t: 1., steps=24, tone=.18, few=.10, **kw):
        rng = np.random.default_rng(seed)
        n = len(turn)
        root = sc.at(s, turn)
        path, side = sc.grow(root, start(root), size, want, lift, steps=steps, hold=hold, hug=hug)
        e = h.d['ear']  # no lock lies over the ear
        free = (np.hypot((path[..., 1] - e['at'][0]) / .36, (path[..., 2] - e['at'][1]) / .54) / e['size']).min(1) > 1.04
        path, side, wide, thick, n = path[free], side[free], wide[free], thick[free], int(free.sum())
        p, lock, u = sc.spread(path, side, count, wide, thick, seed + 1, tip=tip, frizz=.0005, turn=rng.normal(0, .7, n), **kw)
        lit = rng.normal(.45 + base, tone, n)[lock]
        def colour(p, lock, t):
            g = np.clip(lit[:, None] + .30 * ease(.3, 1, t)[None] + (rng.uniform(0, 1, len(p)) < few)[:, None] * .4, 0, 1.3)[..., None]
            return np.where(g < .5, dark + (mid - dark) * g * 2, mid + (warm - mid) * (g - .5) * 2)
        out.append(object_('boy_hair_' + name, p, lock, u, mat, colour, seed=seed + 2, radius=.000070, lock_tone=.10, hair_tone=.10))

    part = -.66  # the part lies on his right
    M = h.mid
    skin = lambda v: h.cast(np.repeat(M[None], len(v), 0), v, nose=False, socket=False)
    # rows of locks from the part over the head to his left. share: where on this way they start and end, high: height over the head, flick: how much the tips stand up
    for name, n, f0, f1, high, flick, wide, tone, seed in (('under', 46, .02, .62, .012, .2, .0125, -.12, 101), ('far', 46, .34, .92, .015, .6, .0120, -.06, 111), ('sweep', 44, .0, .68, .032, .9, .0110, .02, 121),
                                                           ('over', 44, .16, .88, .037, 2.0, .0100, .05, 131), ('tuft', 40, .42, .86, .043, 4.2, .0078, .10, 141), ('fringe', 22, .10, .90, .016, 1.0, .0085, .0, 161)):
        rng = np.random.default_rng(seed)
        q = (np.arange(n) + rng.uniform(.1, .9, n)) / n  # 0 at the forehead, 1 at the crown
        if name == 'fringe': q = q * .24  # these lie over the hairline of the forehead
        turn = np.interp(q, [0, .5, 1], [part, part - .35, -2.3])
        s0 = np.interp(q, [0, .5, 1], [.236, .180, .150])
        d0 = unit(sc.at(s0, turn) - M)
        d1 = way_to(np.interp(q, [0, .5, 1], [43, 51, 64]) + rng.normal(0, 2, n), np.interp(q, [0, .5, 1], [40, 78, 140]) + rng.normal(0, 3, n))
        a, b = f0 + rng.uniform(-.04, .06, n), f1 + rng.uniform(-.10, .06, n)
        t = np.linspace(0, 1, 8)
        way = between(d0, d1, a[:, None] + (b - a)[:, None] * t[None])
        if name == 'fringe': way = unit(way + A(0, -.13, -.10) * np.sin(math.pi * t * .8)[None, :, None] * rng.uniform(.6, 1.2, n)[:, None, None])
        lift = high * rng.uniform(.8, 1.2, n)[:, None] * (np.interp(t, [0, .14, .4, .75, 1], [.03, .75, 1.05, .80, .45])[None] + ease(.5, 1., t)[None] * np.interp(q, [0, .35, .6], [.75, .45, 0.])[:, None])
        g = np.arange(n) // 5  # five neighbours end together, so the sweep has a few thick tips
        wild = rng.normal(0, 1, (n, 3)) * .0010 + rng.normal(0, 1, (n, 3))[g] * .0032 + A(.001, -.001, .008) * rng.uniform(.2, 1.6, n)[g][:, None]
        b = f1 + rng.uniform(-.08, .05, n)[g] + rng.uniform(-.02, .02, n)
        places = [skin(way[:, k])[:, None] + (way[:, k] * lift[:, k:k + 1])[:, None] + (wild * flick * float(ease(.55, 1., t[k])))[:, None] for k in range(8)]
        path = through_all(np.concatenate(places, 1), 26)
        side = np.stack([sc.way(path[:, k]) for k in range(26)], 1)
        p, lock, u = sc.spread(path, side, 120, wide * rng.uniform(.7, 1.25, n), .0060, seed + 1, tip=.12, frizz=.0004, turn=rng.normal(0, .8, n), root=.8, ragged=.16)
        lit = rng.normal(.31 + tone, .13, n)[lock]
        def colour(p, lock, t, lit=lit, few=(rng.uniform(0, 1, len(p)) < .08)[:, None] * .35):
            c = np.clip(lit[:, None] + .16 * bump(t, .45, .25)[None] + few, 0, 1.2)[..., None]
            return np.where(c < .5, dark + (mid - dark) * c * 2, mid + (warm - mid) * (c - .5) * 2)
        out.append(object_('boy_hair_' + name, p, lock, u, mat, colour, seed=seed + 2, radius=.000066, lock_tone=.14, hair_tone=.16, bold=.05))
    # sides and back: combed back and down in clear locks, longer over the ears
    n = 1500
    rng = np.random.default_rng(141)
    turn = np.concatenate([rng.uniform(-math.pi, part - .05, n // 2), rng.uniform(.80, math.pi, n - n // 2)])
    low = line(turn)
    s = low - rng.uniform(0, 1, n) * np.maximum(low - .10, .03)
    s, turn, low = clear(sc, s, turn, low)
    n = len(s)
    size = np.interp(s / low, [0, .5, 1], [.095, .064, .030]) * rng.uniform(.80, 1.15, n)
    ear = ease(1.05, 1.20, np.abs(turn)) * ease(1.95, 1.75, np.abs(turn))  # over the ear the hair ends at the hairline
    long_ = low - s > np.where(ear > .2, .035, np.where(np.abs(turn) < 1.5, .022, 0.))  # no tiny tufts right at the edge, they look like dots
    s, turn, low, size, ear = (q[long_] for q in (s, turn, low, size, ear))
    n = len(s)
    size = size * (1 - ear) + np.minimum(size, (low - s) * .155 + .007 * rng.uniform(.5, 1.2, n)) * ear
    def want(p, t):
        side = np.sign(p[:, 0])
        return np.stack([0 * side, .50 * ease(-.010, .050, p[:, 1]) - .06, -1.1 + 0 * side], -1)  # straight down before the ear, back behind it
    # fine single hairs on the hairline beside the face, so it ends soft
    n_ = 900
    turn_ = rng.uniform(.70, 1.62, n_) * rng.choice([-1, 1], n_)
    s_ = line(turn_) + rng.uniform(-.028, .010, n_)
    s_, turn_ = clear(sc, s_, turn_)
    put('edge', s_, turn_, rng.uniform(.012, .026, len(s_)), want, lambda q: sc.way(q) * .22 + A(0, 0, -.9) + A(0, .65, .2) * ease(-.010, .050, q[:, 1])[:, None] + rng.normal(0, .20, q.shape), lambda t: .0012 + .003 * t, np.full(len(s_), .0050), np.full(len(s_), .0014), 7, 161, hold=2.4, tip=.4, base=-.06, ragged=.4, steps=10, tone=.2)
    put('sides', s, turn, size, want, lambda q: sc.way(q) * .45 + A(0, 0, -.9) + A(0, .65, .2) * ease(-.010, .050, q[:, 1])[:, None] + rng.normal(0, .20, q.shape), lambda t: .003 + .0125 * math.sin(math.pi * min(t * .7 + .05, 1)), .0135 * np.clip((low - s) / .09, .32, 1.), .0056 * np.clip((low - s) / .06, .3, 1.), 62, 151, hold=2.4, tip=.32, base=-.06, ragged=.30, steps=18, tone=.26, few=.16)
    # a smooth top layer over the sides: every lock runs from the sweep straight down to the hairline, before the ear, over it and round the back
    n, rng = 200, np.random.default_rng(171)
    turn = np.concatenate([np.linspace(-math.pi, part - .02, 112), np.linspace(.74, math.pi, 88)]) + rng.normal(0, .012, n)
    low = line(turn)
    a, b = low * rng.uniform(.42, .60, n), low - rng.uniform(.0, .026, n)
    t = np.linspace(0, 1, 7)
    spots = [sc.at(a + (b - a) * k, turn + np.sign(turn) * .10 * k * ease(1.5, 2.1, np.abs(turn))) for k in t]
    P = np.stack([q + sc.way(q) * (up * rng.uniform(.8, 1.2, n))[:, None] for q, up in zip(spots, (.002, .012, .0165, .0165, .0135, .0085, .0035))], 1)
    path = through_all(P, 20)
    side = np.stack([sc.way(path[:, k]) for k in range(20)], 1)
    p, lock, u = sc.spread(path, side, 130, .0125 * rng.uniform(.8, 1.25, n), .0045, 172, tip=.34, frizz=.0004, turn=rng.normal(0, .5, n), root=.7, ragged=.12)
    lit = rng.normal(.40, .12, n)[lock]
    def colour(p, lock, t):
        c = np.clip(lit[:, None] + .12 * bump(t, .4, .3)[None] + (rng.uniform(0, 1, len(p)) < .08)[:, None] * .3, 0, 1.2)[..., None]
        return np.where(c < .5, dark + (mid - dark) * c * 2, mid + (warm - mid) * (c - .5) * 2)
    out.append(object_('boy_hair_comb', p, lock, u, mat, colour, seed=173, radius=.000066, lock_tone=.10, hair_tone=.14, bold=.04))
    return out


# ---------- Mum: a soft part, locks that rise from it, open from the brow, pass the cheeks and fall in big waves ----------
def mum(h, mat, body=None, down=(0, 0, -1.), ends=(-.225, -.335), wavy=1., calm=0.):
    """Every lock is one smooth line through a few places: the root at the part, over the head on a soft shell, past the cheek, then two waves down.
    down: which way gravity pulls, seen from the head. A bowed or turned head gets its own fall. ends: how far down the hair goes on her left and right. wavy: how deep the waves are. calm: how much lower the first wave starts, in metres."""
    sc, out = Scalp(h, body), []
    g = unit(A(down))
    dark, mid, pale = hexa('#241315'), hexa('#452b2b'), hexa('#ab948a')
    line = lambda turn: np.interp(np.abs(turn), *LINE['mum'])
    M, px = h.mid, .018  # the part runs a little to her left
    skin = lambda v: h.cast(np.repeat(M[None], len(v), 0), v, nose=False, socket=False)

    def layer(name, n, sign, a, b, lift, low, wide, thick, count, tone, seed, span=1., sweep=0.):
        """a, b: distance of the roots from the part. lift: height over the head. low: how far down the lock ends.
        span: only the front share of the part. sweep: degrees that the lock swings back below the brow, like a long fringe."""
        rng = np.random.default_rng(seed)
        q = np.clip((np.arange(n) + rng.uniform(.2, .8, n)) / n, 0, 1)  # 0 at the forehead, 1 at the back
        q = q * span
        along = np.interp(q, [0, .55, 1], [-.189, .12, .52])
        off = (rng.uniform(a, b, n) * np.interp(q, [0, .3, 1], [1., 1.3, 1.8]) + .0015) * sign + px * 2 * ease(.9, .4, q)
        turn, s = np.arctan2(off, -along), np.hypot(along, off)
        s = np.minimum(s, line(turn) - .002 - rng.uniform(0, .016, n) * ease(1.2, .5, np.abs(turn)))  # an uneven edge over the forehead
        root = sc.at(s, turn)
        d0 = unit(root - M)
        # where it comes to ear height, in degrees round the head: beside the cheek at the front, the nape at the back
        side = np.interp(q, [0, .22, .5, 1], [50, 74, 118, 176]) + (9 if sign > 0 else 0) + rng.normal(0, 3, n)
        d1 = way_to(93., side, sign)
        fore = ease(.34, .04, q)  # the first locks rise from the forehead and swing back before they fall
        t = A(.10, .24, .46, .72, 1.)
        way = between(d0, d1, t[None] - fore[:, None] * A(.035, .035, .025, .01, 0.)[None])  # at the forehead it goes up first
        up = lift * (.68 if sign > 0 else 1.) * (1 - .26 * ease(.20, .45, q)[:, None] - .26 * ease(.45, .8, q)[:, None]) * (A(.30, .66, .98, 1., .92)[None] + A(0., .0, .03, .24, .45)[None] * ease(.05, .35, q)[:, None] * (.35 if sign > 0 else 1.)) * (1 - .30 * fore[:, None]) + fore[:, None] * A(.010, .012, .008, .003, .002)[None]
        P = [root[:, None]]
        for k in range(5):
            v = unit(way[:, k] + A(0, 1., 0) * (fore * A(.03, .045, .03, .01, .0)[k])[:, None])
            P.append((skin(v) + v * up[:, k:k + 1])[:, None])
        # below the ears it hangs free
        end = low * rng.uniform(.88, 1.06, n) * np.interp(q, [0, .5, 1], [1., 1.02, .96])
        top = P[-1][:, 0, 2]
        r0 = np.hypot(P[-1][:, 0, 0], P[-1][:, 0, 1] - M[1])  # it goes on from where the lock left the head
        for u in np.linspace(0, 1, 13)[1:]:
            z = top + (end - top) * u
            r = np.interp(u, [0, .3, .6, 1], [.135, .143, .134, .120]) * np.interp(side, [60, 90, 130, 180], [1.04, 1.0, .90, .74]) * (.84 if sign > 0 else 1.) + (lift - .018) * .7
            r = r0 + (r - r0) * ease(0, .62, u)
            ang = np.radians(side + (4 * u if sign > 0 else -24 * u * ease(.6, .1, q)) + sweep * u ** 1.2)
            p = np.stack([sign * r * np.sin(ang), M[1] - r * np.cos(ang), z], -1)
            P.append((p + (g / max(-g[2], .3) + A(0, 0, 1.)) * (top - z)[:, None] * .85)[:, None])
        path = through_all(np.concatenate(P, 1), 58)
        # long soft waves from the height of the eyes on. Locks beside each other wave almost together, so they stay large and calm
        s = np.concatenate([np.zeros((n, 1)), np.cumsum(np.linalg.norm(np.diff(path, axis=1), axis=2), 1)], 1)
        away = np.stack([sc.way(path[:, i]) for i in range(58)], 1)
        across = unit(np.cross(unit(np.gradient(path, axis=1)), away))
        w = math.pi * np.interp(s * rng.uniform(.96, 1.04, n)[:, None], [.0, .13, .24, .335, .43, .525, .62], [-1.0, -.5, .5, 1.5, 2.5, 3.5, 4.5]) + ((0. if sign < 0 else math.pi) + np.interp(q, [0, 1], [.0, 1.5]) + rng.normal(0, .34, n)[np.arange(n) // 4] + rng.normal(0, .08, n))[:, None]  # forward beside the eye, back beside the mouth, then round curls. Four neighbours curl together
        big = (np.interp(s - calm, [.08, .15, .26, .45], [0, .011, .026, .025]) * wavy * (.55 if sign > 0 else 1.) * rng.uniform(.8, 1.2, n)[:, None])
        path = path + across * (big * np.sin(w))[..., None] + away * (big * .55 * (np.cos(w) + .3))[..., None]
        for i in range(1, 58):  # it lies on the shoulders, never in them
            room = min(.0015 * i, lift * .55)
            for _ in range(2): path[:, i] += sc.way(path[:, i]) * np.maximum(room - sc.far(path[:, i]), 0)[:, None]
        for _ in range(2): path[:, 1:-1] = path[:, 1:-1] * .5 + (path[:, 2:] + path[:, :-2]) * .25
        side_ = np.stack([sc.way(path[:, i]) for i in range(58)], 1)
        p, lock, u = sc.spread(path, side_, count, wide * rng.uniform(.8, 1.2, n), thick, seed + 1, tip=.12, frizz=.0004, middle=.72, ragged=.12, turn=rng.normal(0, .9, n), root=.8)
        lit = rng.normal(.25 + tone, .11, n)[lock]
        streak = (rng.uniform(0, 1, len(p)) < .28)[:, None] * .80
        def colour(p, lock, t):
            c = np.clip(lit[:, None] + streak + .20 * bump(t, .20, .16)[None] + .06 * ease(.5, 1, t)[None], 0, 1.25)[..., None]
            return np.where(c < .5, dark + (mid - dark) * c * 2, mid + (pale - mid) * (c - .5) * 1.6)
        out.append(object_(f'mum_hair_{name}_{"L" if sign > 0 else "R"}', p, lock, u, mat, colour, seed=seed + 4, radius=.000064, lock_tone=.22, hair_tone=.24, root_dark=.12, bold=.08, fine=.45))
    for sign in (1, -1):
        low = ends[0] if sign > 0 else ends[1]
        k = 5 * (sign > 0)
        layer('under', 40, sign, .070, .200, .010, low, .0200, .0065, 100, -.16, 231 + k)
        layer('inner', 42, sign, .030, .110, .021, low - .005, .0195, .0070, 125, -.05, 221 + k)
        layer('outer', 42, sign, .008, .050, .042, low, .0185, .0070, 160, .06, 211 + k)
        layer('top', 40, sign, .001, .016, .056, low + .015, .0170, .0062, 170, .14, 201 + k)
        layer('fringe', 24, sign, .001, .018, .056, low * .74, .0145, .0062, 180, .20, 251 + k, span=.26, sweep=40.)  # these swing back over the others and end just as low
        layer('loose', 48, sign, .001, .080, .061, low + .006, .0095, .0060, 11, .30, 241 + k)
    # fine short hairs along the hairline, so it has no hard step where the two sides meet
    rng = np.random.default_rng(261)
    n = 420
    turn = rng.uniform(-1.15, 1.15, n)
    root = sc.at(line(turn) + rng.uniform(-.010, .005, n), turn)
    way = np.where(turn > px / .2, 1., -1.)[:, None]
    size = rng.uniform(.018, .040, n)
    pull = lambda p, t: way * A(1.15, 0, 0) + A(0, .75, .20 - .75 * t)
    path, side = sc.grow(root, way * A(1., 0, 0) + A(0, .30, .35), size, pull, lambda t: .002 + .016 * math.sin(math.pi * min(t * .75, 1)), steps=14, hold=3.2, hug=lambda t: .6)
    p, lock, u = sc.spread(path, side, 16, .0050, .0024, 262, tip=.35, frizz=.0006, ragged=.35)
    lit = rng.uniform(.25, .75, n)[lock]
    out.append(object_('mum_hair_edge', p, lock, u, mat, lambda p, lock, t: np.broadcast_to((mid * (1 - lit[:, None]) + pale * lit[:, None] * .8)[:, None], p.shape), seed=263, radius=.000052, lock_tone=.14, hair_tone=.14, root_dark=.05))
    return out


def beard(h, mask):
    """Short dense beard on the skin. Every hair keeps the skin points under its root, so it can follow the jaw and the smile."""
    rng = np.random.default_rng(90)
    f = np.array([q for q in h.faces if len(q) == 4] + [list(q) + [q[2]] for q in h.faces if len(q) == 3])
    m = mask[f].mean(1)
    P = h.co[f]
    area = .5 * np.linalg.norm(np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]), axis=1)
    thin = m ** 1.1 * (.40 + .60 * ease(-.060, -.115, P.mean(1)[:, 1] * 0 + P.mean(1)[:, 2]) * ease(.085, .040, np.abs(P.mean(1)[:, 0])))  # dense on the chin, light on the cheeks
    thin = np.maximum(thin, m ** 1.25 * .95 * (P.mean(1)[:, 2] > h.d['mouth']['z']) * (np.abs(P.mean(1)[:, 0]) < .052))  # the moustache is as dense as the chin
    n = 40000 if L.THIN <= 4 else 16000
    pick = rng.choice(len(f), n, p=thin * area / (thin * area).sum())
    a, b = rng.uniform(0, 1, (2, n))
    w = np.stack([(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b], -1)
    root = (P[pick] * w[..., None]).sum(1)
    sc = Scalp(h)
    out = sc.way(root)
    x = root[:, 0]
    down = np.stack([np.sign(x) * .12 - x * 3.0, -.35 + 0 * x, -1.0 + 0 * x], -1)
    lip = root[:, 2] > h.d['mouth']['z']
    down[lip] = np.stack([np.clip(x[lip] / .012, -1, 1), 0 * x[lip] - .1, -.75 + 0 * x[lip]], -1)
    comb = unit(down - out * (down * out).sum(1)[:, None] + rng.normal(0, .28, (n, 3)))
    chin = np.exp(-(x / .035) ** 2) * ease(-.12, -.15, root[:, 2])
    size = (.0046 + .0034 * chin) * rng.uniform(.55, 1.15, n) * np.where(rng.uniform(0, 1, n) < .05, 1.7, 1.) * np.where(np.abs(x) > .085, .7, 1) * (.45 + .55 * m[pick])
    t = np.linspace(0, 1, 5)[None, :, None]
    p = root[:, None] + (out[:, None] * (.62 * t - .12 * t ** 2) + comb[:, None] * (.42 * t + .34 * t ** 2)) * size[:, None, None]
    p[:, 0] -= out * .0004
    return p, f[pick], w


STYLE = dict(dad=dad, mum=mum, boy=boy)
SCALP = dict(dad='#2a1f1e', mum='#77615a', boy='#33211d')
