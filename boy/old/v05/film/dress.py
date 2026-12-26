"""Puts the clothes and hands of each person together, one set per pose."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
import look as L
import wear as W
import hands
import slipper
from head import A, bump, ease, limb, unit
from solid import curve, joins, keep, mesh, rope, surface

hexa = W.hexa
MADE = {}
LAST = {}  # points of the last sweater and jeans of each pose: as worn and before the fall
SKIN = dict(mum='#e0a69a', boy='#d99c8d', dad='#e0a592')


def look(name):
    if name in MADE:
        return MADE[name]
    if name == 'mum_body': m = W.knit('Mum knit body', image=W.picture('Christmas pattern', W.nordic()), fine=1.10, fuzz=.14)
    if name == 'mum_sleeve': m = W.knit('Mum knit sleeve', image=W.picture('Christmas pattern sleeve', W.nordic(229, True)), fine=1.10, fuzz=.14)
    if name == 'mum_red': m = W.knit('Mum knit collar', hexa('#8a0726'), fuzz=.14)
    if name == 'mum_cream': m = W.knit('Mum knit cuff', hexa('#dccabb'), fuzz=.14)
    if name == 'boy': m = W.knit('Boy knit', hexa('#1a254b'), ribs=.14, deep=.0005, fuzz=.10, tone=.04)
    if name == 'dad': m = W.knit('Dad knit', hexa('#7e0216'), fine=1.6, ribs=.06, deep=.0006, fuzz=.02, tone=.05, lit=hexa('#920511'))
    if name == 'tee': m = W.knit('Dad shirt', hexa('#e9e3dc'), deep=.0003, fuzz=.1, tone=.03)
    if name == 'metal': m = L.material('Zip metal', hexa('#c9c2b4'), .28, Metallic=1.)[0]
    if name == 'button': m = L.material('Button', hexa('#d9a514'), .25, Coat_Weight=.6, Coat_Roughness=.1)[0]
    if name == 'jeans': m = W.denim('Dad jeans')
    if name == 'slipper': m = slipper.materials()
    if name.startswith('skin'):
        import person
        m = person.skin_material(name + ' hands')
    MADE[name] = m
    return m


def subsurf(ob, n=1):
    if L.THIN > 4: return ob  # staging pictures
    m = ob.modifiers.new('Smooth', 'SUBSURF')
    m.levels = m.render_levels = n
    return ob


def solidify(ob, t, offset=-1.):
    m = ob.modifiers.new('Thick', 'SOLIDIFY')
    m.thickness, m.offset = t, offset
    return ob


def grid(name, p, mat, uv=None, closed=False):
    """Sheet from a (rows, columns, 3) field."""
    a, b = p.shape[:2]
    i = np.arange(a * b).reshape(a, b)
    f = np.stack([i[:-1, :-1], i[:-1, 1:], i[1:, 1:], i[1:, :-1]], -1).reshape(-1, 4)
    return mesh(name, p.reshape(-1, 3), f, mat, None if uv is None else uv.reshape(-1, 2)[f])


def boxes(name, at, x, y, z, size, mat):
    """Many small blocks in one mesh. at (n, 3), directions (n, 3) each, size (3,)."""
    c = A([[-1, -1, -1], [1, -1, -1], [1, 1, -1], [-1, 1, -1], [-1, -1, 1], [1, -1, 1], [1, 1, 1], [-1, 1, 1]]) * A(size) / 2
    p = at[:, None] + c[None, :, :1] * x[:, None] + c[None, :, 1:2] * y[:, None] + c[None, :, 2:] * z[:, None]
    f = A([[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]).astype(int)
    ob = mesh(name, p.reshape(-1, 3), (np.arange(len(at))[:, None, None] * 8 + f[None]).reshape(-1, 4), mat)
    ob.data.polygons.foreach_set('use_smooth', [False] * len(ob.data.polygons))
    return ob


def front_of(p, q):
    """Function: place on the front of the cloth for given (x, z), with its outward direction."""
    t = BVHTree.FromPolygons([Vector(v) for v in p], q.tolist())
    def at(x, z):
        hit, n, *_ = t.ray_cast(Vector((x, -.6, z)), Vector((0, 1, 0)))
        return A(hit), -A(n) if n[1] > 0 else A(n)
    return at


VEE = (-.212, -.316, .060)  # the front opening of Dad's sweater: top, bottom, half width


def zip_collar(key, p, q, J):
    """The open stand-up collar with its zip, and the white shirt under it. The collar stands on the cloth in a round line, from one edge of the V round the neck to the other."""
    N, out, mat = A(J['neck']), [], look('dad')
    t = BVHTree.FromPolygons([Vector(v) for v in p], q.tolist())
    zt, zb, half = VEE
    a = np.radians(np.linspace(65, 295, 84))  # round the neck: 0 is the front, his left side comes first
    open_ = ease(math.radians(98), math.radians(66), np.minimum(a, 2 * math.pi - a))  # near the V the collar falls open to the side
    out_ = np.stack([np.sin(a), -np.cos(a), 0 * a], -1)
    base = N + out_ * A(.0645, .0725, 0) + A(0, -.004, 0)
    for i, v in enumerate(base):
        hit = t.ray_cast(Vector((v[0], v[1], -.05)), Vector((0, 0, -1.)))[0]
        base[i, 2] = hit[2] if hit else N[2] - .02
    k = np.ones(11) / 11
    base[:, 2] = np.convolve(np.pad(base[:, 2], 5, 'edge'), k, 'valid') - .003
    lie = unit(np.stack([np.sign(out_[:, 0]) * .45, 0 * a - .75, 0 * a + .06], -1))  # the front corners fold out and down, so their inside looks at the lens and the zip runs out to the corner
    up = unit((A(0, 0, 1.) - out_ * .08) * (1 - open_)[:, None] + lie * open_[:, None])
    high = .066 + .010 * open_
    s = np.linspace(-.06, 1, 11)[:, None, None]
    sheet = base + up * high[None, :, None] * s + out_ * (.003 * np.sin(math.pi * np.maximum(s[..., 0], 0)) + .001)[..., None]
    uv = np.stack(np.broadcast_arrays(np.linspace(0, 150, 84)[None], s[..., 0] * 24), -1)
    out.append(subsurf(solidify(grid(key + '_collar', sheet, mat, uv), .0045, 0.)))
    out.append(rope(key + '_collar_edge', np.concatenate([sheet[2:-1, 0], sheet[-1], sheet[-2:1:-1, -1]]), .0023, mat))
    # the zip runs up both edges of the V and on along the front edges of the collar
    front, teeth = front_of(p, q), []
    pull = None
    for side in (1, -1):
        z = np.linspace(zb - .004, zt - .004, 14)
        w = half * np.clip((z - zb) / (zt - zb), 0, 1) ** 1.35 + .0025
        line = []
        for x_, z_ in zip(w, z):
            hit = t.ray_cast(Vector((N[0] + side * (x_ + .006), -.6, z_)), Vector((0, 1, 0)))[0]
            if hit and hit[1] < N[1] - .02: line.append(A(N[0] + side * x_, hit[1] - .0012, z_))
        if side == 1: pull = line[0]
        end = sheet[:, 0 if side == 1 else -1]
        line = curve(np.concatenate([A(line), end[2::3]]), 90)
        d = unit(np.gradient(line, axis=0))
        f = unit(np.cross(d, A(0, -1., 0))) * side
        nrm = unit(np.cross(f, d))
        nrm = nrm * np.sign(-nrm[:, 1:2] + 1e-6)
        slim = (.25 + .75 * ease(.92, .60, np.linspace(0, 1, 90)))[:, None]  # on the collar it is only a thin edge
        tape = np.stack([line - f * w_ * slim + nrm * h_ for w_, h_ in ((-.0055, -.0012), (-.0030, .0010), (0., .0016), (.0030, .0012), (.0055, -.0010))])
        out.append(solidify(grid(f'{key}_zip_tape_{side}', tape, mat, np.stack(np.broadcast_arrays(np.arange(90.)[None], np.arange(5.)[:, None]), -1)), .003, 0.))
        m = int(np.linalg.norm(np.diff(line, axis=0), axis=1).sum() / .0026)
        k = np.linspace(0, 89, m)
        g = lambda v: np.stack([np.interp(k, np.arange(90), v[:, i]) for i in range(3)], -1)
        teeth.append(boxes(f'{key}_zip_{side}', g(line) - g(f) * .0036 + g(nrm) * .0024, g(f), g(nrm), g(d), (.0028, .0014, .0012), look('metal')))
    out += teeth
    out.append(boxes(key + '_zip_pull', A([pull + A(0, -.006, -.004), pull + A(0, -.0075, -.022)]), A([[1, 0, 0]] * 2), A([[0, 1, 0]] * 2), A([[0, 0, 1]] * 2), (.0085, .004, .012), look('metal')))
    out.append(boxes(key + '_zip_tag', A([pull + A(0, -.0085, -.034)]), A([[1, 0, 0]]), A([[0, 1, 0]]), A([[0, 0, 1]]), (.006, .0022, .026), look('metal')))
    # white shirt
    k = W.SIZE['dad']
    f = lambda v: W.join(W.torso(v, J, k, .001), W.limb(v, A(0, .032, -.117) * A(1, 1, 1) + A(N[0] * .4, 0, 0), A(N[0], .049, -.350), .0665, .0715), .015)  # it lies round the neck too
    sp, sq = surface(f, (-.13 + N[0], -.14, -.375), (.13 + N[0], .16, -.10), .006)
    beside = np.abs(sp[:, 0] - N[0]) - half * np.clip((sp[:, 2] - zb) / (zt - zb), 0, 1) ** 1.35
    sp[:, 1] += .008 * ease(-.004, .010, beside) * (sp[:, 1] < N[1])  # under the jacket it lies deeper
    lean = unit(A(0, -.32, 1.))
    ok = ((sp - N + A(0, 0, .020)) @ lean < 0) & (sp[:, 2] > -.370)
    sp, sq = keep(sp, sq, ok)
    out.append(mesh(key + '_shirt', sp, sq, look('tee'), np.stack([sp[sq][..., 0] / .0016, sp[sq][..., 2] / .0014], -1)))
    ring = W.loop_near(sp, sq, N, .10)
    out.append(W.tube_on(key + '_shirt_neck', ring, lean, .010, look('tee'), ribs=130, deep=.00015, thick=.0030, flare=-.004))
    return out


def crew(name, ring, neck, high, mat, ribs, cloth):
    """A round neckband. Its lower edge lies on the cloth just outside the cut, its upper edge stands close to the neck. cloth: points and quads of the sweater."""
    n = ribs * 6
    c = ring.mean(0)
    a = np.unwrap(np.arctan2(ring[:, 0] - c[0], c[1] - ring[:, 1]))
    k = np.argsort(a)
    t = np.linspace(0, 2 * math.pi, n, endpoint=False)
    waves = np.stack([f(j * a[k]) for j in range(4) for f in ((np.cos, np.sin) if j else (np.cos,))], -1)  # only the broad form of the cut, no steps of the cloth
    r = np.stack([f(j * t) for j in range(4) for f in ((np.cos, np.sin) if j else (np.cos,))], -1) @ np.linalg.lstsq(waves, ring[k], rcond=None)[0]
    way = unit((A(neck) - r) * A(1, 1, 0))
    t = BVHTree.FromPolygons([Vector(v) for v in cloth[0]], cloth[1].tolist())
    k = np.ones(41) / 41
    low = A([t.find_nearest(Vector(v - w * .012 - A(0, 0, .006)))[0] for v, w in zip(r, way)])
    low = np.stack([np.convolve(np.pad(low[:, i], 20, 'wrap'), k, 'valid') for i in range(3)], -1) + A(0, 0, .0016) - way * .0010
    up = r + way * high * .62 + A(0, 0, high * .42) - low
    return W.tube_on(name, low, unit(up), float(np.linalg.norm(up, axis=1).mean()), mat, ribs=ribs, thick=.0032, deep=.0003, flare=-.0012, skirt=.75)  # it goes on a little way under the cloth, so no gap opens at its edge


def placket(key, p, q, J):
    """Button strip of the Boy's shirt with two buttons."""
    at, N, out = front_of(p, q), A(J['neck']), []
    z0 = N[2] - .026
    zs, xs = np.linspace(z0, z0 - .088, 24), np.linspace(-.0125, .0125, 7)
    s = A([[at(x, z)[0] + at(x, z)[1] * (.0030 - .0022 * (abs(x) / .0125) ** 6) for x in xs] for z in zs])
    out.append(solidify(subsurf(grid(key + '_placket', s, look('boy'), np.stack(np.broadcast_arrays((xs / W.STITCH * 1.5)[None], (-zs / W.ROW)[:, None]), -1))), .003, 0.))
    for i, z in enumerate((z0 - .012, z0 - .052)):
        c, n = at(0, z)
        u, v, _ = W.frame_of(n)
        a = np.linspace(0, 2 * math.pi, 28, endpoint=False)
        prof = [(0., .0022), (.0024, .0021), (.0042, .0024), (.0054, .0034), (.0063, .0028), (.0066, .0012), (.0062, 0.)]
        ring = A([[c + n * (h + .0050) + (u * math.cos(t) + v * math.sin(t)) * max(r, 1e-5) for t in np.append(a, a[0])] for r, h in prof])
        out.append(grid(f'{key}_button_{i}', ring[::-1], look('button')))
        out.append(boxes(f'{key}_thread_{i}', A([c + n * .0076]), u[None], v[None], n[None], (.0034, .0008, .0008), look('boy')))
    return out


GRIPS = dict(mum_hold=dict(L=('paper', (-.95, -.22, -.06), (.16, -.96, -.16)), R=('scissors', (.84, -.42, -.02), (-.38, -.90, -.08))),
             mum_rest=dict(L=('rest', (-.62, -.75, -.20), (.05, -.30, 1.)), R=('rest', (.62, -.75, -.22), (-.05, -.30, 1.))),
             boy_hold=dict(L=('flat', (-.86, -.48, -.10), (-.05, -.28, 1.)), R=('write', (.52, -.80, -.16), (-.42, -.34, .86))),
             boy_rest=dict(L=('rest', (-.30, -.90, -.20), (.05, -.25, 1.)), R=('pencil', (.45, -.80, .05), (-.40, -.25, .9))),
             dad_sit=dict(L=('floor', (.42, -.90, -.06), (.06, -.04, 1.)), R=('floor', (-.55, -.80, -.06), (-.06, -.04, 1.))),
             dad_walk=dict(L=('box', (-.80, -.52, .06), (.22, -.30, -.90)), R=('box', (.66, -.06, -.74), (-.66, -.56, -.50))))
HAND = dict(mum=.92, boy=.80, dad=1.10)
WIDE = A(.92, 1.17, 1.06)  # the sole is long and slim
SHOE = dict(dad_sit=1.10, dad_walk=1.)
FLOOR = dict(dad_sit=-.893, dad_walk=-1.600)
# Slippers: where the toes point and where the sole looks
FEET = dict(dad_sit=dict(L=((.677, -.16, .730), (.10, -1., -.10)), R=((-.296, -.32, .930), (-.12, -1., -.20))), dad_walk=dict(L=((.30, -1., .0), (0, 0, -1.)), R=((.05, -1., -.12), (0, .12, -1.))))


def legs(key):
    """Jeans with turned hems, bare ankles and slippers."""
    J = {n: A(v) for n, v in W.LEGS[key].items()}
    p, q, uv, worn, rest = W.jeans(key, floor=FLOOR[key] if key == 'dad_sit' else None, top=-.725 if key == 'dad_sit' else -.640, more=.045 if key == 'dad_sit' else .035)
    if key == 'dad_sit': p[:, 2] = np.maximum(p[:, 2], FLOOR[key] + .0075)  # it lies flat on the rug
    LAST[key + '_jeans'] = (p, rest, q)
    ob = mesh(key + '_jeans', p, q, look('jeans'), uv)
    ob.data.attributes.new('worn', 'FLOAT', 'POINT').data.foreach_set('value', worn.astype(np.float32))
    ob.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', p.astype(np.float32).ravel())  # soft patches keep their place on the cloth
    out = [subsurf(ob)]
    for t in 'LR':
        a, n = J['ankle_' + t], J['knee_' + t]
        d = unit(a - n)
        ring = W.loop_near(p, q, a - d * (.146 if key == 'dad_sit' else 0.), .13 if key == 'dad_sit' else .16)
        hem = W.tube_on(f'{key}_turnup_{t}', ring - d * .020, d, .036, look('jeans'), ribs=20, deep=.0, thick=.0045, flare=.001)
        hem.data.attributes.new('worn', 'FLOAT', 'POINT').data.foreach_set('value', np.full(len(hem.data.vertices), .55, np.float32))
        hem.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', W.points(hem.data).astype(np.float32).ravel())
        hem.data.uv_layers['UVMap'].uv.foreach_set('vector', (W.points(hem.data)[[l.vertex_index for l in hem.data.loops]][:, [0, 2]]).astype(np.float32).ravel())
        out.append(hem)
        toes, sole = map(A, FEET[key][t])
        y = -unit(toes)
        z = -unit(sole - y * (sole @ y))
        x = np.cross(y, z)
        R = np.stack([x, y, z], 1)
        s = slipper.slipper(f'{key}_slipper_{t}', t, look('slipper'))
        s.matrix_world = Matrix.Translation(a - R @ (A(0, -.050, .062) * WIDE) * SHOE[key]) @ Matrix((R * SHOE[key] * WIDE).tolist()).to_4x4()
        out += [s] + list(s.children)
        f = lambda v: joins(.03, limb(v, a - d * .25, a, .052, .036), limb(v, a, a + R @ A(0, -.05, -.012), .038, .034))
        sp, sq = surface(f, np.minimum(a - d * .27, a) - .09, np.maximum(a - d * .27, a) + .09, .006)
        an = mesh(f'{key}_ankle_{t}', sp, sq, look('skin dad'))
        c = hexa(SKIN['dad']) * A(1., .86, .83)
        an.data.attributes.new('col', 'FLOAT_COLOR', 'POINT').data.foreach_set('color', np.tile(np.append(c, 1), (len(sp), 1)).astype(np.float32).ravel())
        an.data.attributes.new('rough', 'FLOAT', 'POINT').data.foreach_set('value', np.full(len(sp), .5, np.float32))
        an.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', sp.astype(np.float32).ravel())
        out.append(an)
    return out


def over_legs(p, room):
    """The lower edge of the sweater lies on the thighs, not in them."""
    p, f, e = p.copy(), lambda v: W.legs(v, 'dad_sit', room), .002
    low = p[:, 2] < -.652  # in front it ends on the lap and does not hang between the legs
    p[low, 2] = -.652 + (p[low, 2] + .652) * (1 - .80 * ease(.05, -.03, p[low, 1]))
    for _ in range(6):
        d = f(p)
        i = np.flatnonzero(d < 0)
        if not len(i): break
        g = np.stack([f(p[i] + s) - f(p[i] - s) for s in np.eye(3) * e], -1)
        p[i] -= unit(g) * d[i][:, None]
    return p


def dress(key, parts=('sweater', 'hands')):
    who = key.split('_')[0]
    J, k = W.POSE[key], W.SIZE[who]
    N = A(J['neck'])
    opt = dict(mum=dict(hem=-.60, loose=.017, sleeve=.013), boy=dict(hem=-.50, loose=.014, sleeve=.012, step=.0068), dad=dict(hem=-.720 if key == 'dad_sit' else -.665, loose=.014, sleeve=.013, more=.008, step=.0088, vee=VEE, bend=1.1, smooth=5))[who]
    p, q, part, uv, rest = W.sweater(key, who, **opt)
    if key == 'dad_sit': p = over_legs(p, .031)
    if who == 'dad':  # what fell into the open front goes back behind its edge, or it shows as a frill beside the zip
        (zt, zb, half), t = VEE, BVHTree.FromPolygons([Vector(v) for v in p], q.tolist())
        w = half * np.clip((p[:, 2] - zb) / (zt - zb), 0, 1) ** 1.35
        x = np.abs(p[:, 0] - N[0])
        for i in np.flatnonzero((p[:, 1] < N[1] - .02) & (p[:, 2] > zb - .004) & (p[:, 2] < zt + .015) & ((x < w + .001) | W.border(len(p), q) & (x < w + .020))):  # the cut edge lies exactly on the line of the zip
            s = 1. if p[i, 0] > N[0] else -1.
            hit = t.ray_cast(Vector((N[0] + s * (w[i] + .022), -.6, p[i, 2])), Vector((0, 1, 0)))[0]
            if hit: p[i] = N[0] + s * (w[i] + .001), hit[1] + .0005, p[i, 2]
    if who == 'dad':  # the cut edge at the neck goes down inside the collar
        d = (p[:, :2] - N[:2] + A(0, .004)) / A(.066, .074)
        p = p - A(0, 0, .040) * (ease(1.10, .92, np.hypot(*d.T)) * ease(.60, .20, -d[:, 1]) * (p[:, 2] > N[2] - .10))[:, None]
    else:  # the cut edge at the neck goes down under the neckband
        cut = W.loop_near(p, q, N, .14)
        near = np.linalg.norm(p[:, None, :2] - cut[None, ::2, :2], axis=2).min(1)
        under = p - A(0, 0, .004) * (ease(.009, .002, near) * (p[:, 2] > N[2] - .10))[:, None]
    whole = p
    if who != 'dad': p = under
    LAST[key + '_sweater'], LAST[key + '_part'] = (p, rest, q), part
    mats = dict(mum=['mum_body', 'mum_sleeve', 'mum_sleeve'], boy=['boy'] * 3, dad=['dad'] * 3)[who]
    ob = mesh(key + '_sweater', p, q, None, uv)
    for m in mats: ob.data.materials.append(look(m))
    ob.data.polygons.foreach_set('material_index', part.astype(np.int32))
    out = [subsurf(ob)]
    band = dict(mum=look('mum_cream'), boy=look('boy'), dad=look('dad'))[who]
    for t in 'LR':
        e, w = A(J['elbow_' + t]), A(J['wrist_' + t])
        ring = W.loop_near(p, q, w, .10)
        out.append(W.tube_on(f'{key}_cuff_{t}', ring, w - e, dict(mum=.046, boy=.030, dad=.040)[who], band, ribs=dict(mum=36, boy=34, dad=44)[who], thick=.0035, flare=dict(mum=-.0155, boy=-.0125).get(who, -.006)))
    ring = W.loop_near(p, q, A(0, .06, opt['hem']) + A(J['hips']) * A(1, 0, 0), .30)
    out.append(W.tube_on(key + '_hem', ring, (0, 0, -1), dict(mum=.045, boy=.035, dad=.040)[who], dict(mum=look('mum_red'), boy=look('boy'), dad=look('dad'))[who], ribs=dict(mum=130, boy=110, dad=150)[who], thick=.003, flare=-.008))
    if key == 'dad_sit': out[-1].data.vertices.foreach_set('co', over_legs(W.points(out[-1].data), .034).astype(np.float32).ravel())
    if key == 'dad_walk': out.append(W.tube_on(key + '_shirt', ring - A(0, 0, .020), (0, 0, -1), .019, look('tee'), ribs=150, thick=.0005, deep=.0003, flare=.002))  # the shirt looks out under the sweater
    if who != 'dad':
        out.append(crew(key + '_collar', cut, N, dict(mum=.016, boy=.014)[who], dict(mum=look('mum_red'), boy=look('boy'))[who], dict(mum=96, boy=88)[who], (whole, q)))
    if who == 'dad': out += zip_collar(key, p, q, J)
    if who == 'boy': out += placket(key, p, q, J)
    for t in 'LR':
        grip, along, back = GRIPS[key][t]
        e, w = A(J['elbow_' + t]), A(J['wrist_' + t])
        y = unit(A(along))
        z = unit(A(back) - y * (A(back) @ y))
        x = np.cross(y, z)
        arm = A([v @ unit(e - w) for v in (x, y, z)]) * (A(-1, 1, 1) if t == 'R' else 1)
        h = hands.hand(f'{key}_hand_{t}', grip, t, HAND[who], look('skin ' + who), SKIN[who], ring=(who == 'mum' and t == 'L'), arm=arm)
        h.matrix_world = Matrix.Translation(w + unit(w - e) * .030) @ Matrix(np.stack([x, y, z], 1).tolist()).to_4x4()
        out += [h] + list(h.children)
    if who == 'dad': out += legs(key)
    return out
