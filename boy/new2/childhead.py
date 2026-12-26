"""Puts the Boy's own head (child.py) into Blender: one editable mesh with whole poses as shape keys, a smoothing modifier, skin colours, eyes, brows, lashes, teeth.
The numbers named after the poses on the empty '<name>_head' drive everything: up, oh, shut, smile, onset, laugh, and look_x, look_z for the eyes."""
import math
import bpy
import numpy as np
import look as L
import eyes
import hair
import person
from head import mesh
import child as C
from child import A

hexa = lambda c: A(L.linear(c))
ease = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
POSES = tuple(C.POSES)
SKIN, LIPS, BROW = '#dca091', '#c96f69', '#75493d'
EYE = dict(iris=.435, pupil=.46, dark='#30130c', light='#80452c', white='#ece4de', bulge=.030, glow=.06, soft=.25)


def skin_material(name):
    m, n, b = L.material(name, rough=.46, Specular_IOR_Level=.42, Subsurface_Weight=.28, Subsurface_Radius=(.0055, .0036, .0030), Subsurface_Scale=1.)
    t = n.tree
    at = lambda k, out='Fac': n.add('ShaderNodeAttribute', attribute_name=k).outputs[out]
    do = lambda op, *v, clamp=False: n.add('ShaderNodeMath', dict(enumerate(v)), operation=op, use_clamp=clamp).outputs[0]
    step = lambda v, a, b_: n.add('ShaderNodeMapRange', {'Value': v, 'From Min': a, 'From Max': b_}, interpolation_type='SMOOTHSTEP').outputs[0]
    mix = lambda f, a, c, how='MIX': n.add('ShaderNodeMix', {0: f, 6: a, 7: c if not isinstance(c, str) else (*hexa(c), 1.)}, data_type='RGBA', blend_type=how).outputs[2]
    rest = at('rest', 'Vector')
    s = n.add('ShaderNodeSeparateXYZ', {'Vector': rest})
    x, y, z = do('ABSOLUTE', s.outputs[0]), s.outputs[1], s.outputs[2]

    def spot(c, r):  # a soft patch round a place of the face, 1 in its middle, the same on both sides
        q = [do('POWER', do('DIVIDE', do('SUBTRACT', v, a / 1000), k / 1000), 2.) for v, a, k in zip((x, y, z), c, r)]
        return do('EXPONENT', do('MULTIPLY', do('ADD', do('ADD', q[0], q[1]), q[2]), -1.))
    c = mix(0., (*hexa(SKIN), 1.), (1, 1, 1, 1))
    red = lambda c, f, k, tone: mix(do('MULTIPLY', f, k), c, (*tone, 1.), 'MULTIPLY')
    c = red(c, spot((52, -88, -44), (31, 40, 25)), .95, (1., .64, .56))   # cheeks
    c = red(c, spot((0, -120, -40), (24, 28, 18)), .85, (1., .60, .53))   # tip of the nose
    c = red(c, spot((0, -92, -128), (22, 30, 14)), .35, (1., .76, .70))   # chin
    c = red(c, spot((50, -84, 22), (30, 30, 12)), .40, (.97, .78, .73))   # over the eyes
    c = red(c, step(at('ear'), 0., .8), .85, (1., .74, .66))
    patch = n.add('ShaderNodeTexNoise', {'Vector': rest, 'Scale': 75., 'Detail': 3.}).outputs[0]
    c = red(c, step(patch, .38, .66), .40, (1., .87, .84))
    # freckles over the nose and the cheeks, a few on the forehead
    v = n.add('ShaderNodeTexVoronoi', {'Vector': rest, 'Scale': 420., 'Randomness': 1.})
    r = n.add('ShaderNodeSeparateColor', {'Color': v.outputs['Color']})
    size = do('ADD', do('MULTIPLY', do('POWER', r.outputs[0], 2.), .40), .26)
    dot = do('MULTIPLY', do('SUBTRACT', 1., do('DIVIDE', v.outputs['Distance'], size), clamp=True), 1.6, clamp=True)
    where = do('ADD', do('ADD', do('MULTIPLY', spot((42, -90, -38), (38, 46, 26)), 1.15), do('MULTIPLY', spot((0, -105, -24), (24, 44, 20)), .75)), do('MULTIPLY', step(z, .02, .05), .16))
    c = mix(do('MULTIPLY', do('MULTIPLY', dot, do('LESS_THAN', r.outputs[1], where)), do('ADD', do('MULTIPLY', r.outputs[2], .55), .45)), c, (.66, .45, .37, 1.), 'MULTIPLY')
    # the skin under the brows: a soft brown shape with a blunt start and a thin end
    def curve(j, lo, hi):
        q = t.nodes.new("ShaderNodeFloatCurve")
        q.inputs['Factor'].default_value = 1.
        t.links.new(do('DIVIDE', x, .1), q.inputs['Value'])
        p = q.mapping.curves[0].points
        rows = [(a / 100, (b_ - lo) / (hi - lo)) for a, b_ in zip(BROW_LINE[:, 0], BROW_LINE[:, j])]
        p[0].location, p[1].location = rows[0], rows[-1]
        for a in rows[1:-1]: p.new(*a)
        q.mapping.update()
        return do('ADD', do('MULTIPLY', q.outputs[0], (hi - lo) / 1000), lo / 1000)
    far = do('DIVIDE', do('ABSOLUTE', do('SUBTRACT', z, curve(1, 0, 50))), curve(2, 0, 10))
    long = do('MULTIPLY', step(x, .0185, .0235), do('SUBTRACT', 1., step(x, .078, .085)))
    front_ = do('LESS_THAN', y, -.03)
    c = mix(do('MULTIPLY', do('MULTIPLY', do('SUBTRACT', 1., step(far, .55, 1.25)), long), do('MULTIPLY', front_, .74)), c, BROW)
    # lids: a warm rim and a soft brown line where the lashes grow
    lid, up = at('lid'), at('upper')
    c = red(c, do('MULTIPLY', step(lid, 1.6, 3.6), do('ADD', do('MULTIPLY', up, .6), .4)), .90, (1., .67, .61))
    c = mix(do('MULTIPLY', step(lid, 3.6, 4.1), do('ADD', do('MULTIPLY', up, .35), .20)), c, '#94473c')
    c = mix(do('MULTIPLY', step(lid, 3.4, 4.6), at('duct')), c, '#b9524a')
    # lips: a soft border, the inside of the mouth is dark and wet
    lip = at('lip')
    red_ = do('MULTIPLY', step(lip, 2.2, 4.0), do('SUBTRACT', 1., do('MULTIPLY', at('corner'), .40)))
    c = mix(do('MULTIPLY', red_, .82), c, LIPS)
    c = mix(step(lip, 5.05, 5.9), c, '#9a3c39')
    c = mix(step(lip, 6.0, 8.0), c, '#541517')
    c = mix(step(at('hole'), 1.3, 3.), c, '#7c3a31')
    # the short hair colour under the hair
    cap = n.add('ShaderNodeTexImage', {'Vector': at('chart', 'Vector')}, image=scalp_image(), extension='EXTEND').outputs['Color']
    c = mix(do('MULTIPLY', cap, .92), c, hair.SCALP['boy'])
    t.links.new(c, b.inputs['Base Color'])
    rough = do('SUBTRACT', do('SUBTRACT', .47, do('MULTIPLY', red_, .15)), do('MULTIPLY', step(lip, 5., 5.8), .10))
    t.links.new(rough, b.inputs['Roughness'])
    pores = do('ADD', n.add('ShaderNodeTexNoise', {'Vector': rest, 'Scale': 1500., 'Detail': 2., 'Roughness': .6}).outputs[0], n.add('ShaderNodeTexNoise', {'Vector': rest, 'Scale': 260., 'Detail': 2.}).outputs[0])
    t.links.new(n.add('ShaderNodeBump', {'Height': pores, 'Strength': .14, 'Distance': .0006}).outputs[0], b.inputs['Normal'])
    return m


def scalp_image(size=1024):
    """Where the short hair colour lies, on the round chart of the head (crown in the middle)."""
    im = bpy.data.images.get('Boy scalp')
    if im: return im
    u, v = np.meshgrid((np.arange(size) + .5) / size, (np.arange(size) + .5) / size)
    a, b = (u - .5) * 4, (v - .5) * 4
    s, turn = np.hypot(a, b), np.abs(np.arctan2(a, -b))
    edge = np.interp(turn, *hair.LINE['boy']) + .010 * np.sin(turn * 41 + 1) * np.sin(turn * 17) - .018 * np.exp(-((turn - 1.2) / .28) ** 2)
    k = ease(edge - .034, edge - .085, s)
    im = bpy.data.images.new('Boy scalp', size, size, float_buffer=True, is_data=True)
    px = np.ones((size, size, 4), np.float32)
    px[..., :3] = k[..., None]
    im.pixels.foreach_set(px.ravel())
    im.pack()
    return im


BROW_LINE = A([(20.5, 34.6, 5.0), (27, 36.2, 5.6), (36, 37.6, 5.6), (46, 37.8, 5.2), (56, 36.2, 4.5), (67, 32.2, 3.3), (81, 24.4, 1.3)])  # x, z, half height


class Child:
    CONTROLS = {**{k: (0, 0, 1.) for k in POSES}, 'look_x': (0, -60, 60), 'look_z': (0, -60, 60), 'cross': (0, -5, 20)}
    OLD = ()  # names of controls that the film sets on other heads. Here they do nothing

    def __init__(self, name, mats, h=None):
        """h: the plain skull solid that the hair grows on and the rig measures. The face does not use it."""
        self.name, self.h, self.m = name, h, C.Mesh()
        m = self.m
        self.root = L.link(bpy.data.objects.new(name + '_head', None))
        self.root.empty_display_size = .05
        rest = m.surface(m.calm) / 1000
        skin = self.skin = mesh(name + '_skin', m.calm / 1000, m.faces, skin_material(name + ' skin'))
        put = lambda k, v: skin.data.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', np.asarray(v, np.float32))
        put('lip', m.value(lambda q, k, i, s: k if q == C.MOUTH else 0))
        put('corner', m.value(lambda q, k, i, s: max(0, 1 - abs(i - 5) / 2) if q == C.MOUTH else 0))
        put('lid', m.value(lambda q, k, i, s: k if q == C.EYE else 0))
        put('upper', m.value(lambda q, k, i, s: (1 if 1 <= i <= 8 else .5 if i in (0, 9) else 0) if q == C.EYE else 1))
        put('ear', m.value(lambda q, k, i, s: min(1, k / 2) if q == C.EAR else 0))
        put('duct', m.value(lambda q, k, i, s: 1 if q == C.EYE and i == 0 and k >= 3 else 0))
        put('hole', m.value(lambda q, k, i, s: k if q == C.NOSTRIL else 0))
        vec = lambda k, v: skin.data.attributes.new(k, 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', np.asarray(v, np.float32).ravel())
        vec('rest', rest)
        v = rest - A(0, .03, -.045)
        v = v / np.linalg.norm(v, axis=1, keepdims=True)
        s, turn = (math.pi / 2 - np.arcsin(v[:, 2])) / math.radians(154), np.arctan2(v[:, 0], -v[:, 1])
        vec('chart', np.stack([s * np.sin(turn) / 4 + .5, -s * np.cos(turn) / 4 + .5, 0 * s], -1))
        self.poses = {k: m.pose(k) for k in POSES}
        # halfway a lid must go round the eyeball and not straight through it
        a, b = C.POSES['oh']['eye'], C.POSES['shut']['eye']
        self.parts = [skin]
        moves = {k: (p - m.calm) / 1000 for k, p in self.poses.items()}
        around = {k: m.surface(m.calm)[m.id[(('g',) + k, 0 if (('g',) + k, 0) in m.id else 1)]] for k in m.calm_grid if (('g',) + k, 0) in m.id or (('g',) + k, 1) in m.id}
        def over(p, q):
            """What is missing halfway between two poses, so that the lids stay on the ball."""
            half = {k: tuple((A(p['eye'][k]) + A(q['eye'][k])) / 2) for k in ('inner', 'outer', 'up', 'low', 'fold_up', 'fold_low')}
            want = m.ring_places(dict(eye=dict(half, r_lid=(36.2, 36.), r_fold=(36.5, 36.2))), around)
            straight = [m.ring_places(dict(eye=w['eye']), around) for w in (p, q)]
            d = np.zeros((m.n, 3))
            for key_, place in want.items():
                if key_[1] == 1: continue
                move = place - (straight[0][key_] + straight[1][key_]) / 2
                for side in (1, -1): d[m.id[(key_, side)]] = move * A(side, 1, 1)
            return d / 1000
        moves['lid_way'] = over(C.POSES['oh'], C.POSES['shut'])
        self.moves = moves
        self.shape(skin, m.calm / 1000, moves)
        mod = skin.modifiers.new('Smooth', 'SUBSURF')
        mod.levels, mod.render_levels = 2, 3
        self._eyes(mats)
        self._teeth(mats)
        for o in self.parts: o.parent = self.root
        self._controls()

    def shape(self, ob, co, moves):
        ob.shape_key_add(name='Basis')
        for k, d in moves.items():
            key = ob.shape_key_add(name=k)
            key.data.foreach_set('co', (co + d).astype(np.float32).ravel())

    def dense(self, pose=None):
        """The smooth surface as Blender makes it: points and faces."""
        keys = self.skin.data.shape_keys.key_blocks
        for k in keys[1:]: k.value = float(k.name == pose)
        self.skin.modifiers['Smooth'].levels = 3
        bpy.context.view_layer.update()
        e = self.skin.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = e.to_mesh()
        p = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get('co', p)
        f = [tuple(q.vertices) for q in me.polygons] if pose is None else None
        e.to_mesh_clear()
        for k in keys[1:]: k.value = 0.
        self.skin.modifiers['Smooth'].levels = 2
        return p.reshape(-1, 3).astype(float), f

    def _eyes(self, mats):
        name, m = self.name, self.m
        self.eye, at = {}, C.EYE_AT / 1000
        for who, x in (('L', 1), ('R', -1)):
            e = eyes.ball(f'{name}_eye_{who}', C.BALL / 1000, EYE, mats)
            e.location = at * A(x, 1, 1)
            person.no_window(e.children[0])
            self.eye[who] = e
            self.parts.append(e)
        # lashes grow on the lid edge and follow it in every pose
        rng = np.random.default_rng(5)
        n, k = 40, 6
        u = np.sort(rng.uniform(1.2, 8.8, n))
        long = (1.4 + 1.7 * ease(2, 7, u)) * rng.uniform(.75, 1.1, n) / 1000
        fan = (u - 4.2) / 4.6 + rng.normal(0, .10, n)
        t = np.linspace(0, 1, k)
        ring = lambda S, loop, side: np.array([S[m.id[((C.EYE, loop, i % 16), side)]] for i in range(-2, 13)])
        def along(R):  # a smooth line through the points of the loop
            i = u.astype(int); w = (u - i)[:, None]; q = [R[i + 2 + d] for d in (-1, 0, 1, 2)]
            return .5 * (2 * q[1] + (q[2] - q[0]) * w + (2 * q[0] - 5 * q[1] + 4 * q[2] - q[3]) * w ** 2 + (3 * q[1] - q[0] - 3 * q[2] + q[3]) * w ** 3)
        def lashes(P):
            S, out = m.surface(P) / 1000, []
            for side in (1, -1):
                f = A(side, 1, 1)
                edge, plate = along(ring(S, 4, side)) * f, along(ring(S, 3, side)) * f
                o = L.unit(edge - at)
                down = L.unit(edge - plate)
                lead = L.unit(o + down * .45 + A(1., 0, 0) * fan[:, None])
                curl = L.unit(A(0, 0, 1.) * 1. + o * .3)
                p = edge[:, None] + lead[:, None] * long[:, None, None] * t[None, :, None] + curl[:, None] * (t[None, :, None] ** 1.9) * long[:, None, None] * .75
                q, faces = eyes.strands_mesh(p, .00012 * (1 - t) ** .7 + .00002)
                out.append(q * f)
            return np.concatenate(out), faces
        co, f = lashes(m.calm)
        ob = mesh(name + '_lashes', co, np.concatenate([f, f + len(co) // 2]).tolist(), L.material(name + ' lash', hexa('#6a3a30'), .55)[0])
        self.shape(ob, co, {k_: lashes(m.calm + d * 1000)[0] - co for k_, d in self.moves.items()})
        self.parts.append(ob)
        # brows: many short hairs that lie on the skin and move with it
        from mathutils.bvhtree import BVHTree
        P, F = self.dense()
        tree = BVHTree.FromPolygons(P.tolist(), F)
        n, k = 3000, 6
        q = rng.beta(1.0, 1.1, n)
        way = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(BROW_LINE[:, :2], axis=0).T))])
        way /= way[-1]
        line = lambda s, j: np.interp(s, way, BROW_LINE[:, j])
        off = np.clip(rng.normal(0, .46, n), -1.0, 1.0)
        t = np.linspace(0, 1, k)
        long = rng.uniform(5., 8., n) * (1 - .30 * ease(.75, 1, q))
        turn = np.radians(np.interp(q, [0, .10, .30, .7, 1], [34, 20, 8, 1, -3]) - off * 12 + rng.normal(0, 4, n))
        slope = np.arctan2(line(q + .02, 1) - line(q - .02, 1), line(q + .02, 0) - line(q - .02, 0))
        ang = turn[:, None] * (1 - .6 * t) + slope[:, None]
        st = long[:, None] / (k - 1)
        X = line(q, 0)[:, None] + np.cumsum(np.cos(ang) * st, 1) - np.cos(ang[:, :1]) * st - 2.
        Z = (line(q, 1) + off * line(q, 2))[:, None] + np.cumsum(np.sin(ang) * st, 1) - np.sin(ang[:, :1]) * st
        X = np.maximum(X, 15.)
        hit = [tree.ray_cast((x / 1000, -.2, z / 1000), (0, 1, 0)) for x, z in zip(X.ravel(), Z.ravel())]
        Y = A([h_[0][1] if h_[0] else 0. for h_ in hit]).reshape(X.shape)
        lift = (.0008 * np.sin(math.pi * np.minimum(t * .8 + .1, 1)) * rng.uniform(.4, 1.2, n)[:, None] - .0003)
        pts = np.stack([X / 1000, Y - lift, Z / 1000], -1)
        p, f = eyes.strands_mesh(pts, .00017 * (1 - t * .8))
        co = np.concatenate([p, p * A(-1, 1, 1)])
        ob = mesh(name + '_brows', co, np.concatenate([f, f + len(p)]).tolist(), L.material(name + ' brow', hexa(BROW), .55, Specular_IOR_Level=.3)[0])
        from mathutils.kdtree import KDTree
        kd = KDTree(len(P))
        for i, v in enumerate(P): kd.insert(v, i)
        kd.balance()
        idx, w = np.empty((2 * n, 4), int), np.empty((2 * n, 4))
        for j, v in enumerate(np.concatenate([pts[:, 2], pts[:, 2] * A(-1, 1, 1)])):
            near = kd.find_n(v, 4)
            idx[j], w[j] = [a[1] for a in near], [1 / (a[2] + 1e-4) for a in near]
        w /= w.sum(1, keepdims=True)
        rep = lambda a: np.repeat(a, k * 3, 0)
        self.shape(ob, co, {pose: rep(((self.dense(pose)[0] - P)[idx] * w[..., None]).sum(1)) for pose in POSES})
        self.parts.append(ob)

    def _teeth(self, mats):
        co, faces, mat, jaw, n = [], [], [], [], 0
        for q, kind, j in C.teeth_parts():
            a, b = q.shape[:2]
            i = np.arange(a * b).reshape(a, b) + n
            f = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4).tolist() + [i[0][::-1].tolist(), i[-1].tolist()]
            co.append(q.reshape(-1, 3)); faces += f; mat += [('tooth', 'gum', 'tongue').index(kind)] * len(f); jaw += [j] * (a * b); n += a * b
        co, jaw = np.concatenate(co), np.array(jaw)[:, None]
        ob = mesh(self.name + '_teeth', co / 1000, faces, mats['tooth'])
        ob.data.materials.append(mats['gum']); ob.data.materials.append(mats['tongue'])
        ob.data.polygons.foreach_set('material_index', np.array(mat[:len(ob.data.polygons)]))
        self.shape(ob, co / 1000, {k: C.jaw_move(co, p['jaw']) * jaw / 1000 for k, p in C.POSES.items()})
        self.parts.append(ob)

    def _controls(self):
        r = self.root
        for k, (v, a, b) in self.CONTROLS.items():
            r[k] = float(v)
            r.id_properties_ui(k).update(min=a, max=b, soft_min=a, soft_max=b, description='Whole face pose' if k in POSES else 'Eyes')
        r.update_tag()
        bpy.context.view_layer.update()
        for ob in self.parts:
            if ob.type == 'MESH' and ob.data.shape_keys:
                for key in ob.data.shape_keys.key_blocks[1:]:
                    if key.name == 'lid_way':  # the lids are halfway shut
                        text, used = '4*(shut+smile+onset+laugh)*max(0,1-shut-smile-onset-laugh)', ['shut', 'smile', 'onset', 'laugh']
                    else: text, used = key.name, [key.name]
                    self.drive(key, 'value', text, used)
        for w, e in self.eye.items():
            self.drive(e, 'rotation_euler', 'look_z*-.0174533', ['look_z'], 0)
            self.drive(e, 'rotation_euler', f"(look_x{'-' if w == 'L' else '+'}cross)*.0174533", ['look_x', 'cross'], 2)

    drive = person.Person.drive

    def set(self, **kw):
        for k, v in kw.items(): self.root[k] = float(v)
        self.root.update_tag()

    def whole(self, shot, kw):
        """The film sets this face with whole poses over time (timing.py). Of the old face numbers only the eye direction is used."""
        import timing
        from play import key
        from moves import SHOTS
        a, b = SHOTS[shot]
        for k in POSES: key(self.root, f'["{k}"]', shot, [(f, timing.at(f)[k]) for f in range(a, b + 1)] if shot in (3, 6) else [(a, 1. if k == 'oh' and shot == 4 else 0.)])
        for k in ('look_x', 'look_z', 'cross'):
            v = kw.get(k, 0.)
            key(self.root, f'["{k}"]', shot, v if isinstance(v, list) else [(a, v)])


def in_film(mats):
    """The head for the film. The hair still grows on the plain old skull (it is only counted with, never shown), and the rig takes the height of the chin from it."""
    import cast
    from head import Head
    h = Head('boy', cast.PEOPLE['boy']).build()
    h.d = {**h.d, 'grow': 1.055}
    return Child('boy', mats, h)
