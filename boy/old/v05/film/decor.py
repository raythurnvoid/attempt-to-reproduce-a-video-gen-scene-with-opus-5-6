"""Light strings and tinsel. A string is wound round the clothes in loops and pulled tight, a tinsel lies on what is under it. Person space of the wearer."""
import math
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import props as Q
from head import A, ease, unit
from solid import curve, points


def tree(p, q):
    return BVHTree.FromPolygons([Vector(v) for v in p], np.asarray(q).tolist())


def tighten(r, a):
    """The tight form of a loop. r: distance from the middle for each angle a. A string pulls straight between the places where it touches."""
    n, out = len(r), r.copy()
    step = 2 * math.pi / n
    m = int(math.pi * .92 / step)
    for i in range(1, m):
        for j in range(1, m - i):
            ra, rb = np.roll(r, i), np.roll(r, -j)
            line = math.sin((i + j) * step) / (math.sin(j * step) / ra + math.sin(i * step) / rb)
            out = np.maximum(out, line)
    return out


def loops(everything, body, rows, mid, *, gap=.007, tight=.9, n=72, narrow=-.47):
    """A long winding. rows: (height, tilt, direction of the tilt) for every turn. Above narrow it holds the arms too, below only the body."""
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    line = []
    for k, (z, tilt, way) in enumerate(rows[:-1]):
        zz = z + (rows[k + 1][0] - z) * a / (2 * math.pi) + tilt * np.sin(a - way)
        r = np.zeros(n)
        for i, (t, h) in enumerate(zip(a, zz)):
            d = Vector((math.sin(t), -math.cos(t), 0))
            c = Vector((mid(h)[0], mid(h)[1], h))
            hit = (everything if h > narrow else body).ray_cast(c + d * .9, -d)[0]
            r[i] = (hit - c).length if hit else .12
        r = np.maximum(r + gap, tighten(r, a) * tight + r * (1 - tight) + gap)
        c = A([mid(h) for h in zz])
        line.append(np.stack([c[:, 0] + np.sin(a) * r, c[:, 1] - np.cos(a) * r, zz], -1))
    return np.concatenate(line)


def lay(flat, trees, floor, *, up=.006, pull=.6, n=260, soft=9):
    """A line over legs and floor: (x, y) places, the height comes from what lies under it. pull: how straight it hangs from top to top."""
    p = curve([(x, y, 0.) for x, y in flat], n)
    z = np.full(n, floor)
    for i, (x, y, _) in enumerate(p):
        for t in trees:
            hit = t.ray_cast(Vector((x, y, -.35)), Vector((0, 0, -1.)))[0]
            if hit: z[i] = max(z[i], hit[2])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p[:, :2], axis=0), axis=1))])
    top = z.copy()
    for i in range(n):
        near = np.flatnonzero((s > s[i] - .30) & (s < s[i] + .30))
        l, r = near[near <= i], near[near >= i]
        # the straight line between the best support on each side
        a, b = s[i] - s[l], s[r] - s[i]
        both = a[:, None] + b[None]
        w = (z[l][:, None] * b[None] + z[r][None] * a[:, None]) / np.maximum(both, 1e-6)
        top[i] = max(z[i], w[both > 1e-6].max())
    k = np.ones(soft) / soft
    h = np.maximum(z, z + (top - z) * pull)
    for _ in range(3 if soft > 9 else 1): h = np.maximum(np.convolve(np.pad(h, soft // 2, 'edge'), k, 'valid'), z)
    return np.stack([p[:, 0], p[:, 1], h + up], -1)


def hang(pin, first, frames, *, n=90, settle=45, steps=8, thick=.04, round_=(), grip=.55, hook=None):
    """A loose string: its first point is held at pin(frame), the rest falls, lies on the floor and on round things. first: a few places of the string before it settles.
    round_: functions (frame) -> (middle, radius). hook: (frame, function): from this frame on the string is caught there and goes along. Returns the string for every frame."""
    p = curve(first, n)
    long = np.linalg.norm(np.diff(p, axis=0), axis=1).mean()
    q, out, dt, caught = p.copy(), {}, 1 / 25 / steps, None
    for f in range(frames[0] - settle, frames[-1] + 1):
        for k in range(steps):
            t = max(f - 1 + (k + 1) / steps, frames[0])
            v = (p - q) * (.985 if f > frames[0] else .93)
            v[p[:, 2] < thick + .003, :2] *= grip  # wool rug: it does not slide by itself
            q = p.copy()
            p = p + v - A(0, 0, 9.81) * dt * dt
            for _ in range(20):
                for i in (0, 1):
                    d = p[i + 1::2] - p[i:-1:2]
                    l = np.linalg.norm(d, axis=1)[:, None]
                    c = d * (1 - long / l) / 2
                    p[i:-1:2] += c; p[i + 1::2] -= c
                d = p[4:] - p[:-4]  # it does not fold sharply
                l = np.linalg.norm(d, axis=1)[:, None]
                c = d * np.minimum(1 - 3.3 * long / np.maximum(l, 1e-6), 0) / 4
                p[:-4] += c; p[4:] -= c
                for ball in round_:
                    m, r = ball(t)
                    d = p - A(m)
                    l = np.linalg.norm(d, axis=1)[:, None]
                    p += d / l * np.maximum(r + thick - l, 0)
                p[:, 2] = np.maximum(p[:, 2], thick)
                p[0] = pin(t)
                if hook and t >= hook[0]:
                    if caught is None: caught = 5 + int(np.argmin(np.linalg.norm(p[5:] - A(hook[1](t)), axis=1)))
                    p[caught] = hook[1](t)
        if f >= frames[0]: out[f] = p.copy()
    return out


def waves(n, size, seed):
    """Soft uneven waves for a line of n points: two numbers per point, 0 at both ends."""
    rng, s = np.random.default_rng(seed), np.linspace(0, 1, n)
    return sum(np.sin(2 * math.pi * k * s[:, None] + rng.uniform(0, 6.3, 2)) * rng.uniform(.5, 1., 2) / k for k in (1, 2, 3)) * size * np.sin(math.pi * s)[:, None] ** .5


def arch(top, left, right, seed, low=1160., n=19, wave=.05):
    """A string thrown up in an arch, in picture places: the highest point, where the two legs leave the picture, and own waves."""
    a = np.linspace(-math.pi / 2, math.pi / 2, n)
    half, mid, k = (right - left) / 2, (left + right) / 2, 2 / 2.7
    u = mid + half * np.sign(np.sin(a)) * abs(np.sin(a)) ** k + (top[0] - mid) * np.cos(a)
    v = low - (low - top[1]) * np.cos(a) ** k
    return np.stack([u, v], -1) + waves(n, wave * half, seed)


def swing(a, b, bow, seed, n=9, wave=.04):
    """A string between two picture places with a bow to one side and own waves."""
    a, b, s = A(a), A(b), np.linspace(0, 1, n)[:, None]
    d = b - a
    return a + d * s + A(d[1], -d[0]) * bow * np.sin(math.pi * s) + waves(n, wave * np.linalg.norm(d), seed)


def outside(p, trees, room):
    """Moves points out of the clothes until they have the given distance to them."""
    p = p.copy()
    for _ in range(3):
        for t in trees:
            for i, v in enumerate(p):
                hit, nrm, _, d = t.find_nearest(Vector(v))
                if hit is None: continue
                out = A(nrm)
                side = (v - A(hit)) @ out
                if side < room: p[i] = A(hit) + out * room if side < 0 else v + out * (room - side)
    return p


def morph(obs_by_time, block_name, keyed):
    """The same object built for several moments: the first one stays and gets the other forms as shape keys. keyed(key block, moment number) writes the timing."""
    base = obs_by_time[0]
    for k, ob in enumerate(base):
        ob.shape_key_add(name='0')
        for i, other in enumerate(obs_by_time[1:], 1):
            b = ob.shape_key_add(name=str(i))
            co = points(other[k].data)
            b.data.foreach_set('co', co.astype(np.float32).ravel())
        keyed(ob)
    for other in obs_by_time[1:]:
        for ob in other: bpy.data.objects.remove(ob)
    return base
