"""One finished head in the scene: skin with paint and controls, eyes, lashes, brows, teeth, tongue. Controls are plain numbers on the head object."""
import math
import bpy
import numpy as np
import look as L
import head as H
import eyes
from head import A, ease, bump, unit, mesh, rad

hexa = lambda c: A(L.linear(c))


# ---------- skin ----------
def skin_material(name, freckles=0., line='#3a1f1b'):
    m, n, b = L.material(name, rough=.46, Specular_IOR_Level=.42, Subsurface_Weight=.24, Subsurface_Radius=(.0050, .0038, .0034), Subsurface_Scale=1., Coat_Weight=.0)
    t = n.tree
    col = n.add('ShaderNodeAttribute', attribute_name='col').outputs['Color']
    t.links.new(n.add('ShaderNodeAttribute', attribute_name='rough').outputs['Fac'], b.inputs['Roughness'])
    pos = n.add('ShaderNodeAttribute', attribute_name='rest').outputs['Vector']
    pores = n.add('ShaderNodeTexNoise', {'Vector': pos, 'Scale': 1500., 'Detail': 2., 'Roughness': .6}).outputs[0]
    soft = n.add('ShaderNodeTexNoise', {'Vector': pos, 'Scale': 260., 'Detail': 2.}).outputs[0]
    h = n.add('ShaderNodeMath', {0: pores, 1: soft}, operation='ADD').outputs[0]
    # living skin is never one flat colour: soft blood patches, and for the Boy small brown freckles
    patch = n.add('ShaderNodeTexNoise', {'Vector': pos, 'Scale': 75., 'Detail': 3.}).outputs[0]
    k = n.add('ShaderNodeMapRange', {'Value': patch, 'From Min': .38, 'From Max': .66, 'To Min': 0., 'To Max': .55}).outputs[0]
    mix = lambda f, a, c, how='MULTIPLY': n.add('ShaderNodeMix', {0: f, 6: a, 7: c}, data_type='RGBA', blend_type=how).outputs[2]
    col = mix(k, col, (1., .86, .84, 1.))
    if freckles:
        v = n.add('ShaderNodeTexVoronoi', {'Vector': pos, 'Scale': 330., 'Randomness': 1.})
        r = n.add('ShaderNodeSeparateColor', {'Color': v.outputs['Color']})
        do = lambda op, a, c, **kw: n.add('ShaderNodeMath', {0: a, 1: c}, operation=op, **kw).outputs[0]
        size = do('ADD', do('MULTIPLY', do('POWER', r.outputs[0], 2.), .44), .32)
        dot = do('SUBTRACT', 1., do('DIVIDE', v.outputs['Distance'], size), use_clamp=True)
        dot = do('MULTIPLY', do('MULTIPLY', dot, 1.5, use_clamp=True), do('ADD', do('MULTIPLY', r.outputs[2], .7), .3))
        here = do('LESS_THAN', r.outputs[1], n.add('ShaderNodeAttribute', attribute_name='freckle').outputs['Fac'])
        col = mix(do('MULTIPLY', do('MULTIPLY', dot, here), freckles, use_clamp=True), col, (.72, .53, .45, 1.))
    # where the lids meet: a dark line of lashes that shows only while the eyes are laughing shut
    shut = n.add('ShaderNodeValue', name='Shut').outputs[0]
    shut.default_value = 0.
    col = mix(n.add('ShaderNodeMath', {0: n.add('ShaderNodeAttribute', attribute_name='shut').outputs['Fac'], 1: shut}, operation='MULTIPLY').outputs[0], col, (*hexa(line), 1.), 'MIX')
    t.links.new(col, b.inputs['Base Color'])
    t.links.new(n.add('ShaderNodeBump', {'Height': h, 'Strength': .16, 'Distance': .0006}).outputs[0], b.inputs['Normal'])
    return m


def paint(h, look):
    """Skin colour by anatomy, on both sides alike: warm cheeks, nose, ears and lids, lips from the lip loops, a beard shadow, freckles."""
    d, p, base = h.d, h.co, hexa(look['skin'])
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    front = ease(-.02, -.06, y)
    c = np.repeat(base[None], len(p), 0)
    red = lambda w, k: c * (1 - (1 - A(k)) * np.clip(w, 0, 1)[:, None])
    ch = A(d['cheek'][0])
    c = red(np.exp(-((x - ch[0]) / .030) ** 2 - ((z - ch[2]) / .026) ** 2) * front * look.get('cheeks', .8), (1.0, .66, .62))
    tip = A(d['nose_tip'][0])
    c = red(np.exp(-((p - tip) ** 2).sum(1) / (.024 ** 2)) * look.get('nose', .8), (1.0, .60, .55))
    hole = A(d['nostril'][0])
    c = red(np.exp(-(((np.stack([x, y, z], -1) - hole) / (A(d['nostril'][1]) * 1.25)) ** 2).sum(1)), (.30, .16, .16))  # it is dark inside the nose
    c = red(np.exp(-(x / .05) ** 2 - ((z - .075) / .05) ** 2) * front * .35, (1.0, .88, .84))
    c = red(np.exp(-(x / .022) ** 2 - ((z - d['chin'][0][2]) / .016) ** 2) * front * .5, (1.0, .74, .70))
    for who in 'LR':
        i = h.tag['ear_' + who]
        c[i] = c[i] * A(1.0, .84, .80)
        i = h.tag['eye_' + who]
        half = h.U // 2
        lid = np.exp(-(h.lid_gap / .0115) ** 2) * ease(h.K, h.K * .55, np.arange(h.K)[:, None])
        lid[:, half:] *= .8
        c[i] = c[i] * (1 - (1 - A(look.get('lids', (1., .92, .905)))) * lid[..., None])
        edge = np.exp(-(h.lid_gap / look.get('liner_wide', .0017)) ** 2) * look.get('liner', .5)  # the roots of the lashes make a soft dark line
        edge[:, half:] *= .30
        c[i] = c[i] * (1 - edge[..., None]) + hexa(look.get('line', '#3a1f1b')) * edge[..., None]
    for x0, s in (('ear', .016),):
        e = np.linalg.norm(np.stack([y - d['ear']['at'][0], z - d['ear']['at'][1]], -1), axis=1)
        c = red(ease(d['ear']['size'] * .60, d['ear']['size'] * .30, e) * (x > d['face'][1][0] * .8), (1.0, .88, .85))
        c = red(ease(d['ear']['size'] * .32, d['ear']['size'] * .06, e) * (x > d['face'][1][0] * .8) * .6, (.86, .60, .56))  # the bowl is a little darker
    # the skin under the brows is a little darker
    b = d['brows']
    q = np.clip((x - b['in'][0]) / (b['out'][0] - b['in'][0]), -.2, 1.2)
    mid = np.polyval(np.polyfit([b[k][0] for k in ('in', 'top', 'out')], [b[k][1] for k in ('in', 'top', 'out')], 2), x)
    w = ease(1.45, .45, np.abs(z - mid) / (look['brow']['high'] * (1 - .5 * ease(.6, 1.1, q)))) * ease(-.06, look['brow'].get('start', .05), q) * ease(1.08, .85, q) * front * look['brow'].get('paint', .50)
    c = c * (1 - w[:, None]) + hexa(look['brow']['color']) * w[:, None]
    # lips
    lips, i = hexa(look['lips']), h.tag['mouth']
    t = h.lip_t[:, None] * np.ones(h.MU)
    w = ease(1.18, .70, t) * (t >= 0)
    w = w * (1 - .55 * ease(.80, 1., np.abs(h.mouth_w)))
    c[i] = c[i] * (1 - w[..., None]) + lips * w[..., None]
    inside = t < 0
    deep = ease(0, -4, t)[..., None]
    c[i] = np.where(inside[..., None], hexa('#94403f') * (1 - deep) + hexa('#551b1e') * deep, c[i])
    if 'beard' in look:
        b = beard_mask(h)
        c = c * (1 - b[:, None] * (1 - hexa(look['beard']) / np.maximum(base, .01) * 1.0) * look.get('beard_paint', .62))
    import hair
    if h.name in hair.LINE:
        k = hair.cap(h.name, h)[:, None] * .92
        for q in ('ear_L', 'ear_R'): k[h.tag[q]] = 0.  # no scalp paint on the ears
        c = c * (1 - k) + hexa(hair.SCALP[h.name]) * k
    # shine
    r = np.full(len(p), look.get('rough', .47))
    r = r - .07 * np.exp(-((p - tip) ** 2).sum(1) / (.020 ** 2)) + .06 * ease(.02, -.02, z) * ease(.03, .06, x)
    r[i] = np.where(inside, .22, r[i] * (1 - w) + look.get('lip_rough', .30) * w)
    return c, r


def beard_mask(h):
    """Where the beard grows: jaw, chin, over the lip, up to the ears in a narrow strip."""
    d, p = h.d, h.co
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    m = d['mouth']
    chin = d['chin'][0][2]
    edge = np.interp(x, [0, .016, .030, .044, .060, .080, .100, .115], [m['z'] - .036, m['z'] - .037, m['z'] - .030, m['z'] - .012, m['z'] - .002, m['z'] + .010, m['z'] + .042, m['z'] + .085])
    low = ease(edge + .016, edge - .026, z) * ease(.034, .012, y)
    under = chin - d['chin'][1][2] - .006 + .70 * np.maximum(y + .066, 0)  # the lower side of the jaw, from the chin back to the ear
    low *= ease(under - .014, under + .008, z)
    c = m['half']
    lip = ease(c + .013, c + .005, x) * ease(m['z'] + .0045, m['z'] + .0075, z) * ease(m['z'] + .0310, m['z'] + .0180, z + .16 * x) * ease(-.05, -.07, y) * (.78 + .22 * ease(.004, .016, x))
    side = np.exp(-((x - c - .0085) / .0090) ** 2) * ease(m['z'] + .013, m['z'] + .004, z) * ease(m['z'] - .040, m['z'] - .024, z) * ease(-.05, -.07, y)
    b = np.maximum(np.maximum(low, lip), side)
    i = h.tag['mouth']
    t = h.lip_t[:, None] * np.ones(h.MU)
    b[i] *= (t > 1.05)
    soul = np.exp(-(x / .0135) ** 4 - ((z - (m['z'] - m['lower'] - .0135)) / .0100) ** 4) * ease(-.05, -.07, y)
    b = np.maximum(b, soul * .9)
    for q in ('ear_L', 'ear_R'): b[h.tag[q]] = 0
    b[i] *= (t > 1.05)
    return np.clip(b, 0, 1)


# ---------- teeth ----------
def teeth(h, mats):
    """Two rows of rounded teeth on a bow behind the lips, gums and a tongue. Returns (points, faces, material index, follows the jaw)."""
    m = h.d['mouth']
    w = m['half'] * m.get('teeth_wide', .98)
    y0 = float(h.front(A([0.]), A([m['z']]))[0]) + m.get('full', .004) * .9 + m.get('teeth_back', .0022)
    parts = []
    c = m['half']  # the bow keeps its curve when the teeth are wider than the lips
    bow = lambda x: y0 + (np.abs(x) / c) ** 2.0 * c * m.get('teeth_bow', .60)
    for row, (top, bottom, jaw) in enumerate(((m['z'] + .014, m['z'] - m['upper'] * m.get('teeth_down', .30), 0.), (m['z'] - m['lower'] * 1.05 + m.get('low_top', -.0022), m['z'] - .022, 1.))):
        sizes = [.0098, .0078, .0082, .0074, .0076, .0080] if row == 0 else [.0064, .0066, .0076, .0074, .0078, .0080]
        k = (w if row == 0 else min(w, c * m.get('low_wide', 1.05))) / sum(sizes) * 1.02
        x = 0.
        for j, s in enumerate(sizes):
            s = s * k
            for side in (1, -1):
                cx = side * (x + s / 2)
                ang = math.atan2(float(bow(A([cx + .001])) - bow(A([cx - .001])))[()] if False else float((bow(A([cx + .001])) - bow(A([cx - .001])))[0]), .002)
                u, v = np.meshgrid(np.linspace(0, 2 * math.pi, 20, endpoint=False), np.linspace(0, 1, 12))
                pw = lambda q: np.sign(q) * np.abs(q) ** .42
                cut = ease(0, .16, v) if row == 0 else ease(1, .84, v)
                rx, ry = s * .5 / math.cos(ang) * (1.02 + .03 * cut), (.0030 + .0005 * j) * (.55 + .45 * cut)
                lx, ly = rx * pw(np.cos(u)), ry * pw(np.sin(u))
                short = (.0008 if j == 1 else 0) + (.0004 if j > 2 else 0) + m.get('teeth_arc', 0.) * (cx / w) ** 2 * (1. if row == 0 else -1.2)  # the row follows the bow of the lips
                zz = bottom + short + (top - bottom - short) * v if row == 0 else bottom + (top - short * .5 - bottom) * v
                X, Y = cx + lx * math.cos(ang) - ly * math.sin(ang), float(bow(A([cx]))[0]) + .0030 + m.get('low_back', .0025) * row + lx * math.sin(ang) + ly * math.cos(ang)
                parts.append((np.stack([X, Y, zz], -1), 0, jaw))
            x += s
        # gum
        u, v = np.meshgrid(np.linspace(0, 2 * math.pi, 14, endpoint=False), np.linspace(-1, 1, 40))
        gx = v * (w if row == 0 else min(w, c * m.get('low_wide', 1.05))) * (1.04 if row == 0 else .96)
        zc = (top - .0015) if row == 0 else (bottom + .0025)
        parts.append((np.stack([gx, bow(gx) + .0040 + (m.get('low_back', .0025) if row else 0) + .0042 * np.cos(u), zc + (.0050 if row == 0 else -.0050) + .0066 * np.sin(u)], -1), 1, jaw))
    u, v = np.meshgrid(np.linspace(0, 2 * math.pi, 28, endpoint=False), np.linspace(0, 1, 24))
    r = np.sin(math.pi * np.clip(v * .92 + .04, 0, 1)) ** .55
    tw = w * .66
    ty = y0 + .0075 + v * .042
    parts.append((np.stack([tw * r * np.cos(u), ty, m['z'] - .0145 + .0078 * r * np.sin(u) * np.where(np.sin(u) > 0, 1 - .22 * bump(np.cos(u), 0, .22), 1) + .006 * v], -1), 2, 1.))
    co, faces, mat, jaw, n = [], [], [], [], 0
    for q, k, j in parts:
        a, b = q.shape[:2]
        i = np.arange(a * b).reshape(a, b) + n
        f = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4).tolist() + [i[0][::-1].tolist(), i[-1].tolist()]
        co.append(q.reshape(-1, 3)); faces += f; mat += [k] * len(f); jaw += [j] * (a * b); n += a * b
    return np.concatenate(co), faces, mat, np.array(jaw)


def materials():
    m = eyes.materials()
    m['tooth'] = L.material('Teeth', hexa('#ebdbce'), .24, Emission_Color=(1., .93, .86, 1.), Emission_Strength=.015, Subsurface_Weight=.25, Subsurface_Radius=(.003, .002, .0015), Specular_IOR_Level=.5)[0]
    m['gum'] = L.material('Gum', hexa('#8e3f42'), .34, Emission_Color=(.40, .07, .06, 1.), Emission_Strength=.10, Subsurface_Weight=.3, Subsurface_Radius=(.004, .0015, .001))[0]
    m['tongue'] = L.material('Tongue', hexa('#9a4346'), .38, Emission_Color=(.45, .09, .08, 1.), Emission_Strength=.14, Subsurface_Weight=.3, Subsurface_Radius=(.005, .002, .0015))[0]
    return m


def no_window(film):
    """The big window lamps do not mirror in the eyes, only the small spark lamp by the camera does."""
    c = bpy.data.collections.get('Eyes without windows') or bpy.data.collections.new('Eyes without windows')
    c.objects.link(film)
    c.collection_objects[-1].light_linking.link_state = 'EXCLUDE'
    only = bpy.data.collections.get('Eyes only') or bpy.data.collections.new('Eyes only')
    only.objects.link(film)
    for o in bpy.data.objects:
        if (o.type == 'LIGHT' and not o.name.startswith('Box')) or o.name == 'window': o.light_linking.receiver_collection = only if o.name.startswith('Eye spark') else c


class Person:
    """Everything of one head. root is an empty in head space, all parts hang on it."""

    def __init__(self, name, design, look, mats):
        self.name, self.look = name, look
        h = self.h = H.Head(name, design).build()
        self.root = L.link(bpy.data.objects.new(name + '_head', None))
        self.root.empty_display_size = .05
        skin = self.skin = mesh(name + '_skin', h.co, h.faces, skin_material(name + ' skin', look.get('freckles', 0.), look.get('line', '#3a1f1b')))
        col, rough = paint(h, look)
        eyes.paint(skin, col)
        x, y, z = np.abs(h.co[:, 0]), h.co[:, 1], h.co[:, 2]
        freckle = (3.0 * np.exp(-(x / .086) ** 2 - ((z + .036) / .038) ** 2) + .07 * ease(-.10, .03, z)) * (1 - .50 * np.exp(-(x / .017) ** 2)) * ease(-.02, -.06, y) * ease(-.100, -.076, z)
        shut = np.zeros(len(h.co))
        for who in 'LR':
            v = np.exp(-(h.lid_gap / .0034) ** 4)
            v[:, h.U // 2:] *= .55
            shut[h.tag['eye_' + who]] = v
        for key, v in (('rough', rough), ('freckle', freckle), ('shut', shut)):
            skin.data.attributes.new(key, 'FLOAT', 'POINT').data.foreach_set('value', v.astype(np.float32))
        skin.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', h.co.astype(np.float32).ravel())
        flat = h.chart(h.co) / 4 + .5
        uv = skin.data.uv_layers.new(name='UVMap')
        idx = np.empty(len(skin.data.loops), int)
        skin.data.loops.foreach_get('vertex_index', idx)
        uv.uv.foreach_set('vector', flat[idx].astype(np.float32).ravel())
        self.moves = h.keys()
        self.parts = [skin]
        self.shape(skin, h.co, self.moves)
        self._eyes(mats)
        self._mouth(mats)
        for o in self.parts:
            o.parent = self.root
        self._controls()

    def shape(self, ob, co, moves):
        ob.shape_key_add(name='Basis')
        for k, d in moves.items():
            if np.abs(d).max() > 1e-6:
                key = ob.shape_key_add(name=k)
                key.slider_min, key.slider_max = -1, 2
                key.data.foreach_set('co', (co + d).astype(np.float32).ravel())

    def _eyes(self, mats):
        h, look, name = self.h, self.look, self.name
        self.eye = {}
        for who, x in (('L', 1), ('R', -1)):
            e = eyes.ball(f'{name}_eye_{who}', h.ball, look['eye'], mats)
            e.location = h.E * A(x, 1, 1)
            no_window(e.children[0])
            self.eye[who] = e
            self.parts.append(e)
        # lashes, following every lid control
        at, r = eyes.lashes(h, look['lash'])
        rest = h.co[h.tag['eye_L']]
        flip = A(-1, 1, 1)
        def full(moves=None):
            out = []
            for who in 'LR':
                ring = h.co[h.tag['eye_' + who]] + (moves[h.tag['eye_' + who]] if moves is not None else 0)
                p, f = eyes.strands_mesh(at(ring * (flip if who == 'R' else 1)), r)
                out.append(p * (flip if who == 'R' else 1))
            return np.concatenate(out), f
        co, f = full()
        n = len(co) // 2
        ob = mesh(name + '_lashes', co, np.concatenate([f, f + n]).tolist(), mats['lash'])
        self.shape(ob, co, {k: full(d)[0] - co for k, d in self.moves.items() if k.startswith(('up_', 'low_', 'happy'))})
        self.parts.append(ob)
        # brows, following the skin under them
        pts, r = eyes.brow_hairs(h, look['brow'])
        p, f = eyes.strands_mesh(pts, r)
        co = np.concatenate([p, p * flip])
        ob = mesh(name + '_brows', co, np.concatenate([f, f + len(p)]).tolist(), L.material(name + ' brow', hexa(look['brow']['color']), .55, Specular_IOR_Level=.3)[0])
        roots = np.repeat(pts[:, 2], pts.shape[1] * 3, 0)
        roots = np.concatenate([roots, roots * flip])
        i, w = self.follow(roots)
        self.shape(ob, co, {k: (d[i] * w[..., None]).sum(1) for k, d in self.moves.items() if k.startswith(('brow', 'smile', 'cheek'))})
        self.parts.append(ob)
        if 'beard' in look:
            import hair
            pts, near, w = hair.beard(h, beard_mask(h))
            p, f = eyes.strands_mesh(pts, .00010)
            ob = mesh(name + '_beard', p, f.tolist(), L.material(name + ' beard', hexa(look['beard_hair']), .50, Specular_IOR_Level=.35)[0])
            k = pts.shape[1] * 3
            i, w = np.repeat(near, k, 0), np.repeat(w, k, 0)[..., None]
            self.shape(ob, p, {key: (d[i] * w).sum(1) for key, d in self.moves.items() if not key.startswith(('up_', 'low_', 'happy', 'brow'))})
            self.parts.append(ob)

    def follow(self, p, k=6):
        """The skin points next to given places, with weights."""
        from mathutils.kdtree import KDTree
        t = KDTree(len(self.h.co))
        for i, v in enumerate(self.h.co):
            t.insert(v, i)
        t.balance()
        u, back = np.unique(np.round(p, 6), axis=0, return_inverse=True)
        idx, w = np.empty((len(u), k), int), np.empty((len(u), k))
        for j, v in enumerate(u):
            near = t.find_n(v, k)
            idx[j], w[j] = [q[1] for q in near], [1 / (q[2] + 1e-4) for q in near]
        w /= w.sum(1, keepdims=True)
        back = back.ravel()
        return idx[back], w[back]

    def _mouth(self, mats):
        h = self.h
        co, faces, mat, jaw = teeth(h, mats)
        ob = mesh(self.name + '_teeth', co, faces, mats['tooth'])
        ob.data.materials.append(mats['gum'])
        ob.data.materials.append(mats['tongue'])
        ob.data.polygons.foreach_set('material_index', np.array(mat[:len(ob.data.polygons)]))
        q = co - h.hinge
        def turn(share):
            t = rad(h.d.get('jaw_open', 24)) * share * jaw
            return np.stack([0 * t, q[:, 1] * (np.cos(t) - 1) - q[:, 2] * np.sin(t), q[:, 2] * (np.cos(t) - 1) + q[:, 1] * np.sin(t)], -1)
        side = np.abs(co[:, 0]) / h.d['mouth']['half']
        c = h.d['mouth']['half']
        deep = lambda x: (np.abs(x) / c) ** 2 * c * h.d['mouth'].get('teeth_bow', .60)
        bite = np.stack([co[:, 0] * .30, (deep(co[:, 0] * 1.30) - deep(co[:, 0])) * .55 - .0010, -.0056 + .0125 * side ** 2], -1) * (1 - jaw)[:, None]  # in a laugh the upper row is wide and follows the curve of the lip
        self.shape(ob, co, dict(jaw_half=turn(.5), jaw=turn(1.), bite=bite))
        self.parts.append(ob)

    # ---------- the control panel ----------
    CONTROLS = dict(jaw=(0, 0, 1.3), bite=(0, -.5, 1.4), smile_L=(0, -.5, 1.4), smile_R=(0, -.5, 1.4), frown_L=(0, -.5, 1.4), frown_R=(0, -.5, 1.4), wide_L=(0, -.5, 1.4), wide_R=(0, -.5, 1.4), narrow=(0, -.4, 1.4), square_L=(0, -.4, 1.4), square_R=(0, -.4, 1.4),
                    lip_up=(0, -.6, 1.4), lip_down=(0, -.6, 1.4), lip_in=(0, 0, 1.4), cheek=(0, 0, 1.4), brow_in_L=(0, -.8, 1.4), brow_in_R=(0, -.8, 1.4), brow_up_L=(0, -.8, 1.4), brow_up_R=(0, -.8, 1.4),
                    brow_out_L=(0, -.8, 1.4), brow_out_R=(0, -.8, 1.4), brow_down_L=(0, 0, 1.4), brow_down_R=(0, 0, 1.4),
                    lid_L=(0, -1, 1), lid_R=(0, -1, 1), low_L=(0, -1, 1), low_R=(0, -1, 1), happy_L=(0, 0, 1), happy_R=(0, 0, 1), cross=(0, -5, 20), look_x=(0, -60, 60), look_z=(0, -60, 60))

    def _controls(self):
        """One number per control on the root. Drivers with plain arithmetic pass them on, so no script has to run in the file."""
        r = self.root
        for k, (v, a, b) in self.CONTROLS.items():
            r[k] = float(v)
            r.id_properties_ui(k).update(min=a, max=b, soft_min=a, soft_max=b, description='Face control')
        r.update_tag()
        bpy.context.view_layer.update()  # a driver must find these numbers the first time it runs
        hat = lambda v, a, b, c: f'max(0,min(({v}-{a})/{b - a},({c}-{v})/{c - b}))'
        rule = dict(jaw_half='max(0,min(jaw/.5,(1-jaw)/.5))', jaw='max(0,(jaw-.5)/.5)')
        for w in 'LR':
            o = f'(1-min(happy_{w}*2,1))'
            u, l, g = f'lid_{w}', f'low_{w}', f'happy_{w}'
            rule |= {f'up_wide_{w}': f'max(0,-{u})*{o}', f'up_25_{w}': f'{hat(u, 0, .25, .5)}*{o}', f'up_50_{w}': f'{hat(u, .25, .5, .75)}*{o}', f'up_75_{w}': f'{hat(u, .5, .75, 1.)}*{o}', f'up_100_{w}': f'max(0,({u}-.75)/.25)*{o}',
                     f'low_down_{w}': f'max(0,-{l})*{o}', f'low_50_{w}': f'{hat(l, 0, .5, 1.)}*{o}', f'low_100_{w}': f'max(0,({l}-.5)/.5)*{o}',
                     f'happy_50_{w}': f'max(0,min({g}/.5,(1-{g})/.5))', f'happy_100_{w}': f'max(0,({g}-.5)/.5)'}
        for ob in self.parts:
            if ob.type == 'MESH' and ob.data.shape_keys:
                for key in ob.data.shape_keys.key_blocks[1:]:
                    text = rule.get(key.name, key.name)
                    used = [c for c in self.CONTROLS if c in text.replace('(', ' ').replace(')', ' ').replace('*', ' ').replace('-', ' ').replace(',', ' ').replace('/', ' ').split()]
                    self.drive(key, 'value', text, used)
        for w, e in self.eye.items():
            turn = self.h.d['eye'].get('turn', 6) * 0
            self.drive(e, 'rotation_euler', 'look_z*-.0174533', ['look_z'], 0)
            self.drive(e, 'rotation_euler', f"(look_x{'-' if w == 'L' else '+'}cross)*.0174533", ['look_x', 'cross'], 2)

    def drive(self, owner, path, text, used, index=-1):
        f = owner.driver_add(path, index) if index >= 0 else owner.driver_add(path)
        d = f.driver
        d.type = 'SCRIPTED'
        for u in used:
            v = d.variables.new()
            v.name = u
            v.targets[0].id = self.root
            v.targets[0].data_path = f'["{u}"]'
        d.expression = text

    def set(self, **kw):
        """Set controls by name. A name without side sets both sides."""
        for k, v in kw.items():
            for n in ([k] if k in self.CONTROLS else [k + '_L', k + '_R']):
                self.root[n] = float(v)
        self.root.update_tag()
