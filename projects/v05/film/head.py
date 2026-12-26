"""One human head: a skin mesh with real loops around eyes, mouth and ears, and all face controls as shape keys.

The form is a soft sum of named anatomical masses (skull, face, cheek, jaw, chin, muzzle, brow, nose). A design is a small table of those
masses in metres. Head space: origin between the eyes at eye height, the face looks to -Y, +X is the left side of the person, +Z is up.
Every number of a design is chosen by hand for the character. Nothing here reads a picture.
"""
import math
import bpy
import numpy as np
from mathutils import Vector
from mathutils.geometry import delaunay_2d_cdt

A = lambda *v: np.array(v if len(v) > 1 else v[0], float)
rad = math.radians


def ease(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bump(x, at, wide):
    return np.exp(-((np.asarray(x, float) - at) / wide) ** 2)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


# ---------- distance functions ----------
def egg(p, c, r):
    r = A(r) if np.ndim(r) else np.full(3, float(r))
    q = p - A(c)
    k0, k1 = np.linalg.norm(q / r, axis=-1), np.linalg.norm(q / r ** 2, axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def limb(p, a, b, ra, rb):
    a, b = A(a), A(b)
    d = b - a
    t = np.clip((p - a) @ d / (d @ d), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * d, axis=-1) - (ra + (rb - ra) * t)


def join(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def carve(a, b, k):
    return -join(-a, b, k)


def both(p):
    """Mirror to the left side of the person: a mass is given once and used on both sides."""
    q = p.copy()
    q[..., 0] = np.abs(q[..., 0])
    return q


class Head:
    PITCH = 64.  # the lowest direction of view from the middle of the head, below it the start point slides down the neck

    def __init__(self, name, design):
        self.name, self.d = name, design
        d = design
        self.mid = A(d.get('middle', (0, .03, -.045)))
        e = d['eye']
        self._front()
        x, sit, z = e['at']  # sit: how far the front of the eyeball lies behind the plain face
        self.E = A(x, float(self.front(A([x]), A([z]))[0]) + e['ball'] + sit, z)
        out = rad(e.get('turn', 6))
        self.ef = A(math.sin(out), -math.cos(out), 0.)
        self.er = A(math.cos(out), math.sin(out), 0.)  # away from the nose
        self.eu = A(0, 0, 1.)
        self.ball, self.skin_r = e['ball'], e['ball'] + e.get('thick', .0021)

    # ---------- the form ----------
    def mass(self, p, nose=True, socket=True):
        d, q = self.d, both(p)
        k = d.get('soft', .035)
        f = join(egg(q, *d['skull']), egg(q, *d['face']), k)
        f = join(f, limb(q, *d['jaw']), d.get('jaw_soft', .055))
        f = join(f, egg(q, *d['chin']), d.get('chin_soft', .022))
        f = join(f, egg(q, *d['cheek']), d.get('cheek_soft', .026))
        f = join(f, egg(q, *d['muzzle']), d.get('muzzle_soft', .022))
        f = join(f, limb(q, *d['neck']), d.get('neck_soft', .022))
        f = join(f, egg(q, *d['brow']), d.get('brow_soft', .036))  # wide and soft: a forehead, no ridge over the eyes
        for c, r, soft in d.get('more', ()):
            f = join(f, egg(q, c, r), soft)
        for c, r, soft in d.get('dents', ()):
            f = carve(f, egg(q, c, r), soft)
        if nose:
            n = limb(q, *d['nose_bridge'])
            n = join(n, egg(q, *d['nose_tip']), d.get('tip_soft', .010))
            n = join(n, egg(q, *d['nose_wing']), .006)
            (_, ty, tz), tr = d['nose_tip'][0], min(d['nose_tip'][1])
            n = join(n, limb(q, (0, -.070, tz + .1 * tr), (0, ty + .2 * tr, tz), .80 * tr, d.get('wall', .86) * tr), .006)  # the wall between the nostrils carries the tip
            if 'wing_soft' in d:  # the bridge goes softly into the brow and the cheeks, the wings have a clear groove beside them
                f = join(f, limb(q, *d['nose_bridge']), d.get('nose_soft', .012))
                f = join(f, n, d['wing_soft'])
            else:
                f = join(f, n, d.get('nose_soft', .012))
            f = carve(f, egg(q, *d['nostril']), .0025)
        if socket:
            f = join(f, np.linalg.norm(q - self.E, axis=-1) - self.skin_r, d['eye'].get('lid_soft', .007))
        return f

    def cast(self, o, v, far=.30, **kw):
        """From points o inside the head along v to the skin: walks out to the first place outside, then halves the step."""
        t, inside = np.zeros(len(v)), np.ones(len(v), bool)
        lo, hi = np.zeros(len(v)), np.full(len(v), far)
        for _ in range(90):
            if not inside.any():
                break
            i = np.flatnonzero(inside)
            f = self.mass(o[i] + v[i] * t[i, None], **kw)
            gone = f > 0
            hi[i[gone]] = t[i[gone]]
            inside[i[gone]] = False
            stay = i[~gone]
            lo[stay] = t[stay]
            t[stay] = np.minimum(t[stay] + np.maximum(-f[~gone] * .7, .0007), far)
        for _ in range(22):
            m = (lo + hi) / 2
            f = self.mass(o + v * m[:, None], **kw)
            lo, hi = np.where(f < 0, m, lo), np.where(f < 0, hi, m)
        return o + v * ((lo + hi) / 2)[:, None]

    def rays(self, s, turn):
        """s: 0 at the crown, 1 at the lowest direction, more than 1 down the neck. turn: angle round the head, 0 = front."""
        pitch = rad(90) - np.minimum(s, 1) * rad(90 + self.PITCH)
        v = np.stack([np.cos(pitch) * np.sin(turn), -np.cos(pitch) * np.cos(turn), np.sin(pitch)], -1)
        a, b = A(self.d['neck'][0]), A(self.d['neck'][1])
        o = self.mid + np.maximum(s - 1, 0)[:, None] * (b - a) / np.linalg.norm(b - a) * .30
        return o, v

    def chart(self, p):
        """The place of a skin point on the flat chart (round disc, crown in the middle)."""
        v = unit(p - self.mid)
        s = (rad(90) - np.arcsin(np.clip(v[:, 2], -1, 1))) / rad(90 + self.PITCH)
        turn = np.arctan2(v[:, 0], -v[:, 1])
        return np.stack([s * np.sin(turn), -s * np.cos(turn)], -1)

    def skin(self, xy):
        s, turn = np.hypot(*xy.T), np.arctan2(xy[:, 0], -xy[:, 1])
        return self.cast(*self.rays(s, turn))

    def _front(self):
        """Depth of the face without nose and eyes, seen from the front, for things that slide on it."""
        self.gx, self.gz = np.linspace(-.12, .12, 121), np.linspace(-.24, .08, 161)
        X, Z = np.meshgrid(self.gx, self.gz)
        o = np.stack([X.ravel(), np.full(X.size, .0), Z.ravel()], -1)
        inside = self.mass(o, nose=False, socket=False) < 0
        y = np.full(X.size, .02)
        hit = self.cast(o[inside], np.tile(A(0, -1., 0), (inside.sum(), 1)), nose=False, socket=False)
        y[inside] = hit[:, 1]
        self.gy = y.reshape(X.shape)
        a, b = np.gradient(self.gy, .002)
        g = ease(2.2, 1.1, np.hypot(a, b))  # 1 where the face looks forward, 0 at its edges
        for _ in range(6):  # softly, or neighbours would move apart when a face control slides them
            g = np.pad(g, 1, 'edge')
            g = (g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:] + 4 * g[1:-1, 1:-1]) / 8
        self.gflat = ease(.55, .99, g)

    def faces_front(self, x, z):
        return self.front(x, z, self.gflat)

    def front(self, x, z, grid=None):
        i, j = np.clip((x + .12) / .002, 0, 119.99), np.clip((z + .24) / .002, 0, 159.99)
        a, b = i.astype(int), j.astype(int)
        u, v, g = i - a, j - b, self.gy if grid is None else grid
        return (g[b, a] * (1 - u) + g[b, a + 1] * u) * (1 - v) + (g[b + 1, a] * (1 - u) + g[b + 1, a + 1] * u) * v

    # ---------- eyes ----------
    U, K = 72, 22

    def lid_line(self, up=0., low=0., happy=0.):
        """The edge of both lids on the flat map of eye directions (radians). u runs from the inner corner over the upper lid to the outer corner and back under it.
        up: 0 open as designed, 1 closed, negative wide open. low: 0 as designed, 1 raised to the closing line. happy: the closing line bends up."""
        e, half = self.d['eye'], self.U // 2
        w = np.linspace(0, 1, half + 1)
        inner, outer = np.radians(e['inner']), np.radians(e['outer'])
        a = inner[0] + (outer[0] - inner[0]) * (w - .035 * np.sin(2 * math.pi * w))
        base = inner[1] + (outer[1] - inner[1]) * w
        shape = lambda peak, power: np.sin(math.pi * w ** (math.log(.5) / math.log(peak))) ** power
        su, sl = shape(*e['up_shape']), shape(*e['low_shape'])
        close = base + rad(e.get('close', -9)) * np.sin(math.pi * w) ** .9 * (1 - happy) + rad(e.get('happy', 13)) * np.sin(math.pi * w) ** .8 * happy
        top, bot = base + rad(e['up']) * su, base - rad(e['low']) * sl
        top = np.where(up >= 0, top + (close - top) * up, top - up * rad(e.get('wide', 9)) * su)
        bot = np.where(low >= 0, bot + (close - bot) * low, bot + low * rad(6) * sl)
        line_up, line_low = np.stack([a, top], -1), np.stack([a, bot], -1)
        return np.concatenate([line_up[:-1], line_low[:0:-1]])

    def eye_rings(self, up=0., low=0., happy=0., crease=1.):
        """All skin points of the left eye, ring by ring from the lid edge out. Returns points (K, U, 3)."""
        e = self.d['eye']
        line, home = self.lid_line(up, low, happy), self.lid_line()
        turn = np.linspace(math.pi, -math.pi, self.U, endpoint=False)
        # The outermost ring is an oval on the face, given in metres: towards the nose, towards the temple, up, down.
        r = np.array(e.get('field', (.033, .038, .035, .031)))
        c, s = np.cos(turn), np.sin(turn)
        x, z = self.E[0] + np.where(c < 0, r[0], r[1]) * c, np.where(s > 0, r[2], r[3]) * s
        nose = c < 0  # beside the nose the ring ends on the side of the nose, just where it was asked for
        def face_at(x, z):
            y = self.front(x, z)
            y[nose] = self.cast(np.stack([x[nose], 0 * x[nose] - .03, z[nose]], -1), np.tile(A(0, -1., 0), (nose.sum(), 1)), socket=False)[:, 1]
            return np.stack([x, np.minimum(y, self.E[1] - .004), z], -1)
        v = unit(face_at(x, z) - self.E)
        rho = np.arccos(np.clip(v @ self.ef, -1, 1))
        flat = np.stack([v @ self.er, v @ self.eu], -1)
        outer = unit(flat) * rho[:, None]
        g = np.linspace(0, 1, self.K - 2) ** 1.35
        flat = line[None] + (outer - line)[None] * g[:, None, None]
        way = unit(outer - line)
        flat[1:] += (way * rad(2.2))[None] * (1 - g[1:, None, None]) ** 3
        rho = np.linalg.norm(flat, axis=-1, keepdims=True)
        side = flat / np.maximum(rho, 1e-9)
        v = np.cos(rho) * self.ef + np.sin(rho) * (side[..., :1] * self.er + side[..., 1:] * self.eu)
        o = np.repeat(self.E[None], v[..., 0].size, 0)
        p = self.cast(o, v.reshape(-1, 3), far=.16).reshape(v.shape)
        # At the lid edge the skin lies on the eyeball. From there it rises evenly to the face, or a wall shows round the eye.
        gap, near = np.linalg.norm(flat - line, axis=-1) * self.ball, self.skin_r + .0004
        dist = near + (np.linalg.norm(p - self.E, axis=-1) - near) * (ease(e.get('flat', -.10), 1, g) * (1 - e.get('lid_full', 0.)) + (1 - (1 - g) ** 1.7) * e.get('lid_full', 0.))[:, None]  # lid_full: the lid rises at once and meets the cheek without a ring
        dist[0] = near
        p = self.E + v * dist[..., None]
        # Towards the nose the view from the eye only grazes the skin. There one smooth curve leads from the lid edge up the side of the nose.
        d = p[-1] - p[0]
        l = np.linalg.norm(d, axis=-1, keepdims=True)
        t0 = unit(d - v[0] * (d * v[0]).sum(-1, keepdims=True)) * l * e.get('hollow', .35)
        t1 = unit(face_at(x + .003 * c, z + .003 * s) - face_at(x, z)) * l * .8
        k = g[:, None, None]
        smooth = (2 * k ** 3 - 3 * k ** 2 + 1) * p[0] + (k ** 3 - 2 * k ** 2 + k) * t0 + (3 * k ** 2 - 2 * k ** 3) * p[-1] + (k ** 3 - k ** 2) * t1
        p = p + (smooth - p) * ease(.15, .75, -c)[None, :, None]
        # The fold over the upper lid and the soft bag under the lower lid stay at their place on the map.
        a, b = flat[..., 0], flat[..., 1]
        half = self.U // 2
        top = np.interp(a, home[:half + 1, 0], home[:half + 1, 1])
        bot = np.interp(a, home[:half - 1:-1, 0], home[:half - 1:-1, 1]) if half else 0
        span = ease(rad(-62), rad(-34), a) * ease(rad(68), rad(38), a)
        fold = rad(e.get('fold', 10))
        open_ = np.clip(1 - max(up, 0) * .75, 0, 1) * crease
        d = -e.get('fold_deep', .0019) * bump(b, top + fold, rad(2.6)) * span * open_
        d += e.get('fold_full', .0014) * bump(b, top + fold + rad(6.5), rad(5.5)) * span * open_
        d += e.get('bag', .0010) * bump(b, bot - rad(8), rad(5)) * span
        d -= e.get('bag_deep', .0008) * bump(b, bot - rad(17), rad(4.5)) * span
        if happy:  # squeezed shut: the lid is round over the ball, a crease runs over it and a small one under the line
            now = np.interp(a, line[:half + 1, 0], line[:half + 1, 1])
            d += happy * max(up, low) ** 2 * span * (.0019 * bump(b, now + rad(7.5), rad(6)) - .0021 * bump(b, now + rad(17), rad(3.6)) + .0010 * bump(b, now + rad(23), rad(4)) - .0013 * bump(b, now - rad(8.5), rad(2.8)) + .0011 * bump(b, now - rad(15), rad(5)))
        p = p + v * (d * ease(0, .12, g)[:, None])[..., None]
        # Two rings for the thickness of the lid edge.
        r0 = self.E + v[0] * (self.ball + .0002)
        r1 = self.E + v[0] * (self.ball + .0013)
        self.lid_gap = np.concatenate([np.zeros((2, self.U)), gap])  # metres from the lid edge
        return np.concatenate([r0[None], r1[None], p])

    # ---------- mouth ----------
    MU, MJ, MIN = 96, 20, 7

    def mouth_rings(self):
        """Rings from the bag inside the mouth over the lips to the face, at rest with closed lips."""
        m, n = self.d['mouth'], self.MU
        half, z0 = m['half'], m['z']
        w = np.concatenate([np.linspace(-1, 1, n // 2 + 1)[:-1], np.linspace(1, -1, n // 2 + 1)[:-1]])  # right corner, over the top to the left corner, back below
        w = np.sign(w) * (1 - (1 - np.abs(w)) ** 1.25)
        upper = np.arange(n) < n // 2
        x = w * half
        line = z0 + m.get('corner', 0.) * np.abs(w) ** 2 - m.get('dip', .0010) * bump(w, 0, .22) + m.get('dip', .0010) * .5 * bump(np.abs(w), .45, .25)
        hu = m['upper'] * (1 - np.abs(w) ** 2.2) ** .75 * (1 + m.get('bow', 1.) * (.16 * bump(np.abs(w), .30, .16) - .14 * bump(w, 0, .13)))
        hl = m['lower'] * (1 - np.abs(w) ** 2.6) ** .75
        h = np.where(upper, hu, hl)
        sgn = np.where(upper, 1., -1.)
        turn = np.linspace(math.pi, -math.pi, n, endpoint=False)
        ox, ou, ol = m.get('field', (half + .017, .021, .025))
        ex, ez = ox * np.cos(turn), z0 + np.where(np.sin(turn) >= 0, ou, ol) * np.sin(turn)
        full = m.get('full', .0042) * (1 - np.abs(w) ** 2.4) ** .8
        rows, self.lip_t = [], []
        lipsteps = [0, .10, .25, .45, .65, .85, 1.0, 1.14]
        out = np.linspace(0, 1, self.MJ - len(lipsteps) + 1)[1:] ** 1.1
        prof = lambda t: np.interp(t, [0, .10, .25, .45, .65, .85, 1.0, 1.14], [-.85, -.10, .60, 1.0, .92, .58, .20, .04])
        for t in lipsteps:
            X, Z = x * (1 + .012 * t), line + sgn * h * t
            y = self.front(X, Z) - full * prof(t) * np.where(upper, m.get('upper_out', 1.), m.get('lower_out', 1.05))
            rows.append(np.stack([X, y, Z], -1))
            self.lip_t.append(t)
        X1, Z1 = rows[-1][:, 0], rows[-1][:, 2]
        for t in out:
            X, Z = X1 + (ex - X1) * t, Z1 + (ez - Z1) * t
            y = self.front(X, Z)
            y = y + .0006 * bump(X, 0, .0055) * (Z > line) * ease(1, .5, t) - .0003 * bump(np.abs(X), .0085, .0050) * (Z > line) * ease(1, .4, t)  # the groove under the nose
            y = y + m.get('chin_dip', .0022) * bump(Z, z0 - m['lower'] - .0075, .0055) * bump(X, 0, half * .62)  # the hollow under the lower lip
            rows.append(np.stack([X, y, Z], -1))
            self.lip_t.append(1.14 + t)
        inner = []
        for i in range(1, self.MIN + 1):
            t = i / self.MIN
            X = x * (1 - .06 * t) if t < .8 else x * .94 * (1 - (t - .8) * 4.6)
            Z = line + sgn * (.0012 + .012 * ease(.1, .6, t)) * (1 - np.abs(w) ** 4) * (1 if t < .8 else (1 - (t - .8) * 4.6))
            y = self.front(x, line) + full * .85 + .008 * float(ease(0, .30, t)) + .050 * t ** 1.3
            inner.append(np.stack([X, y, Z], -1))
        self.mouth_upper, self.mouth_w = upper, w
        self.lip_t = np.array([-i for i in range(self.MIN, 0, -1)] + self.lip_t, float)
        return np.concatenate([np.array(inner)[::-1], np.array(rows)])

    # ---------- ears ----------
    EU = 56

    def ear_rings(self):
        """The left ear as one skin with the head: a loop on the head, the back of the ear, the rolled rim, the bowl."""
        e, n = self.d['ear'], self.EU
        at, size, stand = A(e['at']), e['size'], rad(e.get('stand', 38))
        o = self.cast(self.mid[None] * A(0, 0, 0) + A(0, at[0], at[1]), A(1., 0, 0)[None])[0]
        tilt = rad(e.get('tilt', 10))
        back = A(0, math.cos(tilt), -math.sin(tilt))
        up = A(0, math.sin(tilt), math.cos(tilt))
        nrm = A(1., 0, 0)
        turn = np.linspace(0, 2 * math.pi, n, endpoint=False)  # 0 = back, quarter = up
        c, s = np.cos(turn), np.sin(turn)
        rim = size * (.385 + .045 * s - .050 * bump(s, -1, .55) * ease(-1, .3, c) + .030 * bump(turn, .9, .55))  # wide above, a small lobe below
        rb, rz = rim * c * e.get('wide', .88), rim * s * 1.30
        lift = size * (.03 + .52 * math.sin(stand) * ease(-.85, .70, c)) * (1 - .30 * np.maximum(s, 0) ** 3 - .55 * np.maximum(-s, 0) ** 2.2)  # cupped: top and lobe come back to the head
        roll = size * .050 * (1 - .5 * ease(-.4, -1, s)) * (.12 + .88 * ease(-.8, .1, c))
        def ring(k, h, shift=0.):
            return o + back * (rb * k + shift)[:, None] + up * (rz * k)[:, None] + nrm * h[:, None]
        rows = []
        front = ease(.2, -.75, c)
        for k, t in ((.62, 0.), (.70, .28), (.82, .60), (.94, .88)):  # up the back side
            rows.append(ring(k + (1 - k) * front, lift * t))
        for a in np.linspace(-.35, 1.0, 6) * math.pi:  # over the rim
            rows.append(ring(1 - (roll / rim) * (1 - np.cos(a - math.pi * .0)) * .5 * (a > 0) + (roll / rim) * .25 * math.sin(max(a, 0)), lift + roll * (math.sin(a) * .9)))
        # inside the rim: a groove along the back and the top, the inner fold, the hollow before the ear canal and the small flap in front of it
        far, rimmed = size * .52 * math.sin(stand), ease(-.80, -.25, s) * ease(-.80, -.05, c + .6 * s)
        for k in (.82, .75, .68, .61, .54, .47, .40, .32, .22, .11):
            u, v = c * k, s * k
            plane = size * .03 + far * (.5 + .5 * u)
            h = plane + (lift - size * .03 - far * (.5 + .5 * c)) * ease(.35, 1., k)
            h = h + size * e.get('deep', 1.) * (-.060 * bump(k, .77, .09) * rimmed + .030 * bump(k, .58, .09) * rimmed - .150 * ease(1., .40, np.hypot((u + .14) / .58, (v + .10) / .54)) + .050 * np.exp(-((u + .66) / .15) ** 2 - ((v + .10) / .20) ** 2))
            rows.append(ring(np.full(n, k), np.maximum(h, -.002 + .004 * k)))
        p = np.array(rows)
        # The first ring lies on the head.
        flat = p[0]
        p[0] = self.cast(np.repeat(self.mid[None], n, 0), unit(flat - self.mid))
        k = e.get('blend', .5)
        p[1] = p[1] * (1 - k * .5) + (p[0] + p[2]) / 2 * k * .5
        self.ear_at, self.ear_axes = o, (back, up, nrm)
        return p

    # ---------- the mesh ----------
    def build(self, fine=.0023, coarse=.0050):
        eye = self.eye_rings()
        mouth = self.mouth_rings()
        ear = self.ear_rings()
        flip = A(-1, 1, 1)
        blocks, faces, tags = [], [], {}
        n = 0

        def grid(p, name, mirror=False, close=False):
            nonlocal n
            k, u = p.shape[:2]
            q = (p * flip if mirror else p).reshape(-1, 3)
            i = np.arange(k * u).reshape(k, u) + n
            a, b, c, d = i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]
            f = np.stack([a, b, c, d], -1).reshape(-1, 4)
            faces.extend((f[:, ::-1] if mirror else f).tolist())
            if close:
                faces.append((i[0] if mirror else i[0][::-1]).tolist())  # it looks the same way as its neighbours, or it renders black
            blocks.append(q)
            tags[name] = i
            n += len(q)
            return i
        L, R = grid(eye, 'eye_L'), grid(eye, 'eye_R', True)
        M = grid(mouth, 'mouth', close='first')
        EL, ER = grid(ear[::-1], 'ear_L', close='first'), grid(ear[::-1], 'ear_R', True, True)
        loops = [L[-1], R[-1], M[-1], EL[-1], ER[-1]]
        have = np.concatenate(blocks)
        flat_loops = [self.chart(have[i]) for i in loops]
        # Free points: a disc of rings, then edges that are too long get a point in the middle.
        pts, end = [np.zeros((1, 2))], self.d.get('end', 1.62)
        for s in np.arange(.035, end + .001, .035):
            c = max(8, int(2 * math.pi * min(s, 1.0) * 26))
            t = np.linspace(-math.pi, math.pi, c, endpoint=False) + s * 7
            pts.append(np.stack([s * np.sin(t), -s * np.cos(t)], -1))
        rim = np.linspace(-math.pi, math.pi, 150, endpoint=False)
        edge = np.stack([(end + .03) * np.sin(rim), -(end + .03) * np.cos(rim)], -1)
        free = np.concatenate(pts)
        fixed = np.concatenate(flat_loops + [edge])
        con, k = [], 0
        for l in flat_loops + [edge]:
            i = np.arange(len(l)) + k
            con += np.stack([i, np.roll(i, -1)], -1).tolist()
            k += len(l)

        def outside(q, room=0.):
            ok = np.ones(len(q), bool)
            for l in flat_loops:
                c = l.mean(0)
                near = np.linalg.norm(q - c, axis=1) < np.linalg.norm(l - c, axis=1).max() + room
                if near.any():
                    a, b = l, np.roll(l, -1, 0)
                    v = q[near][:, None]
                    cross = ((a[:, 1] > v[..., 1]) != (b[:, 1] > v[..., 1])) & (v[..., 0] < (b[:, 0] - a[:, 0]) * (v[..., 1] - a[:, 1]) / np.where(b[:, 1] == a[:, 1], 1e-12, b[:, 1] - a[:, 1]) + a[:, 0])
                    inn = cross.sum(1) % 2 == 1
                    if room:
                        inn |= np.linalg.norm(v - l[None], axis=2).min(1) < room
                    ok[np.flatnonzero(near)[inn]] = False
            return ok
        free = free[outside(free, .006)]
        place = np.concatenate([have[np.concatenate(loops)], self.skin(edge)])
        fp = self.skin(free)
        for turn in range(6):
            xy = np.concatenate([fixed, free])
            v, e, f, *_ = delaunay_2d_cdt([Vector(q) for q in xy.tolist()], con, [], 0, 1e-7)
            if len(v) != len(xy):
                print('CHART', self.name, 'points changed', len(xy), len(v))
            tri = np.array([t for t in f if len(t) == 3])
            tri = tri[outside(np.array([list(q) for q in v])[tri].mean(1))]
            P3 = np.concatenate([place, fp])
            ed = np.unique(np.sort(np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), 1), axis=0)
            long = np.linalg.norm(P3[ed[:, 0]] - P3[ed[:, 1]], axis=1)
            m3 = (P3[ed[:, 0]] + P3[ed[:, 1]]) / 2
            face = ease(.03, -.03, m3[:, 1]) * ease(.10, .07, m3[:, 2]) * ease(-.24, -.19, m3[:, 2])
            want = coarse + (fine - coarse) * face
            split = ed[(long > 1.55 * want) & ~((ed[:, 0] < len(fixed)) & (ed[:, 1] < len(fixed)))]
            if turn == 5 or not len(split):
                break
            new = (xy[split[:, 0]] + xy[split[:, 1]]) / 2
            new = new[outside(new, .003)]
            key = np.unique(np.round(new / .0035).astype(int), axis=0, return_index=True)[1]
            new = new[key]
            free, fp = np.concatenate([free, new]), np.concatenate([fp, self.skin(new)])
        # Even out the free points along the skin.
        nf = len(fixed)
        xy = np.concatenate([fixed, free])
        for _ in range(3):
            total, cnt = np.zeros_like(xy), np.zeros(len(xy))
            for a, b in ((0, 1), (1, 0)):
                np.add.at(total, ed[:, a], xy[ed[:, b]])
                np.add.at(cnt, ed[:, a], 1)
            mean = total / np.maximum(cnt, 1)[:, None]
            xy[nf:] += .5 * (mean[nf:] - xy[nf:])
        ok = outside(xy, 0.)
        free = xy[nf:]
        fp = self.skin(free)
        nl = nf - len(edge)
        where = np.concatenate([np.concatenate(loops), np.arange(len(edge) + len(free)) + n])
        blocks += [place[nl:], fp]
        a, b, c = (np.concatenate([place, fp])[tri[:, i]] for i in range(3))
        nor = np.cross(b - a, c - a)
        wrong = ((nor * ((a + b + c) / 3 - self.mid * A(0, 1, 1) - A(0, 0, 0))).sum(1) < 0)
        out = where[tri]
        if wrong.mean() > .5:
            out = out[:, ::-1]
        faces.extend(out.tolist())
        self.co, self.faces, self.tag = np.concatenate(blocks), faces, tags
        self.free_from = n
        self._weights()
        return self

    # ---------- controls ----------
    def _weights(self):
        """How much every point follows the jaw, and its place at the mouth."""
        d, p = self.d, self.co
        h = A(d.get('hinge', (0, .012, -.050)))
        self.hinge = h
        m = d['mouth']
        lip = A(0, float(self.front(A([0.]), A([m['z']]))[0]), m['z'])
        ang = lambda q: np.arctan2(q[..., 2] - h[2], -(q[..., 1] - h[1]))
        line = ang(lip)
        chin = ang(A(0, d['chin'][0][1] - d['chin'][1][1] * .5, d['chin'][0][2] - d['chin'][1][2]))
        w = ease(line + rad(7), line - rad(11), ang(p)) * ease(chin - rad(60), chin + rad(2), np.where(p[:, 1] < h[1], ang(p), -4.))
        w *= ease(.020, -.052, p[:, 1])
        w *= ease(d['chin'][0][2] - d['chin'][1][2] - .035, d['chin'][0][2] - d['chin'][1][2] + .004, p[:, 2])
        i = self.tag['mouth']
        t = np.clip(self.lip_t / self.lip_t[-1], 0, 1)[:, None]
        ends = 1 - np.abs(self.mouth_w)
        below, above = m.get('ends', (2.4, 4.))  # smaller numbers: the lips stay closed further in from the corners
        k = m.get('corner_jaw', .34)  # how much the corners go down with the jaw
        hard = np.where(self.mouth_upper, k * (1 - ends) ** above, 1 - (1 - k) * (1 - ends) ** below)[None]
        mix = ease(0, .95, t)
        w[i] = hard * (1 - mix) + w[i] * mix
        inside = self.lip_t < 0
        w[i[inside]] = np.repeat(hard, inside.sum(), 0)
        self.jaw = w
        # Where the face turns away to the side, sliding moves lose their depth part softly.
        k = np.minimum(self.faces_front(p[:, 0], p[:, 2]), np.minimum(self.faces_front(p[:, 0] * 1.10, p[:, 2]), self.faces_front(p[:, 0], p[:, 2] - .010)))
        self.soft_edge = np.where(np.isin(np.arange(len(p)), self.tag['mouth'][self.lip_t < 0]), 0., k)
        self.on_mouth = np.zeros(len(p))
        self.on_mouth[i] = 1

    def slide(self, dx, dz, dy=0.):
        """Move along the face: the depth follows the form under the skin."""
        x, z = self.co[:, 0], self.co[:, 2]
        y = self.front(x + dx, z + dz) - self.front(x, z)
        y = np.clip(y, -.012, .016) * ease(.0, -.035, self.co[:, 1]) * self.soft_edge
        return np.stack([dx, y + dy, dz], -1)

    def around(self, c, r):
        """A soft patch round a place, 1 in the middle. Used on both sides."""
        q = both(self.co) - A(c)
        return np.exp(-((q / A(r)) ** 2).sum(-1))

    def keys(self):
        """Every face control as moves of all points. Left and right side are separate where that helps the acting."""
        d, p = self.d, self.co
        x, z, side = p[:, 0], p[:, 2], np.sign(p[:, 0])
        m = d['mouth']
        half, z0 = m['half'], m['z']
        out = {}
        # jaw
        a = rad(d.get('jaw_open', 24))
        for part, amount in (('jaw_half', .5), ('jaw', 1.)):
            t = a * amount * self.jaw
            q = p - self.hinge
            y, zz = q[:, 1], q[:, 2]
            out[part] = np.stack([0 * x, y * (np.cos(t) - 1) - zz * np.sin(t) * 1. * -1 * -1, y * np.sin(t) * 1. + zz * (np.cos(t) - 1)], -1)
            out[part][:, 1] = y * (np.cos(t) - 1) - zz * np.sin(t)
            out[part][:, 2] = zz * (np.cos(t) - 1) + y * np.sin(t)
        front = ease(-.02, -.05, p[:, 1])
        up_side = np.ones(len(p))
        i = self.tag['mouth']
        up_side[i] = self.mouth_upper[None] * 1.
        upper = np.where(self.on_mouth > 0, up_side, z > z0)
        inside = np.zeros(len(p))
        inside[i[self.lip_t < 0]] = 1
        near = np.exp(-(np.maximum(np.abs(x) - half * .2, 0) / (half * 1.5)) ** 2) * np.exp(-((z - z0) / .030) ** 2) * front
        near = np.maximum(near * ease(d['chin'][0][2] + .002, d['chin'][0][2] + .016, z), inside)  # the chin itself stays
        corner = np.exp(-((np.abs(x) - half) / (half * .62)) ** 2 - ((z - z0) / .021) ** 2) * front
        wide = np.clip(np.abs(x) / half, 0, 1.6)
        pull = np.exp(-(np.maximum(np.abs(x) - half, 0) / .037) ** 2 - ((z - z0) / .026) ** 2) * front
        pull = np.maximum(pull, inside)
        s = d.get('smile', (.016, .017))
        ch = A(d['cheek'][0])
        lift = self.around(ch + A(-.002, -.006, .006), (.034, .05, .026)) * front
        jowl = self.around(A(half + .030, -.032, z0 + .004), (.034, .050, .032)) * d.get('jowl', 0.)  # an open smile makes the lower cheeks round
        tip = self.around(A(0, d['nose_tip'][0][1], d['nose_tip'][0][2] - .004), (.026, .05, .020)) * d.get('nose_lift', .0025)
        fold = np.exp(-((np.abs(x) - (half + .017 + .28 * (z0 + .030 - z) * -1)) / .0055) ** 2) * ease(z0 - .012, z0 + .006, z) * ease(z0 + .052, z0 + .030, z) * front
        for who, sel in (('L', x > 0), ('R', x < 0)):
            share = ease(-.006, .006, x) if who == 'L' else ease(.006, -.006, x)
            grow = pull * np.minimum(wide, 1.05) ** 1.5 * share
            move = self.slide(side * grow * s[0], grow * s[1] * ease(.25, 1, wide))
            move += (self.slide(side * lift * .0022, lift * .0085, -lift * .0060) + A(0, 1., 0) * (fold * .0008)[:, None] + self.slide(0 * x, tip) + np.stack([side * jowl, 0 * x, 0 * x], -1)) * share[:, None]
            out['smile_' + who] = move
            low = corner * share
            out['frown_' + who] = self.slide(side * low * .0020, -low * .0110, low * .0010)
            stretch = pull * np.minimum(wide, 1.05) * share
            out['wide_' + who] = self.slide(side * stretch * .0110, -stretch * .0015)
            out['square_' + who] = self.slide(0 * x, near * upper * share * bump(wide, .70, .24) * .0072, 0 * x)  # the upper lip lifts beside the middle: a worried, square mouth
        q = pull * np.minimum(wide, 1.05)
        out['narrow'] = self.slide(-side * q * half * .36, 0 * x, -near * .0052)
        out['lip_up'] = self.slide(0 * x, near * upper * .0062 * (1 - .35 * np.minimum(wide, 1) ** 2), -near * upper * .0008)
        out['lip_down'] = self.slide(0 * x, -near * (1 - upper) * .0068 * (1 - .4 * np.minimum(wide, 1) ** 2), -near * (1 - upper) * .0006)
        out['lip_in'] = np.stack([0 * x, near * .0035, near * np.where(upper > .5, -1., 1.) * .0040], -1) * (1 - inside)[:, None]
        # brows
        b = A(d['brows']['in']), A(d['brows']['top']), A(d['brows']['out'])
        bz = (b[0][1] + b[1][1]) / 2
        fr = ease(-.022, -.055, p[:, 1])
        inn = np.exp(-((np.abs(x) - b[0][0]) / .022) ** 2 - ((z - b[0][1]) / .024) ** 2) * fr
        top = np.exp(-((np.abs(x) - b[1][0]) / .026) ** 2 - ((z - b[1][1]) / .026) ** 2) * fr
        far = np.exp(-((np.abs(x) - b[2][0]) / .022) ** 2 - ((z - b[2][1]) / .024) ** 2) * fr
        keep = 1 - ease(bz - .002, bz - .036, z) * .85  # the upper lid itself moves less
        for who in 'LR':
            share = ease(-.022, .022, x) if who == 'L' else ease(.022, -.022, x)
            def raise_(w, dz, dx=0., dy=0.):
                f = w * share * keep
                y = (self._brow_depth(x, z + f * dz) - self._brow_depth(x, z)) * ease(.092, .070, np.abs(x))
                return np.stack([side * ease(0, .018, np.abs(x)) * f * dx, np.clip(y, -.006, .008) * ease(.0, -.05, p[:, 1]) + f * dy, f * dz], -1)
            out['brow_in_' + who] = raise_(inn, .0125, 0., -.0002)
            out['brow_up_' + who] = raise_(top, .0120, 0., -.0008)
            out['brow_out_' + who] = raise_(far, .0095)
            out['brow_down_' + who] = raise_(np.minimum(inn + top * .8, 1), -.0085, -.0030, -.0022)
        # the cheeks press the lower lids
        out['cheek'] = self.slide(side * lift * .0015, lift * .0060, -lift * .0048)
        # lids: exact shapes on the way, so the lid slides round the eyeball
        rest = self.eye_rings()
        def lids(**kw):
            move = (self.eye_rings(**kw) - rest)
            both_ = {}
            for who in 'LR':
                o = np.zeros_like(p)
                o[self.tag['eye_' + who]] = move * (A(1, 1, 1) if who == 'L' else A(-1, 1, 1))
                both_[who] = o
            return both_
        steps = dict(up_wide=dict(up=-1.), up_25=dict(up=.25), up_50=dict(up=.5), up_75=dict(up=.75), up_100=dict(up=1.), low_down=dict(low=-1.), low_50=dict(low=.35), low_100=dict(low=.70),
                     happy_50=dict(up=.55, low=.45, happy=1.), happy_100=dict(up=1., low=1., happy=1.))
        for k, kw in steps.items():
            for who, mv in lids(**kw).items():
                out[f'{k}_{who}'] = mv
        self._calm(out, ('smile_L', 'smile_R', 'wide_L', 'wide_R', 'cheek', 'narrow', 'frown_L', 'frown_R', 'jaw_half', 'jaw'))
        return out

    def _calm(self, out, names, rounds=60):
        """Spread these moves softly over the skin, so that no fold stays where a move ends. The lips and the lids keep their exact places."""
        e = np.unique(np.sort(np.array([(q[i], q[(i + 1) % len(q)]) for q in self.faces for i in range(len(q))]), 1), axis=0)
        n = len(self.co)
        a, b = np.concatenate([e[:, 0], e[:, 1]]), np.concatenate([e[:, 1], e[:, 0]])
        count = np.maximum(np.bincount(a, minlength=n), 1)[:, None]
        free = np.ones(n)
        t = self.lip_t
        free[self.tag['mouth']] = np.broadcast_to(ease(.85, 1.35, t).reshape(-1, *[1] * (self.tag['mouth'].ndim - 1)), self.tag['mouth'].shape)
        for who in 'LR': free[self.tag['eye_' + who]] = 0
        free = free[:, None]
        for k in names:
            d0 = d = out[k]
            for _ in range(rounds):
                near = np.stack([np.bincount(a, d[b, i], n) for i in range(3)], -1) / count
                d = d0 * (1 - free) + (d * .4 + near * .6) * free
            out[k] = d

    def _brow_depth(self, x, z):
        i = getattr(self, '_forehead', None)
        if i is None:
            gx, gz = np.linspace(-.12, .12, 121), np.linspace(-.02, .14, 81)
            X, Z = np.meshgrid(gx, gz)
            o = np.stack([X.ravel(), np.full(X.size, .0), Z.ravel()], -1)
            y = np.zeros(X.size)
            ok = self.mass(o, nose=False, socket=False) < 0
            y[ok] = self.cast(o[ok], np.tile(A(0, -1., 0), (ok.sum(), 1)), nose=False, socket=False)[:, 1]
            i = self._forehead = y.reshape(X.shape)
        u, v = np.clip((x + .12) / .002, 0, 119.99), np.clip((z + .02) / .002, 0, 79.99)
        a, b = u.astype(int), v.astype(int)
        u, v = u - a, v - b
        return (i[b, a] * (1 - u) + i[b, a + 1] * u) * (1 - v) + (i[b + 1, a] * (1 - u) + i[b + 1, a + 1] * u) * v

    def normals(self, co=None):
        """Smooth normals of the points."""
        co = self.co if co is None else co
        n = np.zeros_like(co)
        for size in (3, 4):
            f = np.array([q for q in self.faces if len(q) == size])
            if len(f):
                c = np.cross(co[f[:, 1]] - co[f[:, 0]], co[f[:, 2]] - co[f[:, 0]]) if size == 3 else np.cross(co[f[:, 2]] - co[f[:, 0]], co[f[:, 3]] - co[f[:, 1]])
                for k in range(size):
                    np.add.at(n, f[:, k], c)
        return unit(n)


def mesh(name, co, faces, material=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(co.tolist(), [], faces)
    me.validate()
    me.shade_smooth()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if material:
        me.materials.append(material)
    return ob
