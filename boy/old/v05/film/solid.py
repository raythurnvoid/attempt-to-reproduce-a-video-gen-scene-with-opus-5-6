"""Solid shapes from distance functions, and real cloth laid on them.

surface() turns a distance function into an even quad mesh. drape() lets a garment fall on a body with Blender's cloth solver.
"""
import math
import bpy
import numpy as np
import openvdb as vdb
import look as L
from head import A, bump, carve, ease, egg, join, limb, unit


def joins(k, *parts):
    f = parts[0]
    for q in parts[1:]:
        f = join(f, q, k)
    return f


def slope(f, p, e=.0008):
    g = np.stack([f(p + d) - f(p - d) for d in np.eye(3) * e], -1) / (2 * e)
    return g


def surface(f, lo, hi, step, relax=6):
    """Even quads on f = 0 inside the box. Points outside have f > 0. Returns points and quads that face outward."""
    lo, hi = A(lo), A(hi)
    n = np.ceil((hi - lo) / step).astype(int) + 1
    # look only at blocks near the surface
    block = 8
    nb = n // block + 1
    c = np.stack(np.meshgrid(*[(np.arange(k) + .5) * block for k in nb], indexing='ij'), -1).reshape(-1, 3)
    near = np.abs(f(lo + c * step)) < block * step * 1.25
    grid = np.full(nb * block, 1., np.float32)
    far = f(lo + c * step)
    cells = np.stack(np.meshgrid(*[np.arange(block)] * 3, indexing='ij'), -1).reshape(-1, 3)
    b = np.stack(np.unravel_index(np.arange(len(c)), nb), -1) * block
    for i in np.flatnonzero(~near):
        x, y, z = b[i]
        grid[x:x + block, y:y + block, z:z + block] = np.sign(far[i])
    idx = np.flatnonzero(near)
    for s in range(0, len(idx), 400):
        part = idx[s:s + 400]
        q = (b[part][:, None] + cells[None]).reshape(-1, 3)
        grid[q[:, 0], q[:, 1], q[:, 2]] = f(lo + q * step)
    g = vdb.FloatGrid(1.)
    g.copyFromArray(np.clip(grid, -1, 1))
    p, quads = g.convertToQuads(isovalue=0.)
    p = p.astype(float) * step + lo
    quads = quads.astype(int)
    for k in range(relax):
        s = np.zeros_like(p)
        cnt = np.zeros(len(p))
        for a in range(4):
            i, j = quads[:, a], quads[:, (a + 1) % 4]
            np.add.at(s, i, p[j]); np.add.at(s, j, p[i])
            np.add.at(cnt, i, 1); np.add.at(cnt, j, 1)
        if k:
            p = p + (s / np.maximum(cnt, 1)[:, None] - p) * .5
        g_ = slope(f, p)
        p = p - g_ * (f(p) / np.maximum((g_ ** 2).sum(1), .05))[:, None]
    nrm = np.cross(p[quads[:, 2]] - p[quads[:, 0]], p[quads[:, 3]] - p[quads[:, 1]])
    out = slope(f, p[quads].mean(1))
    if (nrm * out).sum() < 0:
        quads = quads[:, ::-1]
    return p, quads


def keep(p, quads, ok):
    """Only the faces whose points are all inside, without lone points."""
    q = quads[ok[quads].all(1)]
    used = np.zeros(len(p), bool)
    used[q] = True
    new = np.cumsum(used) - 1
    return p[used], new[q]


def border(n, quads):
    """True for points on an open edge."""
    e = np.sort(np.concatenate([quads[:, [k, (k + 1) % 4]] for k in range(4)]), 1)
    u, c = np.unique(e, axis=0, return_counts=True)
    b = np.zeros(n, bool)
    b[u[c == 1]] = True
    return b


def mesh(name, p, faces, mat=None, uv=None):
    me = bpy.data.meshes.new(name)
    faces = np.asarray(faces)
    me.vertices.add(len(p))
    me.vertices.foreach_set('co', np.asarray(p, np.float32).ravel())
    me.loops.add(faces.size)
    me.loops.foreach_set('vertex_index', faces.astype(np.int32).ravel())
    me.polygons.add(len(faces))
    me.polygons.foreach_set('loop_start', np.arange(0, faces.size, faces.shape[1], dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', [True] * len(faces))
    if uv is not None:
        me.uv_layers.new(name='UVMap').uv.foreach_set('vector', np.asarray(uv, np.float32).ravel())
    if mat:
        me.materials.append(mat)
    me.update()
    return L.link(bpy.data.objects.new(name, me))


def points(me):
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', v)
    return v.reshape(-1, 3).astype(float)


def drape(p, quads, body, lo, hi, *, pin, more=.04, frames=30, bend=.4, stiff=18., weight=.30, body_step=.010, gap=.004, down=(0, 0, -1), selfhit=False, pull=1.):
    """Cloth points after a real fall on a body. pin: 0 free .. 1 fixed, per point. more: how much longer the cloth is than its shape."""
    sc = bpy.context.scene
    b = mesh('drape body', *surface(body, lo, hi, body_step))
    b.modifiers.new('hit', 'COLLISION')
    b.collision.thickness_outer, b.collision.cloth_friction, b.collision.damping = gap, 14, .5
    ob = mesh('drape cloth', p, quads)
    g = ob.vertex_groups.new(name='pin')
    for w in np.unique(np.round(pin[pin > 0], 2)):
        g.add(np.flatnonzero(np.round(pin, 2) == w).tolist(), float(w), 'REPLACE')
    m = ob.modifiers.new('cloth', 'CLOTH')
    s, c = m.settings, m.collision_settings
    s.quality, s.mass, s.air_damping = 7, weight, 3.
    s.tension_stiffness = s.compression_stiffness = stiff
    s.shear_stiffness, s.bending_stiffness = stiff * .45, bend
    s.tension_damping = s.compression_damping = s.shear_damping = 12
    s.bending_damping = .6
    s.vertex_group_mass, s.pin_stiffness = 'pin', 3.
    s.shrink_min, s.shrink_max = -more, -more
    s.effector_weights.gravity = pull
    c.collision_quality, c.distance_min = 3, gap
    c.use_self_collision, c.self_distance_min = selfhit, gap
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    old = sc.gravity[:], sc.frame_start, sc.frame_end, sc.frame_current
    sc.gravity = tuple(9.81 * unit(A(down)))
    sc.frame_start, sc.frame_end = 1, frames
    for f in range(1, frames + 1):
        sc.frame_set(f)
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    out = points(e.data)
    sc.gravity, sc.frame_start, sc.frame_end = old[:3]
    sc.frame_set(old[3])
    for o in (ob, b):
        me = o.data
        bpy.data.objects.remove(o)
        bpy.data.meshes.remove(me)
    if not np.isfinite(out).all():
        raise ValueError('cloth run failed')
    return out


def soften(p, quads, times, share=.5, hold=None):
    """Light smoothing that keeps the open edges."""
    e = np.concatenate([quads[:, [k, (k + 1) % 4]] for k in range(4)])
    cnt = np.bincount(e.ravel(), minlength=len(p)).astype(float)[:, None]
    stay = border(len(p), quads) if hold is None else hold
    for _ in range(times):
        s = np.stack([np.bincount(e[:, 0], p[e[:, 1], k], len(p)) + np.bincount(e[:, 1], p[e[:, 0], k], len(p)) for k in range(3)], 1)
        q = p + (s / cnt - p) * share
        p = np.where(stay[:, None], p, q)
    return p


def rope(name, pts, r, mat=None, sides=8, closed=False, uv=True):
    """Round tube along points. r is one number or one per point."""
    pts = A(pts)
    n = len(pts)
    d = unit(np.roll(pts, -1, 0) - np.roll(pts, 1, 0)) if closed else unit(np.gradient(pts, axis=0))
    u = np.empty_like(pts)
    ref = A(0, 0, 1.) if abs(d[0][2]) < .9 else A(1., 0, 0)
    u[0] = unit(np.cross(d[0], ref))
    for i in range(1, n):
        q = u[i - 1] - d[i] * (u[i - 1] @ d[i])
        u[i] = unit(q)
    v = np.cross(d, u)
    a = np.arange(sides) * 2 * math.pi / sides
    r = np.broadcast_to(r, (n,))[:, None, None]
    p = pts[:, None] + r * (u[:, None] * np.cos(a)[:, None] + v[:, None] * np.sin(a)[:, None])
    i = np.arange(n * sides).reshape(n, sides)
    j = np.roll(i, -1, 0) if closed else i[1:]
    i = i if closed else i[:-1]
    f = np.stack([i, np.roll(i, -1, 1), np.roll(j, -1, 1), j], -1).reshape(-1, 4)
    k = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    w = None
    if uv:
        m = len(i)
        s = np.tile(np.arange(sides), m)
        t = np.repeat(np.arange(m), sides)
        k2 = np.append(k, k[-1])
        w = np.stack([np.stack([s / sides, k2[t]], -1), np.stack([(s + 1) / sides, k2[t]], -1), np.stack([(s + 1) / sides, k2[t + 1]], -1), np.stack([s / sides, k2[t + 1]], -1)], 1)
    return mesh(name, p.reshape(-1, 3), f, mat, w)


def curve(points_, n, closed=False):
    """Smooth line through a few points (Catmull-Rom), n even steps along its length."""
    p = A(points_)
    q = np.concatenate([p[-1:], p, p[:2]]) if closed else np.concatenate([2 * p[:1] - p[1:2], p, 2 * p[-1:] - p[-2:-1]])
    out = []
    for i in range(len(q) - 3):
        t = np.linspace(0, 1, 24, endpoint=False)[:, None]
        a, b, c, d = q[i:i + 4]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    out = np.concatenate(out + ([] if closed else [p[-1:]]))
    if closed:
        out = np.concatenate([out, out[:1]])
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(out, axis=0), axis=1))])
    at = np.linspace(0, s[-1], n, endpoint=not closed)
    return np.stack([np.interp(at, s, out[:, k]) for k in range(out.shape[1])], -1)
