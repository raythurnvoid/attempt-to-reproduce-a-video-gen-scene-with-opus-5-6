"""The young penguin: one body of a few masses, a dark coat with a white face and bib drawn by our own border, short down on the skin, two flippers, feet, beak and eyes.
Bird space: middle of the feet is 0, face to -Y, z up, metres. Bones: hips, belly, chest, neck, head, flip_a/b/c for each side, jaw."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree
import look as L
import person
from head import A, bump, ease, egg, join, limb, rad, unit
from solid import joins, mesh, points, rope, surface

hexa = lambda c: A(L.linear(c))
HEAD = A(0, -.012, .722)
EYE = A(.0470, -.0790, .741)
BALL = .0170
ROOT = A(0, -.098, .708)  # where the beak starts
SHOULDER = A(.112, .012, .572)
LONG = .43
DARK, PALE, WARM = hexa('#29282e'), hexa('#fffdfb'), hexa('#f1e4df')


def torso(p):
    f = joins(.10, egg(p, (0, .012, .262), (.172, .158, .245)), egg(p, (0, .010, .465), (.143, .126, .182)))
    f = join(f, limb(p, (0, .004, .56), (0, -.006, .68), .112, .090), .05)
    h = egg(p, HEAD, (.084, .092, .086))
    h = join(h, egg(p, HEAD + A(0, -.028, -.024), (.075, .070, .058)), .04)
    f = join(f, h, .030)
    f = join(f, egg(p, ROOT + A(0, .014, 0), (.055, .030, .026)), .022)  # the rise at the beak
    return -join(-f, p[:, 2] - .030, .03)  # flat below


def white(p):
    """1 where the coat is white. Face: a patch round each eye and the cheeks, with a dark wedge between them. Body: a long bib."""
    x, y, z = np.abs(p[:, 0]), p[:, 1], p[:, 2]
    n = unit(p - HEAD)
    wob = .035 * np.sin(p @ A(190., 60., 230.)) * np.sin(p @ A(-70., 210., 160.))
    side = np.arctan2(x, -(y - .004))
    # cheeks and throat: how far the white goes round, by height
    reach = np.interp(z, [.05, .16, .34, .46, .53, .58, .615, .645, .68, .70, .73], [2.45, 2.45, 2.15, 1.45, .95, .66, .64, .92, 1.24, 1.32, 1.25])  # low on the body the white goes round to the sides, at the neck the dark coat comes in
    low = ease(.05, -.05, side - reach + wob) * ease(.735, .715, z)
    d = np.stack([np.abs(n[:, 0]), n[:, 1], n[:, 2]], -1)
    c = unit(A(.66, -.72, .30))
    u = unit(np.cross(A(0, 0, 1.), c))
    v = np.cross(c, u)
    a, b = d @ u, d @ v
    a = a * .92 + b * .18
    patch = ease(1.08, .90, np.hypot(a / .47, (b + .06) / .50) + wob) * (d @ c > 0)
    w = np.maximum(low, patch)
    # dark: the wedge from the cap down to the beak and a thin edge round the beak
    wedge = np.interp(z, [.690, .712, .742, .775, .81], [.030, .038, .032, .037, .066])
    w = w * (1 - ease(wedge + .005, wedge - .003, x + .05 * wob) * ease(-.04, -.055, y) * (z > .690))
    beak = np.linalg.norm((p - ROOT - A(0, -.004, -.014)) / A(.041, .034, .031), axis=1)
    return w * ease(.98, 1.10, beak + wob * .4) * ease(.020, .045, z)


def flow(p):
    """Which way the coat lies: away from the beak on the head, down on the body, out over the hips."""
    n = np.stack([p[:, 0] * .5, 0 * p[:, 0], -np.ones(len(p))], -1)
    back = p - (ROOT + A(0, -.05, -.010))
    k = ease(.60, .68, p[:, 2])[:, None]
    return unit(unit(n) * (1 - k) + unit(back) * k)


def atlas(n):
    """A map where each face has its own small square, so a hair always finds its own face."""
    k = math.ceil(math.sqrt(n))
    i = np.arange(n)
    c = np.stack([i % k, i // k], -1)[:, None] + A([[.1, .1], [.9, .1], [.9, .9], [.1, .9]])[None]
    return c / k


def down(name, ob, count, size, color, lay, mat, seed, *, thick=.00019, flat=.62, tuft=.45, clump=26, points_=5, scatter=.16):
    """Down on a mesh. size, color and lay are functions of the root places."""
    count, thick = round(count / L.THIN), thick * min(L.THIN, 8.) ** .6
    r, no, uv = L.sample_surface(ob, count, seed)
    st = L.coat(r, no, lay(r), size(r), flat, points=points_, tuft=tuft, tufts=count // clump, scatter=scatter, uneven=.35, seed=seed)
    st[:, 0] -= no * .0012
    rng = np.random.default_rng(seed)
    c = color(r)
    light = ease(.2, .5, c.mean(1))  # white down is even, dark down has more change from hair to hair
    c = c[:, None] * (np.linspace(.80, 1.10, points_)[None] * (1 - light[:, None]) + np.linspace(.94, 1.06, points_)[None] * light[:, None])[..., None] * np.exp(rng.normal(0, 1, count) * (.14 - .11 * light))[:, None, None]
    t = np.linspace(0, 1, points_)
    return L.fibers(name, ob, st, uv, thick * (1 - .78 * t ** 1.4), np.clip(c, 0, 1), mat)


def flipper(p):
    """Flipper space: shoulder at 0, tip down -Z, front edge to -Y, outside to +X."""
    t = np.clip(-p[:, 2] / LONG, 0, 1)
    w = np.interp(t, [0, .05, .12, .30, .60, .85, .95, 1], [.012, .036, .054, .064, .054, .034, .023, .012])
    thick = np.interp(t, [0, .05, .15, .5, .9, 1], [.010, .018, .020, .014, .009, .006])
    mid = .016 * np.sin(math.pi * t) - .004 + .022 * t ** 2
    q = np.hypot(p[:, 0] / thick, (p[:, 1] - mid) / w)
    f = (q - 1) * thick * .9
    end = np.maximum(-p[:, 2] - LONG, p[:, 2] - .004)
    return joins(.008, np.maximum(f, end), np.full(len(p), 9.))


def foot(p):
    """One foot: heel at 0, toes to -Y, sole on z = 0."""
    f = limb(p, (0, .012, .030), (0, -.012, .020), .021, .021)
    for a, l in ((-24, .088), (2, .100), (27, .086)):
        d = A(math.sin(rad(a)), -math.cos(rad(a)), 0)
        toe = joins(.008, limb(p, d * .010 + A(0, 0, .018), d * l * .55 + A(0, 0, .0165), .0145, .0135), limb(p, d * l * .55 + A(0, 0, .0165), d * l * .86 + A(0, 0, .0105), .0140, .0108))
        f = join(f, toe, .008)
    web = np.maximum(egg(p, (0, -.040, .009), (.034, .040, .006)), -9.)
    f = join(f, web, .010)
    return -join(-f, p[:, 2] - .0005, .004)


def claws(p):
    f = np.full(len(p), 9.)
    for a, l in ((-24, .088), (2, .100), (27, .086)):
        d = A(math.sin(rad(a)), -math.cos(rad(a)), 0)
        f = np.minimum(f, limb(p, d * l * .86 + A(0, 0, .0125), d * (l + .012) + A(0, 0, .0045), .0066, .0014))
    return f


def beak_half(up):
    """Upper or lower half of the slim bill as a closed skin along its length. Returns points, faces and which points look into the mouth."""
    n, m = 34, 40
    t = np.linspace(0, 1, n) ** .85
    long = .096 if up else .082
    if up:
        w, h = np.interp(t, [0, .15, .4, .75, .93, 1], [.0480, .0420, .0285, .0125, .0060, .0010]), np.interp(t, [0, .15, .4, .75, .93, 1], [.0440, .0420, .0340, .0200, .0112, .0020])
    else:
        w, h = np.interp(t, [0, .15, .4, .75, .93, 1], [.0465, .0430, .0325, .0155, .0066, .0010]), np.interp(t, [0, .15, .4, .75, .93, 1], [.0380, .0420, .0360, .0190, .0092, .0016])
    rise = .004 * t ** 2 - .007 * t - (.0125 * ease(.55, 1., t) if up else .0030 * ease(.10, .45, t))
    a = np.linspace(0, 2 * math.pi, m, endpoint=False)
    x, z = np.cos(a), np.sin(a)
    outer = z >= 0
    X = w[:, None] * np.sign(x) * np.abs(x) ** .92
    Z = np.where(outer, h[:, None] * np.abs(z) ** .90, h[:, None] * .34 * np.abs(z))  # the inner side is a shallow hollow
    Z = Z + .0006
    smile = .036 * (np.abs(X) / .056) ** 2 * (1 - t[:, None]) ** .8  # the corners of the bill turn up
    p = np.stack([X, np.broadcast_to((.014 - long * t)[:, None], X.shape), rise[:, None] + smile + (Z if up else -Z)], -1) + ROOT
    i = np.arange(n * m).reshape(n, m)
    f = np.stack([i[:-1], np.roll(i, -1, 1)[:-1], np.roll(i, -1, 1)[1:], i[1:]], -1).reshape(-1, 4)
    q = p.reshape(-1, 3)
    k = np.cross(q[f[:, 2]] - q[f[:, 0]], q[f[:, 3]] - q[f[:, 1]])
    c = p.mean(1)[np.repeat(np.arange(n - 1), m)]
    if (k * (q[f].mean(1) - c)).sum() < 0:
        f = f[:, ::-1]
    inner = np.broadcast_to(~outer & (np.abs(z) > .12), X.shape).ravel()
    return q, f, inner, np.repeat(t, m)


def materials():
    m = {'down': L.fiber_material('Penguin down', .62, .22)}
    b = m['down'].node_tree.nodes['Principled BSDF']
    b.inputs['Sheen Weight'].default_value = .10
    for k, col, r, kw in (('skin', None, .9, dict(Specular_IOR_Level=.05)), ('beak', None, .50, dict(Coat_Weight=.0, Specular_IOR_Level=.30)), ('foot', None, .55, dict(Specular_IOR_Level=.35))):
        x, n, b = L.material('Penguin ' + k, rough=r, **kw)
        n.tree.links.new(n.add('ShaderNodeAttribute', attribute_name='col').outputs['Color'], b.inputs['Base Color'])
        if k == 'foot':
            nz = n.add('ShaderNodeTexVoronoi', {'Vector': n.add('ShaderNodeAttribute', attribute_name='rest').outputs['Vector'], 'Scale': 230.}).outputs[0]
            n.tree.links.new(n.add('ShaderNodeBump', {'Height': nz, 'Strength': .5, 'Distance': .0012}).outputs[0], b.inputs['Normal'])
        m[k] = x
    m['claw'] = L.material('Penguin claw', hexa('#3a2a24'), .35)[0]
    m['mouth'] = L.material('Penguin mouth', hexa('#7a2a22'), .35, Subsurface_Weight=.2, Subsurface_Radius=(.004, .002, .001))[0]
    x, n, b = L.material('Penguin eye', rough=.05, Coat_Weight=1., Coat_Roughness=.0)
    p = n.add('ShaderNodeTexCoord').outputs['Object']
    r = n.add('ShaderNodeVectorMath', {0: n.add('ShaderNodeVectorMath', {0: p, 1: (1, 0, 1)}, operation='MULTIPLY').outputs[0]}, operation='LENGTH').outputs['Value']
    ramp = n.add('ShaderNodeValToRGB', {0: n.add('ShaderNodeMath', {0: r, 1: 1 / BALL}, operation='MULTIPLY').outputs[0]})
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = .36, (*hexa('#050405'), 1)
    e[1].position, e[1].color = .47, (*hexa('#432a1c'), 1)
    for at, c in ((.68, '#2c1910'), (.80, '#0a0708')):
        q = e.new(at)
        q.color = (*hexa(c), 1)
    n.tree.links.new(ramp.outputs[0], b.inputs['Base Color'])
    m['eye'] = x
    return m


def colored(ob, c, rest=None):
    c = np.broadcast_to(c, (len(ob.data.vertices), 3))
    ob.data.attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.concatenate([c, np.ones((len(c), 1))], 1).astype(np.float32).ravel())
    ob.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', points(ob.data).astype(np.float32).ravel())
    return ob


CHAIN = dict(hips=((0, .01, .05), (0, .01, .17)), belly=((0, .01, .17), (0, .01, .33)), chest=((0, .01, .33), (0, .006, .57)), neck=((0, .006, .57), (0, -.002, .665)), head=((0, -.002, .665), (0, -.012, .80)))
CUTS = [.17, .33, .57, .665]  # heights where one bone hands over to the next
WIDE = [.09, .10, .055, .030]


class Bird:
    CONTROLS = dict(blink_L=(0, 0, 1), blink_R=(0, 0, 1), beak=(0, 0, 1.3), look_x=(0, -40, 40), look_z=(0, -40, 40), frown=(0, 0, 1), laugh=(0, 0, 1))

    def __init__(self, name='bird', fur=1.):
        m = materials()
        self.root = L.link(bpy.data.objects.new(name, None))
        self.root.empty_display_size = .2
        arm = bpy.data.armatures.new(name + '_bones')
        rig = self.rig = L.link(bpy.data.objects.new(name + '_rig', arm))
        rig.parent = self.root
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode='EDIT')
        last = None
        for k, (a, b) in CHAIN.items():
            e = arm.edit_bones.new(k)
            e.head, e.tail, e.parent = a, b, last
            e.align_roll((0, -1, 0))
            last = e
        for t, s in (('L', 1), ('R', -1)):
            up = arm.edit_bones['chest']
            c = SHOULDER * A(s, 1, 1)
            d = unit(A(s * .20, .02, -1.))
            for i, (k, l) in enumerate((('a', .15), ('b', .14), ('c', .14))):
                e = arm.edit_bones.new(f'flip_{k}_{t}')
                e.head, e.tail, e.parent = c, c + d * l, up
                e.align_roll(A(0, -1, 0))
                c, up = c + d * l, e
        e = arm.edit_bones.new('jaw')
        h = ROOT + A(0, .016, -.003)
        e.head, e.tail, e.parent = h, h + A(0, -.10, 0), arm.edit_bones['head']
        e.align_roll((0, 0, 1))
        bpy.ops.object.mode_set(mode='OBJECT')
        for b in rig.pose.bones: b.rotation_mode = 'XYZ'
        self.fur = []
        # body
        p, q = surface(torso, (-.23, -.21, .0), (.23, .21, .84), .0060)
        body = self.body = mesh(name + '_body', p, q, m['skin'], atlas(len(q)))
        w = white(p)[:, None]
        colored(body, DARK * (1 - w) * .55 + PALE * w * .85)
        W = np.zeros((len(p), 5))
        z = p[:, 2] + .25 * p[:, 1] * ease(.55, .66, p[:, 2])
        for i in range(5):
            lo = ease(CUTS[i - 1] - WIDE[i - 1], CUTS[i - 1] + WIDE[i - 1], z) if i else 1.
            hi = ease(CUTS[i] + WIDE[i], CUTS[i] - WIDE[i], z) if i < 4 else 1.
            W[:, i] = lo * hi
        self.bind(body, dict(zip(CHAIN, W.T)))
        # keep the skin clear round eyes and beak
        def size(r):
            d = np.minimum(np.linalg.norm(r - EYE, axis=1), np.linalg.norm(r * A(-1, 1, 1) - EYE, axis=1))
            s = np.interp(r[:, 2], [.03, .10, .30, .52, .62, .70, .80], [.014, .0155, .0150, .0130, .0095, .0062, .0072])
            s = s * (1 + .15 * ease(.0, .10, r[:, 1]))
            s = s * ease(.014, .034, d) * ease(.026, .052, np.linalg.norm(r - ROOT, axis=1))
            return np.maximum(s, np.where(d < .024, .0008, .0032))
        def color(r):
            w = white(r)
            rng = np.random.default_rng(3)
            w = np.clip(w + rng.normal(0, .10, len(w)) * (w > .03) * (w < .97), 0, 1)
            w = (ease(.25, .75, w))[:, None]
            pale = PALE * (1 - .12 * ease(.62, .56, r[:, 2]) * ease(.50, .56, r[:, 2]))[:, None]
            dark = DARK * (1 + .55 * ease(.02, .12, r[:, 1]) * ease(.66, .5, r[:, 2]))[:, None]
            return dark * (1 - w) + pale * w
        self.fur.append(down(name + '_down', body, int(420000 * fur), size, color, flow, m['down'], 11, thick=.00016, flat=.70, tuft=.07, clump=9))
        self.fur.append(down(name + '_fluff', body, int(26000 * fur), lambda r: size(r) * 1.35, color, flow, m['down'], 12, thick=.00010, flat=.48, tuft=.10, scatter=.28))
        # flippers
        fp, fq = surface(flipper, (-.05, -.09, -LONG - .02), (.05, .10, .03), .0062)
        for t, s in (('L', 1), ('R', -1)):
            d = unit(A(s * .20, .02, -1.))
            y = unit(A(0, 1., 0) - d * d[1])
            x = np.cross(y, -d)
            M = np.stack([x * s, y, -d], 1)  # outside of the flipper to the outside of the bird
            P = fp @ M.T + SHOULDER * A(s, 1, 1)
            Q = fq if s > 0 else fq[:, ::-1]
            ob = mesh(f'{name}_flipper_{t}', P, Q, m['skin'], atlas(len(Q)))
            def edge(r0):  # dark outside, and a dark rim and tip round the pale inner side
                h = np.clip(-r0[:, 2] / LONG, 0, 1)
                wide = np.interp(h, [0, .05, .12, .30, .60, .85, .95, 1], [.012, .036, .054, .064, .054, .034, .023, .012])
                off = np.abs(r0[:, 1] - (.016 * np.sin(math.pi * h) - .004 + .022 * h ** 2))
                rim = np.maximum(ease(wide - .013, wide - .005, off), ease(.86, .95, h))
                return np.maximum(ease(-.004, .003, r0[:, 0] + .004), .92 * rim)
            colored(ob, (DARK * edge(fp)[:, None] + WARM * (1 - edge(fp)[:, None])) * .6)
            h = -fp[:, 2]
            wa, wb, wc = ease(.19, .11, h), ease(.11, .19, h) * ease(.33, .25, h), ease(.25, .33, h)
            chest = ease(.035, -.010, h)
            self.bind(ob, {f'flip_a_{t}': wa * (1 - chest), f'flip_b_{t}': wb, f'flip_c_{t}': wc, 'chest': chest})
            back = lambda r, s=s, M=M: (r - SHOULDER * A(s, 1, 1)) @ M
            self.fur.append(down(f'{name}_flipper_down_{t}', ob, int(80000 * fur), lambda r: np.interp(-back(r)[:, 2], [0, .1, .35, .43], [.013, .0105, .0080, .0050]),
                                 lambda r: DARK * 1.5 * edge(back(r))[:, None] + WARM * (1 - edge(back(r))[:, None]), lambda r, d=d: np.broadcast_to(d, r.shape).copy(), m['down'], 21 + s, flat=.82, thick=.00015, tuft=.3))
        # beak
        for up in (True, False):
            p, q, inner, t = beak_half(up)
            ob = mesh(name + ('_beak_up' if up else '_beak_low'), p, q, m['beak'])
            k = ease(.78, .92, t + (.0 if up else -.03))[:, None]
            c = hexa('#1b1618') * (1 - k) + hexa('#d88a3a') * k
            if not up: c = np.where((p[:, 2] < p[:, 2].reshape(-1, 40).max(1).repeat(40) - .005)[:, None], hexa('#1b1618'), c)  # only its upper edge is orange
            c = np.where(inner[:, None], hexa('#6e1a1b') * (1 - k) + hexa('#96402a') * k, c)
            a = np.tile(np.abs(np.sin(np.linspace(0, 2 * math.pi, 40, endpoint=False))), 34)
            rim = (ease(.24, .06, a) * ease(.04, .20, t) * .80 * ~inner)[:, None]  # both edges of the bill are orange
            c = c * (1 - rim) + hexa('#a4502c') * rim
            colored(ob, c)
            self.bind(ob, {('head' if up else 'jaw'): np.ones(len(p))})
        # the red skin at both corners of the mouth: it hangs between the two halves of the bill and opens with them
        from dress import grid
        up, low = (beak_half(k)[0].reshape(34, 40, 3)[:23] for k in (True, False))
        s = np.linspace(0, 1, 11)
        for t, j in (('L', 0), ('R', 20)):
            g = up[:, j][:, None] * (1 - s)[None, :, None] + low[:, j][:, None] * s[None, :, None]
            fold = np.sin(math.pi * s)[None] * np.linspace(.25, 1, 23)[:, None]
            g[..., 0] *= .95 - .42 * fold
            g[..., 1] += .016 * fold  # it lies back into the mouth
            ob = grid(f'{name}_mouth_{t}', g, m['mouth'])
            w = np.broadcast_to(s, g.shape[:2]).ravel()
            self.bind(ob, {'head': 1 - w, 'jaw': w})
        p, q = surface(lambda v: egg(v, ROOT + A(0, -.028, -.0040), (.0165, .046, .0070)), ROOT - A(.03, .09, .03), ROOT + A(.03, .03, .03), .0022)
        ob = mesh(name + '_tongue', p, q, m['mouth'])
        self.bind(ob, {'jaw': np.ones(len(p))})
        # eyes with two round lids each
        from slipper import _ball
        self.eye, self.lid = {}, {}
        for t, s in (('L', 1), ('R', -1)):
            c = EYE * A(s, 1, 1)
            out = unit(A(s * .62, -.76, .10))
            y = -out
            x = unit(np.cross(y, A(0, 0, 1.)))
            z = np.cross(x, y)
            base = L.link(bpy.data.objects.new(f'{name}_socket_{t}', None))
            base.empty_display_size = .01
            M = Matrix(np.stack([x, y, z], 1).tolist()).to_4x4()
            M.translation = Vector(c)
            self.on_bone(base, 'head', M)
            e = _ball(f'{name}_eye_{t}', (0, 0, 0), BALL, m['eye'], 32, 48)
            e.parent = base
            person.no_window(e)
            self.eye[t] = e
            for k, sign in (('up', 1), ('low', -1)):
                p, q = surface(lambda v: np.maximum(np.maximum(np.linalg.norm(v, axis=1) - BALL * 1.08, BALL * 1.025 - np.linalg.norm(v, axis=1)), -v[:, 2] * sign), (-.026,) * 3, (.026,) * 3, .0016, relax=3)
                l = mesh(f'{name}_lid_{k}_{t}', p, q, m['skin'])
                edge = ease(.0030, .0008, np.abs(p[:, 2]))[:, None]
                colored(l, hexa('#efe6e1') * (1 - edge) + hexa('#2b2224') * edge)
                l.parent = base
                self.lid[k + t] = l
        # feet are free objects, so a planted foot never slides
        self.foot = {}
        p, q = surface(foot, (-.07, -.13, -.01), (.07, .05, .07), .0036)
        cp, cq = surface(claws, (-.07, -.13, -.01), (.07, .02, .03), .0017)
        rng = np.random.default_rng(4)
        for t, s in (('L', 1), ('R', -1)):
            r = L.link(bpy.data.objects.new(f'{name}_foot_{t}', None))
            r.parent = self.root
            a = mesh(f'{name}_toes_{t}', p * A(s, 1, 1), q if s > 0 else q[:, ::-1], m['foot'])
            k = ease(-.02, -.10, p[:, 1])[:, None]
            colored(a, hexa('#a96a36') * (1 - k) + hexa('#6f472c') * k)
            b = mesh(f'{name}_claws_{t}', cp * A(s, 1, 1), cq if s > 0 else cq[:, ::-1], m['claw'])
            a.parent = b.parent = r
            r.location = (s * .078, -.035, 0)
            r.rotation_euler = (0, 0, s * rad(10))
            r.scale = (1.18,) * 3
            self.foot[t] = r
        self._controls()

    def bind(self, ob, weights):
        ob.parent = self.rig
        for k, w in weights.items():
            g = ob.vertex_groups.new(name=k)
            w = np.round(np.asarray(w, float), 3)
            order = np.argsort(w)
            vals, first = np.unique(w[order], return_index=True)
            for v, part in zip(vals, np.split(order, first[1:])):
                if v > 0: g.add(part.tolist(), float(v), 'REPLACE')
        mod = ob.modifiers.new('Bones', 'ARMATURE')
        mod.object = self.rig

    def on_bone(self, ob, bone, M):
        """Hangs an object on a bone at a place given in bird space."""
        ob.parent, ob.parent_type, ob.parent_bone = self.rig, 'BONE', bone
        b = self.rig.data.bones[bone]
        ob.matrix_parent_inverse = (b.matrix_local @ Matrix.Translation((0, b.length, 0))).inverted()
        ob.matrix_basis = M

    def _controls(self):
        r = self.root
        for k, (v, a, b) in self.CONTROLS.items():
            r[k] = float(v)
            r.id_properties_ui(k).update(min=a, max=b, soft_min=a, soft_max=b, description='Penguin control')
        r.update_tag()
        bpy.context.view_layer.update()  # Blender has to know the new numbers before a driver reads them, or it marks the driver as broken and never tries again
        def drive(owner, path, text, used, index):
            d = owner.driver_add(path, index).driver
            d.type = 'SCRIPTED'
            for u in used:
                v = d.variables.new()
                v.name = u
                v.targets[0].id, v.targets[0].data_path = r, f'["{u}"]'
            d.expression = text
        for t, s in (('L', 1), ('R', -1)):
            drive(self.lid['up' + t], 'rotation_euler', f'-1.22+blink_{t}*1.30+frown*.72-laugh*.36', [f'blink_{t}', 'frown', 'laugh'], 0)  # in a laugh the closed line is an arc above the middle
            drive(self.lid['up' + t], 'rotation_euler', f'frown*{s * .34}*(1-blink_{t})', ['frown', f'blink_{t}'], 1)
            drive(self.lid['low' + t], 'rotation_euler', f'1.05-blink_{t}*.93-laugh*.42', [f'blink_{t}', 'laugh'], 0)
            drive(self.eye[t], 'rotation_euler', 'look_z*-.0174533', ['look_z'], 0)
            drive(self.eye[t], 'rotation_euler', 'look_x*.0174533', ['look_x'], 2)
        drive(self.rig.pose.bones['jaw'], 'rotation_euler', '.03-beak*.62', ['beak'], 0)  # the lower half goes down to open, at rest the two tips touch

    def set(self, **kw):
        for k, v in kw.items():
            for n in ([k] if k in self.CONTROLS else [k + '_L', k + '_R']): self.root[n] = float(v)
        self.root.update_tag()
