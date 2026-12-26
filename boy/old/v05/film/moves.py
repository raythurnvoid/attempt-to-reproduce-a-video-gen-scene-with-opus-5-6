"""The timeline: every moving value is a short list of keys per shot. Between two shots a value jumps, it never glides."""
import math
import bpy
import numpy as np
from bpy_extras import anim_utils

SHOTS = {1: (0, 17), 2: (18, 52), 3: (53, 84), 4: (85, 205), 5: (206, 250), 6: (251, 301)}
TRACKS = {}  # (block, path, index) -> {shot: [(frame, value, interpolation)]}


def key(block, path, shot, keys, index=None, deg=False, how='BEZIER'):
    """keys: [(frame, value)]. A value may be a number or a tuple, one number per axis."""
    if not isinstance(keys, (list, tuple)) or not isinstance(keys[0], (list, tuple)) or len(keys[0]) != 2:
        keys = [(SHOTS[shot][0], keys)]
    many = np.ndim(keys[0][1]) > 0
    for i in (range(len(keys[0][1])) if many else [None]):
        k = i if many else (index or 0)
        t = TRACKS.setdefault((block.name, type(block).__name__), (block, {}))[1].setdefault((path, k), {})
        t[shot] = [(float(f), math.radians(v[i] if many else v) if deg else float(v[i] if many else v), how) for f, v in keys]


def pose(rig, bone, shot, keys):
    """Turn of a bone in degrees: (nod down, turn to screen right, tilt)."""
    key(rig, f'pose.bones["{bone}"].rotation_euler', shot, keys, deg=True)


def show(ob, *shots):
    """The object and everything on it is rendered only in these shots."""
    for o in [ob] + list(ob.children_recursive):
        for s in SHOTS:
            key(o, 'hide_render', s, [(SHOTS[s][0], 0. if s in shots else 1.)], how='CONSTANT')


def flush(*only):
    """Writes the keys of all blocks, or only of the given ones. The value of a shot starts half a frame before its first picture."""
    for name, (block, paths) in list(TRACKS.items()):
        if only and block not in only: continue
        ad = block.animation_data or block.animation_data_create()
        if ad.action: raise ValueError(f'{block.name} already has its keys')
        del TRACKS[name]
        act = bpy.data.actions.new(block.name + ' moves')
        slot = act.slots.new(block.id_type, block.name)
        ad.action, ad.action_slot = act, slot
        bag = anim_utils.action_ensure_channelbag_for_slot(act, slot)
        for (path, i), shots in paths.items():
            rows = []
            for s in sorted(shots):
                k = sorted(shots[s])
                if rows: rows[-1] = (*rows[-1][:2], 'CONSTANT')
                start = SHOTS[s][0] - .5
                if k[0][0] > start: rows.append((start, k[0][1], 'LINEAR'))
                rows += k
            if len(rows) == 2 and rows[0][1] == rows[1][1]: rows = rows[:1]
            fc = bag.fcurves.new(path, index=i)
            fc.keyframe_points.add(len(rows))
            for p, (f, v, how) in zip(fc.keyframe_points, rows):
                p.co = (f, v)
                p.interpolation = how
                p.handle_left_type = p.handle_right_type = 'AUTO_CLAMPED'
            fc.update()


def through(keys, frames):
    """A smooth way through a few (frame, value) keys that keeps its speed at both ends. Returns one value per frame."""
    f, v = np.array([k[0] for k in keys], float), np.array([k[1] for k in keys], float)
    v = v.reshape(len(f), -1)
    d = np.diff(v, axis=0) / np.diff(f)[:, None]
    m = np.empty_like(v)
    if len(f) == 2: m[:] = d[0]
    else:
        w = np.diff(f)
        m[1:-1] = (d[:-1] * w[1:, None] + d[1:] * w[:-1, None]) / (w[1:] + w[:-1])[:, None]
        m[0], m[-1] = 1.5 * d[0] - .5 * m[1], 1.5 * d[-1] - .5 * m[-2]
    x = np.clip(np.asarray(frames, float), f[0], f[-1])
    i = np.clip(np.searchsorted(f, x, 'right') - 1, 0, len(f) - 2)
    h = f[i + 1] - f[i]
    t = ((x - f[i]) / h)[:, None]
    h = h[:, None]
    return (2 * t ** 3 - 3 * t ** 2 + 1) * v[i] + (t ** 3 - 2 * t ** 2 + t) * h * m[i] + (-2 * t ** 3 + 3 * t ** 2) * v[i + 1] + (t ** 3 - t ** 2) * h * m[i + 1]


def glide(block, path, shot, keys, deg=False):
    """Like key, but one smooth way without a stop at every key. It is written frame by frame."""
    a, b = SHOTS[shot]
    lo, hi = min(max(a, int(keys[0][0])), b), min(b, int(math.ceil(keys[-1][0])))
    frames = np.arange(lo, hi + 1)
    v = through(keys, frames)
    key(block, path, shot, [(int(f), tuple(q) if len(q) > 1 else float(q[0])) for f, q in zip(frames, v)], deg=deg, how='LINEAR')
