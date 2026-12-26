"""Bodies and clothes. Each body is a few named masses round its joints. Clothes are a wider form of the same body, cut open at neck, wrists and hem,
and laid on it by a real cloth run, so every fold is a real fold. Person space: middle of the eyes at rest is 0, face to -Y, z up, metres."""
import hashlib
import math
import os
import bpy
import numpy as np
import look as L
from head import A, bump, ease, egg, join, limb, unit
from solid import border, curve, drape, joins, keep, mesh, points, rope, soften, surface

hexa = lambda c: A(L.linear(c))
HERE = os.path.dirname(os.path.abspath(__file__))
STITCH, ROW = .0031, .0025  # one knitted stitch, metres

# Joints for each pose. L is the person's left, on the right of the picture.
POSE = dict(
    mum_hold=dict(neck=(0, .045, -.225), chest=(0, .062, -.40), waist=(0, .075, -.56), hips=(0, .09, -.68), shoulder_L=(.150, .058, -.290), shoulder_R=(-.150, .058, -.290),
                  elbow_L=(.212, -.010, -.475), elbow_R=(-.212, -.015, -.465), wrist_L=(.150, -.205, -.485), wrist_R=(-.122, -.222, -.485)),
    mum_rest=dict(neck=(0, .045, -.225), chest=(0, .062, -.40), waist=(0, .075, -.56), hips=(0, .09, -.70), shoulder_L=(.152, .058, -.290), shoulder_R=(-.152, .058, -.290),
                  elbow_L=(.250, .000, -.490), elbow_R=(-.250, .005, -.490), wrist_L=(.192, -.195, -.540), wrist_R=(-.165, -.200, -.535)),
    boy_hold=dict(neck=(0, .040, -.205), chest=(0, .055, -.33), waist=(0, .065, -.46), hips=(0, .08, -.56), shoulder_L=(.099, .048, -.264), shoulder_R=(-.099, .048, -.264),
                  elbow_L=(.196, -.030, -.345), elbow_R=(-.196, -.025, -.345), wrist_L=(.088, -.180, -.335), wrist_R=(-.108, -.185, -.325)),
    boy_rest=dict(neck=(0, .040, -.205), chest=(0, .055, -.33), waist=(0, .065, -.46), hips=(0, .08, -.56), shoulder_L=(.100, .048, -.264), shoulder_R=(-.100, .048, -.264),
                  elbow_L=(.174, .000, -.374), elbow_R=(-.172, .000, -.372), wrist_L=(.138, -.170, -.378), wrist_R=(-.080, -.178, -.372)),
    dad_sit=dict(neck=(.008, .055, -.195), chest=(.024, .068, -.40), waist=(.038, .055, -.59), hips=(.045, .030, -.750), shoulder_L=(.224, .070, -.268), shoulder_R=(-.182, .070, -.268),
                 elbow_L=(.350, .130, -.545), elbow_R=(-.258, .170, -.545), wrist_L=(.450, .130, -.827), wrist_R=(-.302, .250, -.819)),
    dad_walk=dict(neck=(0, .055, -.195), chest=(0, .060, -.40), waist=(0, .065, -.56), hips=(0, .070, -.68), shoulder_L=(.195, .065, -.268), shoulder_R=(-.195, .065, -.268),
                  elbow_L=(.255, .040, -.520), elbow_R=(-.262, .030, -.515), wrist_L=(.215, -.215, -.560), wrist_R=(-.190, -.235, -.585)),
)
# the necks are short: the whole body comes up a little, the hands stay where they work
for k, up in (('mum_hold', .048), ('mum_rest', .034), ('boy_hold', .022), ('boy_rest', .026), ('dad_sit', .016), ('dad_walk', .016)):
    for j, v in POSE[k].items():
        if j[:5] != 'wrist' and not (k[:3] == 'dad' and j in ('waist', 'hips')): POSE[k][j] = (v[0], v[1], v[2] + up * (.5 if j[:5] == 'elbow' else 1.))
# Thickness of each person: chest, belly, seat, shoulder, upper arm, elbow, wrist
SIZE = dict(mum=dict(chest=(.138, .091, .135), belly=(.122, .085, .130), seat=(.140, .110, .11), top=.044, arm=.040, elbow=.034, wrist=.024, neck=.049, open=-.026, scoop=-.24, ring=.078),
            boy=dict(chest=(.094, .072, .115), belly=(.094, .072, .110), seat=(.104, .085, .09), top=.031, arm=.034, elbow=.029, wrist=.021, neck=.031, open=-.010, scoop=-.34, ring=.058),
            dad=dict(chest=(.178, .115, .165), belly=(.154, .106, .150), seat=(.160, .120, .11), top=.062, arm=.058, elbow=.048, wrist=.031, neck=.060, open=.010, scoop=-.30, ring=.068))


def torso(p, J, k, more=0.):
    J = {n: A(v) for n, v in J.items()}
    g = lambda r: tuple(A(r) + more)
    f = joins(.05, egg(p, J['chest'], g(k['chest'])), egg(p, J['waist'], g(k['belly'])), egg(p, J['hips'], g(k['seat'])))
    s = limb(p, J['shoulder_R'] * A(.82, 1, 1) + A(0, 0, .004), J['shoulder_L'] * A(.82, 1, 1) + A(0, 0, .004), k['top'] + more, k['top'] + more)
    n = limb(p, J['neck'] + A(0, 0, -.05), J['neck'] + A(0, 0, .10), k['neck'] + more * .5 + .006, k['neck'] + more * .3)
    return join(join(f, s, .06), n, .036)


def arm(p, J, k, t, more=0., end=0.):
    s, e, w = A(J['shoulder_' + t]), A(J['elbow_' + t]), A(J['wrist_' + t])
    w = w + unit(w - e) * end
    return join(limb(p, s, e, k['arm'] + more * 1.1, k['elbow'] + more), limb(p, e, w, k['elbow'] + more, k['wrist'] + more * .85), .02)


def body(J, k, thin=0.):
    def f(p):
        q = torso(p, J, k, -thin)
        for t in 'LR':
            q = join(q, arm(p, J, k, t, -thin, .05), .022)
        return q
    return f


def frame_of(d):
    d = unit(A(d))
    u = unit(np.cross(d, A(0, 0, 1.) if abs(d[2]) < .95 else A(0, -1., 0)))
    return u, np.cross(d, u), d


# ---------- cloth cache ----------
def kept(key, run, *numbers):
    """A cloth run is slow, so its points are stored under a name made from this code and all numbers. Only this folder is read."""
    read = lambda f: open(os.path.join(HERE, f), encoding='utf8').read()
    own, solid_, head_ = read('wear.py'), read('solid.py'), read('head.py')
    code = own.split('# ---------- ' + 'looks')[0] + solid_ + head_.split('class ' + 'Head')[0]
    if 'jeans' in key: code += own.split('LEGS = ' + 'dict(')[1]
    name = key + '-' + hashlib.sha256((code + repr(numbers)).encode()).hexdigest()[:12] + '.npz'
    at = os.path.join(HERE, '..', 'cloth', name)
    if not os.path.exists(at):
        os.makedirs(os.path.dirname(at), exist_ok=True)
        out = run()
        np.savez_compressed(at, **out)
        print('CLOTH run', name, len(out['p']))
    return dict(np.load(at))


# ---------- sweater ----------
def sweater(key, who, *, step=.0078, loose=.017, hem=-.60, sleeve=.012, more=.035, vee=None, floor=None, bend=.35, smooth=2):
    """Returns points, quads, which part each quad belongs to (0 body, 1 left, 2 right) and its place in stitches."""
    J, k = POSE[key], SIZE[who]
    N = A(J['neck'])
    lean = unit(A(0, k.get('scoop', -.42), 1.))  # how much lower the neckline lies in front
    top = N + A(0, 0, k.get('open', .012))

    def cloth(p):
        q = torso(p, J, k, loose)
        z = p[:, 2]
        q = q - .010 * ease(hem + .16, hem + .05, z)
        for t in 'LR':
            q = join(q, arm(p, J, k, t, sleeve, .02), .030)
        return q

    def run():
        lo, hi = A(-.50, -.40, min(hem - .03, J['wrist_L'][2] - .06, J['wrist_R'][2] - .06)), A(.56, .38, -.10)
        p, q = surface(cloth, lo, hi, step)
        sleeve_ = np.minimum(arm(p, J, k, 'L', sleeve, .02), arm(p, J, k, 'R', sleeve, .02)) < torso(p, J, k, loose) - .02
        # a round neck is cut only near the neck, so the shoulders stay covered
        near_neck = np.hypot(p[:, 0] - N[0], p[:, 1] - N[1]) < k.get('ring', 9.)
        ok = (((p - top) @ lean < 0) | ~near_neck) & ((p[:, 2] > hem) | sleeve_)  # only the body ends at the hem, a sleeve may hang lower
        for t in 'LR':
            e, w = A(J['elbow_' + t]), A(J['wrist_' + t])
            near = np.linalg.norm(p - w, axis=1) < .11
            ok &= ~(near & ((p - w) @ unit(w - e) > .004))
        if vee:
            zt, zb, half = vee
            ok &= ~((p[:, 1] < N[1] - .01) & (p[:, 2] > zb) & (np.abs(p[:, 0] - N[0]) < half * (np.maximum(p[:, 2] - zb, 0) / (zt - zb)) ** 1.35) & (np.abs(p[:, 0] - N[0]) < .12))
        p, q = keep(p, q, ok)
        rest = p.copy()
        b = border(len(p), q)
        near = np.where(b[:, None], 1., 0.)[:, 0]
        # fixed: the neck opening, the wrists and the V. The hem hangs free but stays tucked near the waist.
        neck_, wrists = (p[:, 2] > N[2] - .10) & b, np.zeros(len(p), bool)
        for t in 'LR':
            wrists |= b & (np.linalg.norm(p - A(J['wrist_' + t]), axis=1) < .10)
        low = b & (p[:, 2] < hem + .02) & ~wrists
        pin = np.where(neck_ | wrists | (b & ~low), 1., np.where(low, .6, 0.))
        shoulder = ease(N[2] - .075, N[2] - .02, p[:, 2])
        pin = np.maximum(pin, shoulder * .5)
        base = body(J, k, .004)
        floor_ = (lambda f: (lambda p: np.minimum(f(p), p[:, 2] - floor)))(base) if floor is not None else base
        s = drape(p, q, floor_, lo - .03, hi + .03, pin=pin, more=more, frames=34, bend=bend, stiff=16, weight=.35)
        s = soften(s, q, smooth, .45)
        return dict(p=s, q=q, rest=rest)
    d = kept(key + '_sweater', run, step, loose, hem, sleeve, more, vee, floor, bend, smooth)
    p, q, rest = d['p'], d['q'], d['rest']
    # which part, and the place in stitches, both from the shape before the fall
    dist = np.stack([torso(rest, J, k, loose)] + [arm(rest, J, k, t, sleeve, .02) for t in 'LR'], -1)
    for i, t in enumerate('LR'):  # a sleeve starts at a plane through the armpit
        s, e = A(J['shoulder_' + t]), A(J['elbow_' + t])
        side = 1 if t == 'L' else -1
        dist[:, i + 1] += np.where((rest[:, 0] - s[0] * .93) * side < -.02 * (s[2] - rest[:, 2]) / .1, 9., 0)
        dist[:, 0] += np.where((rest[:, 0] - s[0] * 1.04) * side > 0, 9., 0)
    part = dist[q].sum(1).argmin(1)
    uv = np.empty((len(q), 4, 2))
    c = A(J['chest'])
    x, y, z = (rest[q] - c).transpose(2, 0, 1)
    turn = np.arctan2(x, -y)
    mid = np.arctan2(x.mean(1), -y.mean(1))[:, None]
    turn = mid + (turn - mid + math.pi) % (2 * math.pi) - math.pi
    # even steps round the oval of the chest, not even angles
    a = np.linspace(-2 * math.pi, 2 * math.pi, 4001)
    rx, ry = k['chest'][0] + loose, k['chest'][1] + loose
    r = 1 / np.sqrt((np.sin(a) / rx) ** 2 + (np.cos(a) / ry) ** 2)
    way = np.concatenate([[0], np.cumsum(np.hypot(np.diff(r * np.sin(a)), np.diff(r * np.cos(a))))])
    way -= np.interp(0, a, way)
    girth = np.interp(math.pi, a, way) * 2
    around = round(girth / STITCH / 30) * 30
    uv[..., 0], uv[..., 1] = np.interp(turn, a, way) / girth * around + 2.2, (N[2] - .010 - rest[q][..., 2]) / ROW
    for i, t in enumerate('LR'):
        s, e, w = (A(J[n + '_' + t]) for n in ('shoulder', 'elbow', 'wrist'))
        on = part == i + 1
        r = rest[q[on]]
        u1, v1, d1 = frame_of(e - s)
        l1, l2 = np.linalg.norm(e - s), np.linalg.norm(w - e)
        d2 = unit(w - e)
        a1, a2 = (r - s) @ d1, (r - e) @ d2
        f = ease(-.03, .03, a2) * ease(l1 - .06, l1, a1 + .02)
        axis = s + d1 * np.clip(a1, -.1, l1)[..., None] * (1 - f)[..., None] + (e - s + d2 * np.clip(a2, 0, 1)[..., None]) * f[..., None]
        o = r - axis
        # turn the first frame into the second one, so the wales run on through the elbow
        ax = np.cross(d1, d2)
        sn, cs = np.linalg.norm(ax), d1 @ d2
        ax = ax / max(sn, 1e-9)
        rot = lambda v: v * cs + np.cross(ax, v) * sn + ax * (ax @ v) * (1 - cs)
        u2, v2 = rot(u1), rot(v1)
        U, V = unit(u1 * (1 - f)[..., None] + u2 * f[..., None]), unit(v1 * (1 - f)[..., None] + v2 * f[..., None])
        th = np.arctan2((o * V).sum(-1), (o * U).sum(-1))
        m = np.arctan2(np.sin(th).mean(1), np.cos(th).mean(1))[:, None]
        th = m + (th - m + math.pi) % (2 * math.pi) - math.pi
        n = round(2 * math.pi * (k['arm'] + sleeve) / STITCH / 30) * 30
        along = np.where(f > .5, l1 + a2, a1)
        uv[on, :, 0] = th / (2 * math.pi) * n
        # rows go on from the body at the shoulder, then follow the arm
        drop = N[2] - .010 - r[..., 2]
        g = ease(.05, .15, a1)
        uv[on, :, 1] = (drop * (1 - g) + (along - .10 + (N[2] - .010 - (s + d1 * .10)[2])) * g) / ROW
    return p, q, part, uv, rest


def tube_on(name, ring, up, high, mat, *, ribs=60, deep=.0012, thick=.004, flare=0., rows=10, skirt=.12):
    """A ribbed band (collar, cuff, hem) that starts at a closed ring of points and runs along up."""
    n = ribs * 6
    c = ring.mean(0)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(np.concatenate([ring, ring[:1]]), axis=0), axis=1))])
    x = np.linspace(0, s[-1], n, endpoint=False)
    r = np.stack([np.interp(x, s, np.append(ring[:, k], ring[0, k])) for k in range(3)], -1)
    up = np.broadcast_to(unit(A(up)), r.shape)
    out = r - c
    out = unit(out - up * (out * up).sum(1)[:, None])
    wave = np.sign(np.sin(np.arange(n) * 2 * math.pi / 6)) * np.abs(np.sin(np.arange(n) * 2 * math.pi / 6)) ** .6
    t = np.linspace(0, 1, rows)
    prof = [(-.004, -skirt), (thick * .8, -.02)] + [(thick * (1 + .25 * math.sin(math.pi * q)) + flare * q, q) for q in t] + [(thick * .55 + flare, 1.05), (flare - .001, 1.055), (flare - .003, 1.0), (flare * .5 - .004, .6), (-.005, .1)]
    p = np.stack([r + out * (o + (deep * wave if o > thick * .6 else 0 * wave))[:, None] + up * h * high for o, h in prof])
    m = len(prof)
    i = np.arange(m * n).reshape(m, n)
    f = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)
    q = p.reshape(-1, 3)
    nrm = np.cross(q[f[:, 2]] - q[f[:, 0]], q[f[:, 3]] - q[f[:, 1]])
    if (nrm * (q[f].mean(1) - c)).sum() < 0:
        f = f[:, ::-1]
    u = np.tile(np.arange(n) / 6 * 2, m)
    v = np.repeat([h * high / ROW for _, h in prof], n)
    uv = np.stack([u[f], v[f]], -1)
    uv[..., 0] = np.where(uv[..., 0] < uv[..., 0].max(1, keepdims=True) - ribs, uv[..., 0] + 2 * ribs, uv[..., 0])
    return mesh(name, q, f, mat, uv)


def loop_near(p, quads, c, reach):
    """The open edge close to a place, as an ordered closed line."""
    e = np.sort(np.concatenate([quads[:, [k, (k + 1) % 4]] for k in range(4)]), 1)
    u, n = np.unique(e, axis=0, return_counts=True)
    e = u[n == 1]
    e = e[np.linalg.norm(p[e].mean(1) - A(c), axis=1) < reach]
    nxt = {}
    for a, b in e:
        nxt.setdefault(a, []).append(b)
        nxt.setdefault(b, []).append(a)
    best, todo = [], set(nxt)
    while todo:
        line, last = [next(iter(todo))], None
        while len(line) < len(e) + 2:
            a = [q for q in nxt[line[-1]] if q != last]
            if not a or a[0] == line[0]:
                break
            last = line[-1]
            line.append(a[0])
        todo -= set(line)
        best = line if len(line) > len(best) else best
    r = p[best]
    for _ in range(6):
        r = .5 * r + .25 * (np.roll(r, 1, 0) + np.roll(r, -1, 0))
    return r


# ---------- looks ----------
def picture(name, rows):
    """A small picture made from our own numbers, one dot per stitch, packed in the file."""
    h, w, _ = rows.shape
    im = bpy.data.images.new(name, w, h, alpha=False, float_buffer=True)
    im.colorspace_settings.name = 'Linear Rec.709'
    px = np.ones((h, w, 4), np.float32)
    px[..., :3] = rows[::-1]
    im.pixels.foreach_set(px.ravel())
    im.pack()
    return im


def nordic(rows=300, sleeve=False):
    """Our own Christmas pattern: diamonds, a cream band with firs, zigzags, dots. 30 stitches wide, one row per knitted row."""
    red, cream, green = hexa('#8a0726'), hexa('#dccabb'), hexa('#1c4a30')
    im = np.tile(red, (rows, 30, 1))
    x = np.arange(30)
    def dot(r, c, col):
        if 0 <= r < rows:
            im[r, c % 30] = col
    top = 31  # above it the yoke stays plain red
    d = np.abs((x - 7) % 15 - 7)  # two diamonds per repeat
    d = np.minimum((x % 15), 15 - (x % 15))
    for i in range(-10, 11):  # tall diamonds, outlined twice, with a green heart
        for c in x:
            m = abs(i) * .72 + d[c]
            if 6.1 <= m < 7.5 or 2.7 <= m < 3.9: im[top + i, c] = cream
            if m < 2.7: im[top + i, c] = green
    for c in (7, 22):
        dot(top - 7, c, cream); dot(top - 8, c, cream)
    a = top + 12  # the cream field
    b = a + 51
    z = np.abs((x + 7) % 15 - 7)
    for c in x: im[top + 14 - int(round(1.43 * d[c])):b, c] = cream  # the field begins close under the diamonds
    for c in (7, 22):
        for r, e in ((9, 0), (10, -1), (10, 0), (10, 1), (11, 0)): dot(top + r, c + e, green)
    for c in (0, 15):
        for r, e in ((9, 0), (10, -1), (10, 0), (10, 1), (11, 0)):
            dot(a + r, c + e, green)
    t0 = a + 9
    for k, (h0, h1, w0, w1) in enumerate(((0, 8, 0, 4), (7, 16, 1.5, 6.5), (14, 25, 2.5, 9), (23, 34, 3.5, 11))):  # four tiers of a fir
        for r in range(h0, h1):
            w = w0 + (w1 - w0) * (r - h0) / (h1 - 1 - h0)
            for c in range(-12, 13):
                if abs(c) <= w: dot(t0 + r, 15 + c, green)
    for r in range(34, 39):
        for c in (-1, 0, 1): dot(t0 + r, 15 + c, green)
    for c in x:
        im[b - 3 + z[c]:b + 6, c] = red
        for r in (1, 6):
            for e in (0, 1): dot(b + r + z[c] + e, c, cream)
    for c in (0, 15):
        dot(b + 19, c + 7, cream); dot(b + 12, c, cream)
        for r, e in ((-9, 0), (-8, -1), (-8, 0), (-8, 1), (-7, 0)):
            dot(b + r, c, green) if e == 0 else dot(b + r, c + e, green)
    if sleeve:  # one more small band before the cuff
        e = rows - 34
        for c in x:
            for r in (0, 1): dot(e + z[c] // 2 + r, c, cream)
            dot(e + 7 + z[c] // 2, c, cream)
            im[e + 12 + z[c] // 2:, c] = cream
        for c in (0, 15):
            for r, k in ((0, 0), (1, -1), (1, 0), (1, 1), (2, 0)): dot(e + 22 + r, c + 7 + k, green)
    return im


def knit(name, color=None, image=None, *, deep=.0008, ribs=0., fuzz=.35, tone=.10, lit=None, fine=1.):
    """Knitted cloth. The map counts stitches, so each stitch is one small V with its own colour from the picture. lit: the warmer colour while the string of bulbs shines on it. fine: more and smaller stitches."""
    m, n, b = L.material(name, color if color is not None else (.5, .5, .5), .85, Specular_IOR_Level=.20, Sheen_Weight=fuzz, Sheen_Roughness=.45)
    t = n.tree
    mt = lambda op, a, b_=0., c=0.: n.add('ShaderNodeMath', {0: a, 1: b_, 2: c}, operation=op).outputs[0]
    uv = n.add('ShaderNodeSeparateXYZ', {0: n.add('ShaderNodeVectorMath', {0: n.add('ShaderNodeUVMap', uv_map='UVMap').outputs[0], 'Scale': fine}, operation='SCALE').outputs[0]})
    u, v = uv.outputs[0], uv.outputs[1]
    fx = mt('FRACT', u)
    a = mt('MULTIPLY', mt('ABSOLUTE', mt('SUBTRACT', fx, .5)), 2.)
    r = mt('ADD', v, mt('MULTIPLY', a, .8))
    fr = mt('FRACT', r)
    leg = mt('SUBTRACT', 1., mt('POWER', mt('ABSOLUTE', mt('MULTIPLY_ADD', a, 2., -1.)), 2.))
    row = mt('MULTIPLY_ADD', mt('SINE', mt('MULTIPLY', fr, math.pi)), .55, .45)
    h = mt('MULTIPLY', mt('POWER', leg, .5), row)
    if ribs:
        h = mt('ADD', h, mt('MULTIPLY', mt('SINE', mt('MULTIPLY', u, math.pi / 1.0)), ribs))
    noise = n.add('ShaderNodeTexNoise', {'Vector': n.add('ShaderNodeCombineXYZ', {0: mt('FLOOR', u), 1: mt('FLOOR', r)}).outputs[0], 'Scale': 7.31, 'Detail': 1.}).outputs[0]
    if image is not None:
        w, hh = image.size
        cx = mt('DIVIDE', mt('ADD', mt('FLOOR', mt('MODULO', mt('ADD', u, 3000.), float(w))), .5), float(w))
        cy = mt('SUBTRACT', 1., mt('DIVIDE', mt('ADD', mt('FLOOR', r), .5), float(hh)))
        tex = n.add('ShaderNodeTexImage', {0: n.add('ShaderNodeCombineXYZ', {0: cx, 1: cy}).outputs[0]}, interpolation='Closest', extension='EXTEND')
        tex.image = image
        col = tex.outputs[0]
    else:
        col = n.add('ShaderNodeRGB').outputs[0]
        col.default_value = (*color, 1)
    if lit is not None:
        share = n.add('ShaderNodeValue', name='Lit').outputs[0]
        share.default_value = 0.
        col = n.add('ShaderNodeVectorMath', {0: col, 1: n.add('ShaderNodeVectorMath', {0: tuple(lit - color), 'Scale': share}, operation='SCALE').outputs[0]}, operation='ADD').outputs[0]
    dark = mt('MULTIPLY_ADD', h, .34, .72)
    k = mt('MULTIPLY', dark, mt('MULTIPLY_ADD', noise, tone * 2, 1 - tone))
    mix = n.add('ShaderNodeVectorMath', {0: col, 'Scale': k}, operation='SCALE').outputs[0]
    t.links.new(mix, b.inputs['Base Color'])
    t.links.new(n.add('ShaderNodeBump', {'Height': h, 'Strength': .9, 'Distance': deep}).outputs[0], b.inputs['Normal'])
    b.inputs['Sheen Tint'].default_value = (1, .9, .85, 1)
    return m


# ---------- jeans ----------
def denim(name, color='#0b1b2f', worn='#33566f'):
    """Blue jeans: a fine slanted weave, worn light places from the attribute 'worn', dark in the folds."""
    m, n, b = L.material(name, hexa(color), .82, Specular_IOR_Level=.25, Sheen_Weight=.15)
    t = n.tree
    mt = lambda op, a, b_=0., c=0.: n.add('ShaderNodeMath', {0: a, 1: b_, 2: c}, operation=op).outputs[0]
    uv = n.add('ShaderNodeSeparateXYZ', {0: n.add('ShaderNodeUVMap', uv_map='UVMap').outputs[0]})
    u, v = uv.outputs[0], uv.outputs[1]
    streak = n.add('ShaderNodeTexNoise', {'Vector': n.add('ShaderNodeCombineXYZ', {0: mt('MULTIPLY', u, 420.), 1: mt('MULTIPLY', v, 110.)}).outputs[0], 'Scale': 1., 'Detail': 3.}).outputs[0]
    cloud = n.add('ShaderNodeTexNoise', {'Vector': n.add('ShaderNodeCombineXYZ', {0: u, 1: v}).outputs[0], 'Scale': 14., 'Detail': 4.}).outputs[0]
    w = n.add('ShaderNodeAttribute', attribute_name='worn').outputs['Fac']
    f = mt('ADD', mt('MULTIPLY', w, .62), mt('ADD', mt('MULTIPLY', mt('SUBTRACT', streak, .5), .30), mt('MULTIPLY', mt('SUBTRACT', cloud, .5), .35)))
    mix = n.add('ShaderNodeMix', {'Factor': f, 'A': (*hexa(color), 1), 'B': (*hexa(worn), 1)}, data_type='RGBA', clamp_factor=True)
    t.links.new(mix.outputs['Result'], b.inputs['Base Color'])
    # soft creases across the leg: they bend the light and wear off a little on top
    crease = n.add('ShaderNodeTexNoise', {'Vector': n.add('ShaderNodeAttribute', attribute_name='rest').outputs['Vector'], 'Scale': 7., 'Detail': 1.5, 'Distortion': .2}).outputs[0]
    t.links.new(mt('ADD', f, mt('MULTIPLY', mt('SUBTRACT', crease, .5), .55)), mix.inputs[0])
    big = n.add('ShaderNodeBump', {'Height': crease, 'Strength': .34, 'Distance': .020}).outputs[0]
    t.links.new(n.add('ShaderNodeBump', {'Height': streak, 'Strength': .35, 'Distance': .0006, 'Normal': big}).outputs[0], b.inputs['Normal'])
    return m


LEGS = dict(
    # hips, knees and ankles in person space. Dad sits on the floor, the knees apart and a little up, the heels toward the camera.
    dad_sit=dict(seat=(.038, .030, -.782), hip_L=(.122, -.010, -.788), hip_R=(-.046, -.010, -.788), knee_L=(.262, -.590, -.768), knee_R=(-.352, -.560, -.772), ankle_L=(.196, -1.229, -.821), ankle_R=(-.572, -1.157, -.808)),
    dad_walk=dict(seat=(0, .070, -.690), hip_L=(.088, .065, -.730), hip_R=(-.088, .070, -.730), knee_L=(.125, -.090, -1.120), knee_R=(-.105, .150, -1.120), ankle_L=(.135, -.150, -1.520), ankle_R=(-.130, .420, -1.500)),
)
LEG = dict(dad_sit=dict(seat=(.160, .125, .108), hip=.100, knee=.068, ankle=.054), dad_walk=dict(seat=(.158, .122, .108), hip=.104, knee=.080, ankle=.062))


def legs(p, key, more=0.):
    J = {n: A(v) for n, v in LEGS[key].items()}
    k = LEG[key]
    f = egg(p, J['seat'], tuple(A(k['seat']) + more))
    for t in 'LR':
        h, n, a = J['hip_' + t], J['knee_' + t], J['ankle_' + t]
        one = join(limb(p, h, n, k['hip'] + more, k['knee'] + more), limb(p, n, a, k['knee'] + more, k['ankle'] + more * 1.25), .03)
        f = join(f, one, .035) if t == 'L' else np.minimum(join(f, one, .035), one)
    return f


def jeans(key, *, step=.0095, loose=.016, more=.045, floor=None, top=-.665):
    J = {n: A(v) for n, v in LEGS[key].items()}

    def run():
        pts = A(list(J.values()))
        lo, hi = pts.min(0) - .19, pts.max(0) + A(.19, .19, .16)
        cloth = lambda p: legs(p, key, loose)
        if floor is not None:
            under = cloth
            cloth = lambda p: -join(-under(p), p[:, 2] - floor - .004, .02)  # lies flat on the floor
        p, q = surface(cloth, lo, hi, step)
        ok = p[:, 2] < top
        if floor is not None:  # sitting: only the round of the waist is open
            ok = ok | (np.hypot((p[:, 0] - J['seat'][0]) / .150, (p[:, 1] - J['seat'][1]) / .105) > 1)
        for t in 'LR':
            d = unit(J['ankle_' + t] - J['knee_' + t])
            ok &= ~((np.linalg.norm(p - J['ankle_' + t], axis=1) < .20) & ((p - J['ankle_' + t]) @ d > (-.012 if floor is None else -.160)))
        p, q = keep(p, q, ok)
        rest, b = p.copy(), border(len(p), q)
        pin = np.where(b, 1., 0.)
        base = lambda v: legs(v, key, -.004)
        solid_ = (lambda v: np.minimum(base(v), v[:, 2] - floor)) if floor is not None else base
        s = drape(p, q, solid_, lo - .03, hi + .03, pin=pin, more=more, frames=32, bend=1.2, stiff=22, weight=.45, body_step=.013, gap=.005)
        s = soften(s, q, 2, .45)
        if floor is not None:  # the open waist goes in a little, so it never shows in front of the sweater
            e = s[b & (np.linalg.norm(rest[:, :2] - J['seat'][:2], axis=1) < .24)]
            w = ease(.055, 0, np.min(np.linalg.norm(s[:, None] - e[None, ::3], axis=2), 1))[:, None]
            s = s + w * np.append((J['seat'] - s)[:, :2] * .25, np.full((len(s), 1), -.010), 1)
        return dict(p=s, q=q, rest=rest)
    d = kept(key + '_jeans', run)
    p, q, rest = d['p'], d['q'], d['rest']
    side = np.stack([np.minimum(limb(rest, J['hip_' + t], J['knee_' + t], .09, .07), limb(rest, J['knee_' + t], J['ankle_' + t], .07, .05)) for t in 'LR'], -1)
    leg = side[q].sum(1).argmin(1)
    uv = np.empty((len(q), 4, 2))
    for i, t in enumerate('LR'):
        on = leg == i
        r = rest[q[on]]
        h, n, a = J['hip_' + t], J['knee_' + t], J['ankle_' + t]
        l1 = np.linalg.norm(n - h)
        d1, d2 = unit(n - h), unit(a - n)
        low = ((r - n) @ d1) > 0
        axis = np.where(low[..., None], n + d2 * np.maximum((r - n) @ d2, 0)[..., None], h + d1 * ((r - h) @ d1)[..., None])
        u_, v_, _ = frame_of(a - h)
        o = r - axis
        th = np.arctan2((o * v_).sum(-1), (o * u_).sum(-1))
        m = np.arctan2(np.sin(th).mean(1), np.cos(th).mean(1))[:, None]
        uv[on, :, 0] = (m + (th - m + math.pi) % (2 * math.pi) - math.pi) * .085
        uv[on, :, 1] = np.where(low, l1 + (r - n) @ d2, (r - h) @ d1)
    # worn: front of the thighs and knees, folds near hips and hems
    worn = np.zeros(len(p))
    for t in 'LR':
        h, n, a = J['hip_' + t], J['knee_' + t], J['ankle_' + t]
        face = A(0, -.35, 1.) if floor is not None else A(0, -1., 0)
        for c, r, w in ((n, .13, 1.), (h + (n - h) * .55, .16, .75), (n + (a - n) * .5, .13, .35)):
            c = c + unit(face) * .07
            worn = np.maximum(worn, w * np.exp(-(((rest - c) ** 2).sum(1)) / r ** 2))
    return p, q, uv, worn, rest
