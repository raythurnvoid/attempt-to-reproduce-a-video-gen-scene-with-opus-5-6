"""Hands: palm and finger masses joined softly, one form per grip. Hand space of the left hand: wrist at 0, fingers along +Y, back of the hand up (+Z), thumb to +X."""
import math
import bpy
import numpy as np
import look as L
from head import A, bump, ease, egg, join, limb, unit, rad
from solid import joins, mesh, surface

hexa = lambda c: A(L.linear(c))
# Finger roots and bone lengths of a grown hand, metres: index, middle, ring, little
ROOT = [(.0255, .080, .000), (.0050, .085, .002), (-.0155, .081, .000), (-.0345, .071, -.003)]
BONES = [(.038, .023, .019), (.042, .026, .020), (.039, .024, .019), (.030, .019, .017)]
FAT = [(.0098, .0090, .0080), (.0100, .0092, .0082), (.0096, .0088, .0078), (.0086, .0078, .0070)]
# curl per finger in degrees for the three joints, spread sideways, thumb: turn out, down, bend
GRIP = dict(
    rest=dict(curl=[(22, 26, 14), (26, 30, 16), (30, 34, 18), (34, 36, 18)], spread=(5, 1, -4, -10), thumb=(38, 22, 14, 12)),
    flat=dict(curl=[(8, 10, 6), (9, 11, 6), (10, 12, 7), (12, 13, 8)], spread=(7, 2, -4, -12), thumb=(44, 12, 8, 6)),
    pencil=dict(curl=[(48, 52, 18), (56, 62, 28), (64, 72, 34), (70, 74, 36)], spread=(2, 0, -2, -5), thumb=(20, 50, 24, 30)),
    write=dict(curl=[(50, 58, 22), (62, 70, 30), (70, 76, 34), (74, 76, 36)], spread=(2, 0, -2, -5), thumb=(22, 48, 24, 28)),
    paper=dict(curl=[(14, 22, 12), (18, 26, 14), (24, 30, 16), (30, 34, 18)], spread=(1, 0, -2, -5), thumb=(38, 6, 26, 14)),
    scissors=dict(curl=[(36, 54, 30), (42, 60, 32), (50, 64, 34), (56, 66, 34)], spread=(3, 0, -2, -5), thumb=(40, 22, 20, 14)),
    fist=dict(curl=[(50, 66, 34), (54, 70, 36), (58, 72, 36), (62, 72, 36)], spread=(3, 0, -3, -7), thumb=(22, 40, 26, 22)),
    box=dict(curl=[(26, 44, 26), (28, 46, 28), (30, 47, 28), (33, 48, 28)], spread=(4, 1, -3, -8), thumb=(46, -12, 16, 14)),  # the fingers close round the lower edge of the box, the thumb lies along its side
    floor=dict(curl=[(4, 8, 6), (4, 8, 6), (5, 9, 6), (6, 10, 7)], spread=(10, 3, -5, -15), thumb=(56, 8, 6, 6)),
)


def turn(axis, deg):
    a, c, s = unit(A(axis)), math.cos(rad(deg)), math.sin(rad(deg))
    x, y, z = a
    return A([[c + x * x * (1 - c), x * y * (1 - c) - z * s, x * z * (1 - c) + y * s], [y * x * (1 - c) + z * s, c + y * y * (1 - c), y * z * (1 - c) - x * s], [z * x * (1 - c) - y * s, z * y * (1 - c) + x * s, c + z * z * (1 - c)]])


def bones(grip):
    """Joint places of all fingers: a list of (points (4, 3), radii, back direction at the tip)."""
    g = GRIP[grip]
    out = []
    for root, long, fat, curl, sp in zip(ROOT, BONES, FAT, g['curl'], g['spread']):
        M = turn((0, 0, 1), -sp)
        p = [A(root)]
        for l, c in zip(long, curl):
            M = M @ turn((1, 0, 0), -c)
            p.append(p[-1] + M @ A(0, l, 0))
        out.append((A(p), fat, M @ A(0, 0, 1.), M @ A(0, 1., 0)))
    side, down, b1, b2 = g['thumb']
    M = turn((0, 0, 1), -side) @ turn((1, 0, 0), -down)
    p = [A(.020, .020, -.006)]
    M0 = M
    for i, l in enumerate((.040, .032, .025)):
        M = M if i == 0 else M @ turn((0, 0, 1), (b1, b2)[i - 1])
        p.append(p[-1] + M @ A(0, l, 0))
    back = M @ unit(A(.55, 0, .83))
    out.append((A(p), (.0140, .0116, .0102), back, M @ A(0, 1., 0)))
    return out


def form(fingers, arm=A(0, -1., 0)):
    def f(p):
        palm = joins(.016, egg(p, (-.004, .050, -.002), (.041, .044, .0150)), limb(p, (.006, .004, -.001), (.012, .040, -.007), .0175, .0190),
                     limb(p, (-.012, .006, -.001), (-.026, .046, -.005), .0165, .0150), limb(p, arm * .075, (0, .006, 0), .0215, .0200))
        out = palm
        for i, (j, fat, back, tip) in enumerate(fingers):
            r0 = fat[0] * (1.04 if i < 4 else 1.10)
            q = joins(.004, limb(p, j[0], j[1], r0, fat[1] * 1.02), limb(p, j[1], j[2], fat[1] * 1.02, fat[2] * 1.03), limb(p, j[2], j[3] - tip * .002, fat[2] * 1.03, fat[2] * .92))
            out = join(out, q, .010 if i < 4 else .015)
        return out
    return f


def hand(name, grip, side, scale, mat, skin='#e2a48c', step=.0021, ring=False, nail='#e9b3a2', arm=A(0, -1., 0)):
    """One hand in hand space, scaled. side R is the mirrored form."""
    fingers = bones(grip)
    f = form(fingers, arm)
    allp = np.concatenate([q[0] for q in fingers] + [arm[None] * .085])
    lo, hi = np.minimum(allp.min(0) - .02, (-.055, -.058, -.03)), np.maximum(allp.max(0) + .02, (.055, .1, .03))
    p, q = surface(f, lo, hi, step)
    base = hexa(skin)
    c = np.repeat(base[None], len(p), 0)
    red = np.zeros(len(p))
    for j, fat, back, tip in fingers:
        red = np.maximum(red, .75 * np.exp(-((np.linalg.norm(p - j[3], axis=1)) / .012) ** 2))
        for k in (1, 2):
            red = np.maximum(red, .45 * np.exp(-((np.linalg.norm(p - j[k] - back * .006, axis=1)) / .008) ** 2))
        red = np.maximum(red, .35 * np.exp(-((np.linalg.norm(p - j[0] - A(0, 0, .008), axis=1)) / .010) ** 2))
    c = c * (1 - (1 - A(1., .66, .60)) * red[:, None])
    parts = [(p, q, c)]
    # nails: small bent plates on the back of each tip
    for i, (j, fat, back, tip) in enumerate(fingers):
        r = fat[2] * (1.02 if i < 4 else 1.08)
        s = np.cross(tip, back)
        a, t = np.meshgrid(np.linspace(-1, 1, 9), np.linspace(-1, 1, 11))
        w = np.sqrt(np.clip(1 - np.abs(t) ** 3.2, 0, 1)) * .98 + .02
        ang = a * w * .86
        center = j[3] - tip * (.0045 if i < 4 else .006)
        lift = 1.055 - .05 * np.abs(t) ** 4 - .03 * a ** 4
        n = center + tip * (t * r * .92)[..., None] + (s * np.sin(ang)[..., None] + back * np.cos(ang)[..., None]) * (r * lift)[..., None]
        k = np.arange(99).reshape(11, 9)
        fq = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4)
        parts.append((n.reshape(-1, 3), fq, np.repeat(hexa(nail)[None], 99, 0)))
    n, P, Q, C = 0, [], [], []
    for p, q, c in parts:
        P.append(p); Q.append(q + n); C.append(c); n += len(p)
    P, Q, C = np.concatenate(P), np.concatenate(Q), np.concatenate(C)
    if side == 'R':
        P, Q = P * A(-1, 1, 1), Q[:, ::-1]
    ob = mesh(name, P * scale, Q, mat)
    a = ob.data.attributes.new('col', 'FLOAT_COLOR', 'POINT')
    a.data.foreach_set('color', np.concatenate([C, np.ones((len(C), 1))], 1).astype(np.float32).ravel())
    ob.data.attributes.new('rough', 'FLOAT', 'POINT').data.foreach_set('value', np.full(len(P), .48, np.float32))
    ob.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', P.astype(np.float32).ravel())
    if ring:
        j = fingers[2][0]
        d, u = unit(j[1] - j[0]), fingers[2][2]
        v = np.cross(d, u)
        c = j[0] + (j[1] - j[0]) * .55
        a, b = np.meshgrid(np.linspace(0, 2 * math.pi, 40, endpoint=False), np.linspace(0, 2 * math.pi, 10, endpoint=False), indexing='ij')
        rr = .0096 + .0007 * np.cos(b)
        P = c + (u * np.cos(a)[..., None] + v * np.sin(a)[..., None]) * rr[..., None] + d * (.0016 * np.sin(b))[..., None]
        i = np.arange(400).reshape(40, 10)
        F = np.stack([i, np.roll(i, -1, 0), np.roll(np.roll(i, -1, 0), -1, 1), np.roll(i, -1, 1)], -1).reshape(-1, 4)
        P = P.reshape(-1, 3) * (A(-1, 1, 1) if side == 'R' else 1)
        r = mesh(name + '_ring', P * scale, F, L.material('Gold ring', hexa('#d9a441'), .2, Metallic=1.)[0])
        r.parent = ob
    return ob
