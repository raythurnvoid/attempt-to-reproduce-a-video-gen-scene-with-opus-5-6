"""Bones for the people. One armature per person, in person space: middle of the eyes at rest is 0, face to -Y, z up. The clothes, the neck skin and the hands follow it."""
import math
import bpy
import numpy as np
from bpy_extras import anim_utils
from mathutils import Euler, Matrix, Vector
from mathutils.kdtree import KDTree
import look as L
import dress
import wear as W
from head import A, ease, unit
from solid import points


def on_bone(ob, rig, bone, M=None):
    """Hangs an object on a bone. M is its place in person space, or its own matrix when not given."""
    M = Matrix(M) if M is not None else ob.matrix_basis.copy()
    b = rig.data.bones[bone]
    ob.parent, ob.parent_type, ob.parent_bone = rig, 'BONE', bone
    ob.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
    ob.matrix_basis = M


def bind(ob, rig, weights):
    ob.parent = rig
    for k, w in weights.items():
        w = np.round(np.asarray(w, float), 3)
        if w.max() <= 0: continue
        g = ob.vertex_groups.new(name=k)
        order = np.argsort(w)
        vals, first = np.unique(w[order], return_index=True)
        for v, part in zip(vals, np.split(order, first[1:])):
            if v > 0: g.add(part.tolist(), float(v), 'REPLACE')
    m = ob.modifiers.new('Bones', 'ARMATURE')
    m.object = rig
    ob.modifiers.move(len(ob.modifiers) - 1, 0)


def near(src, weights, p, k=4):
    """Weights of the closest points of another mesh."""
    t = KDTree(len(src))
    for i, v in enumerate(src): t.insert(v, i)
    t.balance()
    hit = [t.find_n(v, k) for v in p]
    idx = np.array([[h[1] for h in n] for n in hit])
    w = 1 / (np.array([[h[2] for h in n] for n in hit]) + 1e-3)
    w /= w.sum(1, keepdims=True)
    return {b: (v[idx] * w).sum(1) for b, v in weights.items()}


def sleeve_weights(rest, J, k, tag):
    J = {n: A(v) for n, v in J.items()}
    t = W.torso(rest, J, k, .017)
    out, left = {}, np.ones(len(rest))
    for s, side in (('L', 1), ('R', -1)):
        S, E, H = J['shoulder_' + s], J['elbow_' + s], J['wrist_' + s]
        d = W.arm(rest, J, k, s, .013)
        c = J['neck'][0]
        a = ease(-.045, .040, (rest[:, 0] - S[0] * .94 - c * .06) * side + .25 * np.maximum(S[2] - .05 - rest[:, 2], 0))
        a = np.maximum(a, ease(.02, .09, (rest - E) @ unit(H - E))) * ease(.035, -.015, d - t)  # the forearm is all arm, also when it lies in front of the belly
        mid = unit(unit(E - S) + unit(H - E))
        f = ease(-.040, .040, (rest - E) @ mid) * ease(-.02, .10, (rest - S) @ unit(E - S))
        h = ease(-.015, .035, (rest - H) @ unit(H - E)) * .5 * f
        out[f'arm_{s}_{tag}'], out[f'fore_{s}_{tag}'], out[f'hand_{s}_{tag}'] = a * (1 - f), a * (f - h), a * h
        left = left - a
    z = rest[:, 2]
    w = J['waist'][2]
    neck = ease(J['neck'][2] - .015, J['neck'][2] + .035, z) * .45
    chest = ease(w - .10, w + .12, z)
    left = np.maximum(left, 0)
    return out | {'neck': left * neck, 'chest': left * (1 - neck) * chest, 'hips': left * (1 - neck) * (1 - chest)}


def leg_weights(rest, key):
    J = {n: A(v) for n, v in W.LEGS[key].items()}
    side = np.stack([np.minimum(W.limb(rest, J['hip_' + t], J['knee_' + t], .09, .07), W.limb(rest, J['knee_' + t], J['ankle_' + t], .07, .05)) for t in 'LR'], -1)
    l = ease(-.02, .02, side[:, 1] - side[:, 0])
    out, seat = {}, 0
    for t, on in (('L', l), ('R', 1 - l)):
        H, N, K = J['hip_' + t], J['knee_' + t], J['ankle_' + t]
        a = ease(-.02, .12, (rest - H) @ unit(N - H))
        b = ease(-.05, .05, (rest - N) @ unit(unit(N - H) + unit(K - N)))
        out[f'thigh_{t}'], out[f'shin_{t}'] = on * a * (1 - b), on * b
        seat = seat + on * (1 - a) * (1 - b)
    return out | {'hips': seat}


class Actor:
    """A body with bones and all clothes of one person. poses: names from wear.POSE."""

    def __init__(self, name, poses, scale=1., head=None, legs=None):
        self.name, self.poses, self.wear, self.hand, self.skin = name, poses, {}, {}, {}
        J0 = {k: A(v) for k, v in W.POSE[poses[0]].items()}
        self.J = J0
        arm = bpy.data.armatures.new(name + '_bones')
        rig = self.rig = L.link(bpy.data.objects.new(name + '_rig', arm))
        rig.scale = (scale,) * 3
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode='EDIT')
        E = arm.edit_bones

        def bone(k, a, b, up=None, roll=(0, -1, 0)):
            e = E.new(k)
            e.head, e.tail = Vector(a), Vector(b)
            e.parent = E[up] if up else None
            e.align_roll(Vector(roll))
            return e
        n, w, h = J0['neck'], J0['waist'], J0['hips']
        top = -.10 if head is None else head.h.d['chin'][0][2] + .035
        bone('hips', h, (h[0], h[1], w[2]))
        bone('chest', (w[0], w[1], w[2]), (w[0], w[1], n[2] - .01), 'hips')
        bone('neck', (n[0], n[1], n[2] - .01), (n[0], n[1], top), 'chest')
        bone('head', (n[0], n[1] - .010, top), (n[0], n[1] - .010, top + .22), 'neck')
        for p in poses:
            J = {k: A(v) for k, v in W.POSE[p].items()}
            for s in 'LR':
                S, B, H = J['shoulder_' + s], J['elbow_' + s], J['wrist_' + s]
                bone(f'arm_{s}_{p}', S, B, 'chest')
                bone(f'fore_{s}_{p}', B, H, f'arm_{s}_{p}')
                bone(f'hand_{s}_{p}', H, H + unit(H - B) * .06, f'fore_{s}_{p}')
        if legs:
            G = {k: A(v) for k, v in W.LEGS[legs].items()}
            for s in 'LR':
                bone(f'thigh_{s}', G['hip_' + s], G['knee_' + s], 'hips')
                bone(f'shin_{s}', G['knee_' + s], G['ankle_' + s], f'thigh_{s}')
                bone(f'foot_{s}', G['ankle_' + s], G['ankle_' + s] + A(0, -.10, 0), f'shin_{s}', (0, 0, 1))
        bpy.ops.object.mode_set(mode='OBJECT')
        for b in rig.pose.bones: b.rotation_mode = 'ZXY'
        for p in poses: self._clothes(p)
        if legs: self._legs(legs)
        self.head = head
        if head is not None:
            grow = Matrix.Scale(head.h.d.get('grow', 1.), 4)  # the finished head may be a little bigger than it was sculpted
            on_bone(head.root, rig, 'head', grow)
            head.skin.data.transform(grow, shape_keys=True)
            q = points(head.skin.data)
            c = head.h.d['chin'][0][2]
            low = ease(c + .040, c - .035, q[:, 2]) * ease(-.062, -.026, q[:, 1])
            base = ease(n[2] + .035, n[2] - .035, q[:, 2])
            head.skin.parent = None
            bind(head.skin, rig, {'head': 1 - low, 'neck': low * (1 - base), 'chest': low * base})

    def control(self, tag, bone, chain):
        """An empty at the wrist or ankle. The arm or leg reaches for it, and the hand or foot turns with it."""
        rig, b = self.rig, self.rig.data.bones[bone]
        c = L.link(bpy.data.objects.new(f'{self.name}_{tag}', None))
        c.empty_display_type, c.empty_display_size = 'SPHERE', .03
        c.parent, c.location = rig, b.matrix_local.translation
        c.rotation_mode = 'ZXY'
        g = L.link(bpy.data.objects.new(f'{self.name}_{tag}_turn', None))
        g.empty_display_size = .02
        g.parent = c
        g.matrix_basis = b.matrix_local.to_3x3().to_4x4()
        k = rig.pose.bones[rig.data.bones[bone].parent.name].constraints.new('IK')
        k.target, k.chain_count, k.use_stretch = c, chain, False
        k = rig.pose.bones[bone].constraints.new('COPY_ROTATION')
        k.target = g
        c['home'] = list(c.location)
        return c

    def _clothes(self, p):
        obs = dress.dress(p) if not p.startswith('dad_walk') and not p.startswith('dad_sit') else dress.dress(p)
        worn, rest, _ = dress.LAST[p + '_sweater']
        w = sleeve_weights(rest, W.POSE[p], W.SIZE[p.split('_')[0]], p)
        self.skin[p] = (worn, w)
        legs = [o for o in obs if any(k in o.name for k in ('_jeans', '_turnup', '_slipper', '_ankle')) or (o.parent and '_slipper' in o.parent.name)]
        self.legwear = legs or getattr(self, 'legwear', [])
        out = []
        for o in obs:
            if o in legs or o.parent: continue
            if '_hand_' in o.name:
                s = o.name.split('_hand_')[1][0]
                bpy.context.view_layer.update()
                on_bone(o, self.rig, f'hand_{s}_{p}', o.matrix_world)
                self.hand[p, s] = o
            elif o.name.endswith('_sweater'): bind(o, self.rig, w)
            else: bind(o, self.rig, near(worn, w, points(o.data)))
            out.append(o)
        self.wear[p] = out
        for s in 'LR': self.hand[p, s + 'c'] = self.control(f'{p}_hand_{s}', f'hand_{s}_{p}', 2)

    def _legs(self, key):
        worn, rest, _ = dress.LAST[key + '_jeans']
        w = leg_weights(rest, key)
        self.skin['legs'] = (worn, w)
        bpy.context.view_layer.update()
        for o in self.legwear:
            if o.parent: continue
            s = o.name[-1]
            if '_slipper_' in o.name or '_ankle_' in o.name: on_bone(o, self.rig, f'foot_{s}' if '_slipper_' in o.name else f'shin_{s}', o.matrix_world)
            elif o.name.endswith('_jeans'): bind(o, self.rig, w)
            else: bind(o, self.rig, near(worn, w, points(o.data)))
        self.foot = {s: self.control(f'foot_{s}', f'foot_{s}', 2) for s in 'LR'}

    def bone_at(self, name, frame):
        """Where a bone takes things at a frame, worked out from the written keys: a matrix from person space at rest to the world."""
        ad = self.rig.animation_data
        val = {(c.data_path, c.array_index): c.evaluate(frame) for c in anim_utils.action_ensure_channelbag_for_slot(ad.action, ad.action_slot).fcurves}
        get = lambda path: [val.get((path, i), 0.) for i in range(3)]
        b = self.rig.data.bones[name]
        P, up = Matrix.LocRotScale(Vector(get('location')), Euler(get('rotation_euler')), Vector([val.get(('scale', i), v) for i, v in enumerate(self.rig.scale)])), None
        for c in [*reversed(b.parent_recursive), b]:
            P = P @ (up.matrix_local.inverted() @ c.matrix_local if up else c.matrix_local) @ Euler(get(f'pose.bones["{c.name}"].rotation_euler'), 'ZXY').to_matrix().to_4x4()
            up = c
        return P @ b.matrix_local.inverted()

    def follow(self, ob, pose_):
        """Something that lies on the clothes, such as a light string."""
        src, w = self.skin[pose_]
        if 'legs' in self.skin and pose_ != 'legs':
            s2, w2 = self.skin['legs']
            keys = set(w) | set(w2)
            w = {k: np.concatenate([w.get(k, np.zeros(len(src))), w2.get(k, np.zeros(len(s2)))]) for k in keys}
            src = np.concatenate([src, s2])
        bind(ob, self.rig, near(src, w, points(ob.data), 6))
