"""The acting of the six shots: where people, penguin and things stand, how they move, what they look at. World: x right, y away from the wide camera, z up, metres.
Picture places (u, v) are single measured points. Every pose, curve and contact is set here by hand."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
import bird
import decor
import dress
import look as L
import light
import mark
import props as Q
import rig
import stage
import toss
import wear as W
from head import A, ease, rad, unit
from moves import SHOTS, flush, glide, key, pose, show, through
from solid import curve
from stage import at


def put(ob, shot, loc, turn=0., scale=None):
    """Stands an object somewhere for one shot. turn: degrees round the vertical, or three angles."""
    key(ob, 'location', shot, [(SHOTS[shot][0], tuple(loc))])
    key(ob, 'rotation_euler', shot, [(SHOTS[shot][0], tuple(turn) if np.ndim(turn) else (0., 0., turn))], deg=True)
    if scale is not None: key(ob, 'scale', shot, [(SHOTS[shot][0], (scale,) * 3)])


def face(p, shot, lean=0., **kw):
    """Face controls over time. A name without a side moves both sides. lean: the smile is this share stronger on the person's left and weaker on the right."""
    for q in ('smile', 'wide'):
        if lean and q in kw:
            v = kw.pop(q)
            for w, k in (('L', 1 + lean), ('R', 1 - lean)): kw[f'{q}_{w}'] = [(f, a * k) for f, a in v] if isinstance(v, list) else v * k
    for k in p.CONTROLS:
        base = k[:-2] if k[-2:] in ('_L', '_R') else k
        v = kw.get(k, kw.get(base, 0.))
        key(p.root, f'["{k}"]', shot, v if isinstance(v, list) else [(SHOTS[shot][0], v)])
    v = kw.get('happy', 0.)
    key(p.skin.active_material.node_tree, 'nodes["Shut"].outputs[0].default_value', shot, [(f, x * .85) for f, x in v] if isinstance(v, list) else [(SHOTS[shot][0], v * .85)])


def spin(x, y, z):
    """Three angles in degrees for an object whose own axes point to x, y and z."""
    return [math.degrees(v) for v in Matrix(np.stack([A(x), A(y), A(z)], 1).tolist()).to_euler()]


def meet(a, shot, keys):
    """Turns the eyes of an actor to places in the world: keys (frame, place). Two people with the same place look at the same thing. The rig must have its keys already."""
    rows = []
    for f, p in keys:
        d = A(a.bone_at('head', f).inverted() @ Vector(A(p)))
        rows.append((f, min(max(math.degrees(math.atan2(d[0], -d[1])), -30), 30), min(max(math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), -25), 28)))
    print('GAZE', a.name, shot, [(f, round(x), round(z)) for f, x, z in rows])
    key(a.head.root, '["look_x"]', shot, [(f, x) for f, x, _ in rows])
    key(a.head.root, '["look_z"]', shot, [(f, z) for f, _, z in rows])


def beat(f0, f1, step, low, high, first=0.):
    """A shaking value: every step frames up and down, a little uneven, fading in."""
    out, up = [(f0, first)], True
    f, i = f0 + step, 0
    while f <= f1:
        k = min(1., (i + 1) / 2.)
        out.append((f, (high if up else low) * k * (1. - .18 * (i % 3))))
        f, i, up = f + step + (i % 2) * .5, i + 1, not up
    return out


BULBS = 'red', 'green', 'yellow', 'blue'  # the order on Dad's string


class Play:
    # ---------- the penguin ----------
    def bird(self):
        b = self.pip = bird.Bird('Pip', getattr(self, 'fur', 1.))
        for q in b.rig.pose.bones: q.rotation_mode = 'ZXY'
        b.reach = {}
        for t in 'LR':
            b.foot[t].parent = None  # the feet stand on the floor by themselves
            for what in ('star', 'clap'):  # two targets for each flipper: a place on the star and the clap in the air
                c = L.link(bpy.data.objects.new(f'Pip_{what}_{t}', None))
                c.empty_display_size = .03
                if what == 'star':
                    k = b.rig.pose.bones[f'flip_c_{t}'].constraints.new('IK')
                    k.name, k.target, k.chain_count, k.use_stretch = what, c, 3, False
                else:  # in the clap the upper arm hangs down and only the part after the elbow turns
                    k = b.rig.pose.bones[f'flip_b_{t}'].constraints.new('DAMPED_TRACK')
                    k.name, k.target, k.track_axis = what, c, 'TRACK_Y'
                b.reach[what + t] = c
                if what == 'star':  # the raised flipper can also point at the star in one straight line
                    k = b.rig.pose.bones[f'flip_a_{t}'].constraints.new('DAMPED_TRACK')
                    k.name, k.target, k.track_axis = 'point', c, 'TRACK_Y'
                    for s in SHOTS: self._point(s, t, 0.)
                for s in SHOTS: self._hold(s, t, 0., what)
        show(b.root, 1, 4, 5, 6)
        for t in 'LR': show(b.foot[t], 1, 4, 6)

    def _flip(self, shot, side, raise_, out, twist=0., bend=0.):
        """One flipper by hand: forward raise, outward lift, twist and bend in degrees, each a number or keys."""
        s = 1 if side == 'L' else -1
        rows = lambda v: v if isinstance(v, list) else [(SHOTS[shot][0], v)]
        r = self.pip.rig
        base = f'pose.bones["flip_a_{side}"].rotation_euler'
        key(r, base, shot, rows(raise_), 0, deg=True)
        key(r, base, shot, [(f, v * s) for f, v in rows(twist)], 1, deg=True)
        key(r, base, shot, [(f, v * s) for f, v in rows(out)], 2, deg=True)
        for b in ('b', 'c'): key(r, f'pose.bones["flip_{b}_{side}"].rotation_euler', shot, rows(bend), 0, deg=True)

    def _hold(self, shot, side, share, what='star'):
        """How much a flipper follows its target: 0 own pose, 1 on the target."""
        key(self.pip.rig, f'pose.bones["flip_{"b" if what == "clap" else "c"}_{side}"].constraints["{what}"].influence', shot, share)

    def _point(self, shot, side, share):
        """How much a flipper points straight at its place on the star."""
        key(self.pip.rig, f'pose.bones["flip_a_{side}"].constraints["point"].influence', shot, share)

    def _look(self, shot, **kw):
        b = self.pip
        for k in b.CONTROLS:
            v = kw.get(k, kw.get(k[:-2] if k[-2:] in ('_L', '_R') else k, 0.))
            key(b.root, f'["{k}"]', shot, v if isinstance(v, list) else [(SHOTS[shot][0], v)])

    def _eye_root(self, eye, heading, lean=0., side=-1, neck=(0, 0), head=(0, 0), size=1.):
        """Where the bird stands when its eye has to be at a place. lean: forward lean in degrees, neck and head: (nod, turn)."""
        p = Vector((bird.EYE[0] * side, bird.EYE[1], bird.EYE[2]))
        for at_, (nod, turn_) in ((bird.CHAIN['head'][0], head), (bird.CHAIN['neck'][0], neck)):
            p = Vector(at_) + Matrix.Rotation(rad(turn_), 3, 'Z') @ (Matrix.Rotation(rad(nod), 3, 'X') @ (p - Vector(at_)))
        p = Matrix.Translation((0, .01, .05)) @ Matrix.Rotation(rad(lean), 4, 'X') @ Matrix.Translation((0, -.01, -.05)) @ p
        return A(eye) - A(Matrix.Rotation(rad(heading), 3, 'Z') @ p) * size

    # ---------- things people hold ----------
    def _grip(self, who, pose_, side):
        """Middle between thumb and first finger of a hand, its pointing direction and its back, in the space of the hand object."""
        import hands
        g = dress.GRIPS[pose_][side][0]
        f = hands.bones(g)
        k = dress.HAND[who]
        m = A(-1, 1, 1) if side == 'R' else A(1, 1, 1)
        return (f[0][0][3] + f[4][0][3]) / 2 * k * m, (A(.030, .052, .026) - (f[0][0][3] + f[4][0][3]) / 2) * m, m

    def _in_hand(self, ob, actor, pose_, side, M):
        ob.parent = actor.hand[(pose_, side)]
        ob.matrix_basis = M

    def held(self):
        """Pencil, scissors and paper star in the hands."""
        bpy.context.view_layer.update()
        axis = lambda y, z: np.stack([np.cross(unit(y), unit(z - unit(y) * (z @ unit(y)))), unit(y), unit(z - unit(y) * (z @ unit(y)))], 1)
        if 'boy' in self.people:
            a = self.people['boy']
            for pose_, shots in (('boy_hold', (1, 4, 6)), ('boy_rest', (3,))):
                m, back, _ = self._grip('boy', pose_, 'R')
                p = Q.pencil(f'pencil_{pose_}', .150)
                d = unit(A(a.hand[(pose_, 'R')].matrix_world.to_3x3().inverted() @ Vector((-.70, -.18, .69) if pose_ == 'boy_rest' else (-.54, -.12, .83))))  # up to his right, over the hand
                R = axis(d, A(1., 0, 0))  # its long axis is Z, so turn Y to Z
                M = Matrix((np.stack([R[:, 0], -R[:, 2], R[:, 1]], 1) * (1. if pose_ == 'boy_hold' else 1.2)).tolist()).to_4x4()
                M.translation = Vector(m - d * (.034 if pose_ == 'boy_hold' else .026))
                self._in_hand(p, a, pose_, 'R', M)
                show(p, *shots)
        if 'mum' in self.people:
            a = self.people['mum']
            m, back, _ = self._grip('mum', 'mum_hold', 'R')
            s = Q.scissors('scissors', 16.)
            own = a.hand[('mum_hold', 'R')].matrix_world.to_3x3().inverted()
            d = unit(A(own @ Vector((.56, -.26, .78))))  # the blades point up and to the paper
            R = axis(d, A(own @ Vector((-.10, -.97, .20))))
            M = Matrix((R * .94).tolist()).to_4x4()
            M.translation = Vector(m + d * .060)
            self._in_hand(s, a, 'mum_hold', 'R', M)
            show(s, 1, 4, 6)
            import hands
            tip = hands.bones('paper')[4][0][3]  # the paper lies between the thumb and the side of the first finger. One tip of the star points to the hand
            for tag, r, shots in (('cut', .066, (4, 6)), ('show', .114, (1,))):
                p = Q.paper_star('paper_in_hand_' + tag, r, 4, .006)
                lean = rad(13 if tag == 'cut' else 8)  # it lies on the first finger and leans to us
                c_, s_ = math.cos(lean), math.sin(lean)
                M = Matrix(((0, -s_, c_), (1, 0, 0), (0, c_, s_))).to_4x4()
                M.translation = Vector((tip - A(.0112, 0, 0)) * dress.HAND['mum'] - A(-s_, 0, c_) * (r * .80))
                self._in_hand(p, a, 'mum_hold', 'L', M)
                show(p, *shots)
            self._second('mum', 'mum_hold', 'L', 'fist', (-.34, -.88, -.30), (.02, -.32, 1.))
            h = self._second('mum', 'mum_hold', 'R', 'fist', (.40, -.86, -.28), (-.05, -.32, 1.))
            s = Q.scissors('scissors_down', 3.)
            own = h.matrix_world.to_3x3().inverted()
            d = unit(A(own @ Vector((.80, -.22, .52))))
            M = Matrix((axis(d, A(own @ Vector((-.20, -.62, .76)))) * 1.22).tolist()).to_4x4()
            M.translation = own @ Vector((.105, -.110, .012))  # the handles are in the fist, the blades look out over the paper
            s.parent, s.matrix_basis = h, M
            show(s, 6)
            for o in [s] + list(s.children_recursive): key(o, 'hide_render', 6, self.LATER, how='CONSTANT')
        if 'boy' in self.people:
            h = self._second('boy', 'boy_hold', 'R', 'rest', (.62, -.74, -.24), (-.10, -.30, 1.))
            p = Q.pencil('pencil_down', .150)
            own = h.matrix_world.to_3x3().inverted()
            d = unit(A(own @ Vector((-.78, .62, .03))))  # it lies on the sheet, the tip looks out below the fingers
            R = axis(d, A(own @ Vector((0, 0, 1.))))
            M = Matrix(np.stack([R[:, 0], -R[:, 2], R[:, 1]], 1).tolist()).to_4x4()
            M.translation = own @ Vector((.125, -.105, -.030))
            p.parent, p.matrix_basis = h, M
            show(p, 6)
            key(p, 'hide_render', 6, self.LATER, how='CONSTANT')

    DOWN = 257  # in the last shot the hands come down on the table here
    LATER = [(251, 1.), (DOWN, 0.)]

    def _second(self, who, pose_, side, grip, along, back):
        """Another shape of a hand for the end of the last shot: the hand and what it holds change places with it in the fast move down to the table."""
        import hands
        a, J = self.people[who], W.POSE[pose_]
        first = a.hand[(pose_, side)]
        turn = lambda y, z: np.stack([np.cross(unit(A(y)), unit(A(z) - unit(A(y)) * (A(z) @ unit(A(y))))), unit(A(y)), unit(A(z) - unit(A(y)) * (A(z) @ unit(A(y))))], 1)
        R = turn(along, back)
        arm = (R.T @ unit(A(J['elbow_' + side]) - A(J['wrist_' + side]))) * (A(-1, 1, 1) if side == 'R' else 1)
        h = hands.hand(f'{pose_}_second_{side}', grip, side, dress.HAND[who], dress.look('skin ' + who), dress.SKIN[who], arm=arm)
        for o in [first] + list(first.children_recursive): key(o, 'hide_render', 6, [(251, 0. if not o.name.startswith('paper_in_hand_show') else 1.), (self.DOWN, 1.)], how='CONSTANT')
        h.parent = first
        h.matrix_basis = Matrix((turn(*dress.GRIPS[pose_][side][1:]).T @ R).tolist()).to_4x4()
        show(h, 6)
        key(h, 'hide_render', 6, self.LATER, how='CONSTANT')
        bpy.context.view_layer.update()
        return h

    # ---------- lights and tinsel on Dad ----------
    DAD = (1388, 360)  # where his eyes are in the wide view
    SIT = .80  # size of Dad in the wide shots. With this share his waist, hands and heels stand right on the floor of the room

    def wound(self):
        a = self.people['dad']
        p, _, q = dress.LAST['dad_sit_sweater']
        part = dress.LAST['dad_sit_part']
        jp, _, jq = dress.LAST['dad_sit_jeans']
        top, trunk, legs = decor.tree(p, q), decor.tree(p, q[part == 0]), decor.tree(jp, jq)
        down = lambda x, y: A(top.ray_cast(Vector((x, y, 0.)), Vector((0, 0, -1.)))[0]) + A(0, 0, .006)
        def front(x, z):
            hit = top.ray_cast(Vector((x, -.7, z)), Vector((0, 1., 0)))[0]
            return A(hit) + A(0, -.006, 0) if hit else A(x, .02, z)  # between arm and body it hangs free
        # four loose loops: over the shoulders like a necklace, from the left shoulder down to his right side, round the belly and the left arm, and low over the waist
        rows = [[down(-.150, .13), down(-.162, .06), down(-.168, .01), front(-.160, -.255), front(-.105, -.315), front(-.03, -.350), front(.07, -.345), front(.150, -.300), front(.200, -.240), down(.205, .02), down(.200, .10)],
                [A(.310, .13, -.34), A(.315, .06, -.335), front(.262, -.335), front(.170, -.355), front(.070, -.400), front(-.030, -.450), front(-.110, -.515), front(-.150, -.585), front(-.150, -.660)],
                [A(-.300, .24, -.43), A(-.320, .16, -.435), front(-.262, -.455), front(-.180, -.500), front(-.060, -.520), front(.060, -.550), front(.170, -.560), front(.265, -.535), front(.335, -.490), A(.420, .11, -.440), A(.410, .20, -.41)],
                [A(-.335, .26, -.60), A(-.350, .19, -.605), front(-.290, -.615), front(-.190, -.635), front(-.060, -.655), front(.070, -.650), front(.190, -.630), front(.300, -.610), front(.385, -.600), A(.470, .10, -.60), A(.460, .20, -.60)]]
        soft = np.ones(13) / 13
        smooth = lambda v: np.concatenate([v[:6], np.stack([np.convolve(v[:, i], soft, 'valid') for i in range(3)], -1), v[-6:]])
        out = lambda v: unit(np.stack([v[:, 0] - .035, v[:, 1] - .055, np.full(len(v), .04)], -1))
        self.glows, lit = [], []
        obs, spots = [], []
        for i, row in enumerate(rows):
            line = decor.outside(smooth(decor.outside(curve(row, 200), [top], .006)), [top], .006)
            more, spots2 = Q.lights(f'dad_lights_{i}', line, out, gap=.088 if i else .074, seed=21 + i, n=260, wire=.0032, size=1.08, start=i or 3, colors=BULBS)
            obs, spots = obs + more, spots + spots2
        for o in obs: a.follow(o, 'dad_sit')
        show_ = lambda os_, *s: [show(o, *s) for o in os_]
        show_(obs, 4, 5, 6)
        self.glows += obs
        lit += spots
        # over the legs, only in the wide views
        way = [(-.24, .03), (-.27, -.20), (-.24, -.36), (-.15, -.50), (-.05, -.60), (.05, -.62), (.15, -.54), (.24, -.40), (.36, -.34), (.43, -.48), (.38, -.68), (.25, -.78), (.10, -.86), (-.06, -.90), (-.22, -.84), (-.36, -.70), (-.48, -.58), (-.54, -.74)]
        line = decor.lay(way, [legs], dress.FLOOR['dad_sit'], pull=.88, soft=17)
        obs, spots = Q.lights('leg_lights', line, lambda v: np.tile(A(0, -.35, 1.), (len(v), 1)), gap=.140, seed=22, n=700, wire=.0030, size=1.05, colors=BULBS)
        for o in obs: a.follow(o, 'legs')
        self._low(obs)
        self.glows += obs
        self.leg_spots, self.chest_spots = spots, lit
        # tinsel across the lap, and a loop from shin to shin along the floor
        M = self._sit_world().inverted()
        own = lambda f, u, v, z: A(M @ Vector(at(f, u, v, z=z)))
        f0 = dress.FLOOR['dad_sit']
        q1 = [own(120, 950, 788, .035)[:2], own(120, 1030, 774, .035)[:2], own(120, 1120, 772, .035)[:2], (-.52, .24), (-.40, .08), (-.25, -.13), (-.10, -.19), (.04, -.21), (.18, -.17), (.30, -.18), (.40, -.10), (.44, .02)]
        t1 = decor.lay(q1, [legs, trunk], f0, up=.032, pull=.92)
        near_ = own(120, 1400, 1040, .03)[1] + .98  # how far the loop comes to the camera
        way = np.linspace(.08, .92, 7) * math.pi
        q2 = [(-.66, -.92), (-.54, -.96)] + [(-.13 - .33 * math.cos(v), -.98 + near_ * math.sin(v) ** .8) for v in way] + [(.27, -1.0), (.36, -.92)]
        t2 = decor.lay(q2, [legs], f0, up=.032, pull=.4)
        for name, line, seed in (('lap_tinsel', t1, 31), ('loop_tinsel', t2, 32)):
            obs = Q.tinsel(name, None, line=line, r=.046, per=26000, seed=seed, width=.0011)
            for o in obs: a.follow(o, 'legs')
            self._low(obs)
        # the close shot: tinsel round the shoulders
        ring = [(.05, .19, -.13), (.14, .09, -.140), (.165, -.02, -.180), (.140, -.085, -.255), (.05, -.125, -.325), (-.08, -.12, -.345), (-.21, -.02, -.315), (-.25, .14, -.29), (-.08, .25, -.30), (.16, .25, -.30), (.33, .13, -.30), (.34, -.02, -.330), (.22, -.10, -.375), (.06, -.14, -.400), (-.10, -.13, -.415), (-.24, -.04, -.44)]
        line = decor.outside(curve(ring, 260), [top], .026)
        k = np.ones(9) / 9
        line = np.stack([np.convolve(np.pad(line[:, i], 4, 'edge'), k, 'valid') for i in range(3)], -1)
        obs = Q.tinsel('shoulder_tinsel', None, line=line, r=.046, per=24000, seed=33, width=.0011)
        for o in obs: a.follow(o, 'dad_sit')
        show_(obs, 5)
        self._bulb_lamps()

    def _low(self, obs):
        """Things on his legs. At the start of the pull the lens is between them and his face, so they come in with the fast part of the move."""
        for o in obs:
            show(o, 4, 6)
            key(o, 'hide_render', 4, [(85, 1.), (91, 0.)], how='CONSTANT')

    def _bulb_lamps(self):
        """Every bulb has a small real lamp, so its colour falls on the wool, the jeans and the rug. The glass itself only looks bright."""
        a, tint = self.people['dad'], dict(red=(1., .10, .04), green=(.30, .85, .20), blue=(.22, .40, .95), yellow=(1., .55, .12))
        self.bulb_lamps = []
        for spots, bone, shots in ((self.chest_spots, 'chest', (5, 6)), (self.leg_spots, 'hips', (6,))):
            for i, (p, color) in enumerate(spots):
                d = bpy.data.lights.new(f'Bulb lamp {bone} {i}', 'POINT')
                d.color, d.shadow_soft_size, d.energy = tint[color], .010, 0.
                o = L.link(bpy.data.objects.new(d.name, d))
                out = unit(A(p) - A(.035, .055, p[2])) if bone == 'chest' else A(0, -.2, 1.)
                rig.on_bone(o, a.rig, bone, Matrix.Translation(Vector(A(p) + out * .016)))
                o.visible_camera = o.visible_glossy = False
                show(o, *shots)
                self.bulb_lamps.append(d)

    def shine(self, shot, keys):
        """Brightness of the string: 0 off, 1 full."""
        if not isinstance(keys, list): keys = [(SHOTS[shot][0], keys)]
        for o in self.glows:
            if 'glow' in o: key(o, '["glow"]', shot, [(f, v * 11.) for f, v in keys])
        for d in self.bulb_lamps: key(d, 'energy', shot, [(f, v * .42) for f, v in keys])
        key(dress.look('dad').node_tree, 'nodes["Lit"].outputs[0].default_value', shot, [(f, v * .9 if v > .1 else 0.) for f, v in keys])

    def _sit(self, shot):
        put(self.people['dad'].rig, shot, at(120, *self.DAD, y=3.79 * self.SIT), -4, self.SIT)

    def _sit_world(self):
        """Dad's person space in the world while he sits."""
        return Matrix.LocRotScale(Vector(at(120, *self.DAD, y=3.79 * self.SIT)), Matrix.Rotation(rad(-4), 3, 'Z').to_quaternion(), Vector((self.SIT,) * 3))

    # ---------- small things of the set ----------
    def bits(self):
        r = self.set
        z = stage.ROOM['tablez'] + .002
        r['star'] = Q.star('star', .105)
        r['box'] = Q.box()
        r['car'] = Q.car()
        r['drawing'] = Q.drawing()
        r['papers'] = [Q.paper_star(f'paper_star_{i}', s, i + 1, .004) for i, s in enumerate((.075, .085, .060, .070))]
        show(r['star'], 4, 5, 6)
        show(r['box'], 1, 4, 6)
        show(r['car'], 1, 4)
        r['red_sheet'] = Q.sheet('red_sheet', .34, .22, Q.felt(), wave=.002, seed=9)  # the rest of the paper that she cuts from
        show(r['red_sheet'], 4, 6)
        for o in [r['drawing']] + r['papers']: show(o, 1, 4, 6)
        lean, yaw = 2.7, 6.4  # the lens of the wide shots is as high as the table: its top leans a little to the lens, so one sees what lies on it. The table is turned like the two people behind it
        edge = {4: at(120, 700, 556, y=4.2), 6: at(120, 711, 556, y=4.2)}  # the right front corner of its top
        plane = Matrix.Rotation(rad(yaw), 3, 'Z') @ Matrix.Rotation(rad(lean), 3, 'X')
        for s, p in edge.items(): put(r['table'], s, p + A(0, 0, .37 * math.sin(rad(lean)) - stage.ROOM['tablez']), yaw)
        for o in r['table'].children_recursive:
            if o.name.split('.')[0] in ('table_top', 'table_apron'):
                for s in SHOTS: key(o, 'rotation_euler', s, [(SHOTS[s][0], (lean if s in (4, 6) else 0., 0., 0.))], deg=True)

        def lay(o, s, u, v, turn=0., size=None, up=.003):
            """Lays a thing on the table top where the look through a picture point meets it."""
            lens, n = A(stage.VIEWS[120][:3]), A(plane.col[2])
            way = at(120, u, v, d=1.) - lens
            put(o, s, lens + way * (((edge[s] - lens) @ n) / (way @ n)) + n * up, tuple(math.degrees(q) for q in (plane @ Matrix.Rotation(rad(turn), 3, 'Z')).to_euler()), size)
        # shot 1
        put(r['car'], 1, at(0, 1100, 1125, z=0.), 28, 1.55)
        for o, (u, v), t in zip(r['papers'], ((262, 742), (95, 722), (150, 735), (30, 760)), (20, 100, 200, 50)): put(o, 1, at(0, u, v, z=z), t)
        put(r['drawing'], 1, at(0, 606, 712, z=z), 4, 1.)
        # the wide shots: the box lies on its side, the open side looks to the penguin
        turn = spin((0, 0, -1.), (.375, .927, 0), (.927, -.375, 0))
        for o in r['box'].children:  # the two outer flaps are pressed short on the floor
            flap = {'box_flap_left': (.44, 1, -4., (-Q.BOX[0] / 2, 0, Q.BOX[2])), 'box_flap_right': (.44, 1, 5.5, (Q.BOX[0] / 2, 0, Q.BOX[2])), 'box_flap_back': (.50, 0, -17., (0, Q.BOX[1] / 2, Q.BOX[2]))}.get(o.name.split('.')[0])
            if flap:  # length, axis, degrees and fold line. The far one stands off its wall and catches the window light
                for s in SHOTS:
                    k, turn_ = (flap[0], flap[2]) if s in (4, 6) else (1., 0.)
                    e = [0., 0., 0.]
                    e[flap[1]] = turn_
                    c = Vector(flap[3])
                    key(o, 'scale', s, [(SHOTS[s][0], (1., 1., k))])
                    key(o, 'rotation_euler', s, [(SHOTS[s][0], tuple(e))], deg=True)
                    key(o, 'location', s, [(SHOTS[s][0], tuple(c - Matrix.Rotation(rad(turn_), 3, 'XYZ'[flap[1]]) @ Vector((c[0], c[1], c[2] * k))))])
        for o in r['box'].children:  # a worn box: when it lies there, its upper side stands higher at the back
            o.shape_key_add(name='Basis')
            c = np.array([v.co for v in o.data.vertices])
            c[:, 0] -= .037 * np.clip(c[:, 1] / Q.BOX[1] + .5, 0, 1) * np.clip(.5 - c[:, 0] / Q.BOX[0], 0, 1)
            o.shape_key_add(name='bulge').data.foreach_set('co', c.ravel())
            for s in SHOTS: key(o.data.shape_keys, 'key_blocks["bulge"].value', s, [(SHOTS[s][0], float(s in (4, 6)))])
        k = A(.785, .930, .785)  # it is a little smaller here than in Dad's arms
        R = A(np.stack([(0, 0, -1.), (.375, .927, 0), (.927, -.375, 0)], 1))
        for s, corner in ((4, at(120, 411, 985, z=0.)), (6, at(120, 352, 981, z=0.))):  # the lower corner that is next to the lens stands on this place of the rug
            put(r['box'], s, corner + A(0, 0, .010) - R @ (A(Q.BOX[0] / 2, -Q.BOX[1] / 2, Q.BOX[2]) * k), turn)
            key(r['box'], 'scale', s, [(SHOTS[s][0], tuple(k))])
            for o, (u, v), t in zip(r['papers'], ((190, 551), (238, 548), (298, 551), (166, 553)) if s == 4 else ((226, 552), (268, 548), (352, 550), (196, 553)), (10, 80, 150, 220)): lay(o, s, u, v, t, up=.005)
            lay(r['red_sheet'], s, 118 if s == 4 else 152, 549, -7, 1.15)
            lay(r['drawing'], s, 505 if s == 4 else 568, 546, 2, 1.35)
        put(r['car'], 4, at(120, 780, 783, z=0.), 62, 1.55)  # it still stands on the rug, behind the penguin's foot
        # warm light that falls through the open side into the box. It touches only the box
        lamp = L.area('Box warm', (.05, 1.60, .80), (-.55, 2.60, .16), .45, 4.5, 3700)
        only = bpy.data.collections.new('Box only')
        for o in r['box'].children:
            if not o.name.startswith(('box_front', 'box_tape')): only.objects.link(o)
        lamp.light_linking.receiver_collection = only
        lamp.visible_glossy = False
        show(lamp, 4, 6)
        # late sun lies on the far flap
        sun = L.area('Flap sun', (-.10, 1.45, .95), (-.45, 2.64, .15), .30, 60, 4000)
        flap_ = bpy.data.collections.new('Far flap only')
        for o in r['box'].children:
            if o.name.startswith('box_flap_back'): flap_.objects.link(o)
        sun.light_linking.receiver_collection = flap_
        sun.visible_glossy = False
        show(sun, 4, 6)
        self.spill = {}
        rows = {4: [('red', 430, 883), ('red', 420, 902), ('red', 475, 883), ('red', 513, 893), ('gold', 540, 883), ('silver', 583, 891), ('red', 632, 911), ('red', 680, 902), ('red', 507, 945), ('red', 639, 958), ('red', 735, 941), ('silver', 751, 1013), ('gold', 473, 930), ('gold', 553, 997)],
                6: [('red', 378, 880), ('red', 367, 903), ('red', 428, 879), ('red', 458, 888), ('silver', 517, 887), ('red', 581, 895), ('red', 475, 953), ('red', 415, 983), ('red', 666, 954), ('red', 754, 956), ('gold', 437, 931), ('gold', 555, 996), ('gold', 754, 1012), ('silver', 674, 1014)]}
        for s, balls in rows.items():
            rng = np.random.default_rng(50 + s)
            for i, (kind, u, v) in enumerate(balls):
                o = Q.ball(f'ball_{s}_{i}', kind, .029)
                put(o, s, at(120, u, v, z=.034 if v < 970 else .030), rng.uniform(40, 130, 3) * rng.choice([-1, 1], 3))
                show(o, s)
            a, b = (at(120, u, v, z=.036) for u, v in (((428, 908), (606, 952)) if s == 4 else ((383, 900), (580, 950))))
            g = [a + (b - a) * t + A(0, .03 * math.sin(9 * t + s), .012 * math.cos(7 * t)) for t in np.linspace(0, 1, 6)]
            for o in Q.tinsel(f'fir_garland_{s}', g, r=.035, per=27000, seed=60 + s, mat=Q.tinsel_mat('Fir garland', '#2f7443', .42), n=80, width=.0008, bend=.18, lean=.22, core='#23331f'): show(o, s)

    # ---------- shots ----------
    def shot1(self):
        m, b, w = self.people.get('mum'), self.people.get('boy'), self.people.get('walker')
        if m:
            put(m.rig, 1, at(0, 226, 254, y=5.10), 4)
            pose(m.rig, 'head', 1, [(0, (27, 3, -2)), (9, (28, 4, -1)), (17, (27, 5, -2))])
            pose(m.rig, 'neck', 1, [(0, (8, 0, 0))])
            pose(m.rig, 'chest', 1, [(0, (4, 0, 0)), (17, (5, 0, 0))])
            face(m.head, 1, look_z=-9, lid=.36, smile=.55, narrow=.22, brow_in=-.35, brow_up=.20, look_x=-2)
            for t in 'LR':  # she holds the paper star up in front of her
                c = m.hand[('mum_hold', t + 'c')]
                key(c, 'location', 1, [(0, tuple(A(list(c['home'])) + A(.010 if t == 'L' else -.023, -.06, .134)))])
                key(c, 'rotation_euler', 1, [(0, (22, 0, 0))], deg=True)  # the hands turn, so that we see the star
        if b:
            put(b.rig, 1, at(0, 618, 470, y=4.98), -4)
            pose(b.rig, 'head', 1, [(0, (31, 3, 1)), (17, (32, 4, 1))])
            pose(b.rig, 'neck', 1, [(0, (9, 0, 0))])
            face(b.head, 1, look_z=-9, lid=.34, smile=.55, brow_in=-.35, brow_up=.05, cheek=.35)
            for t in 'LR':  # his hands lie on the table
                c = b.hand[('boy_hold', t + 'c')]
                key(c, 'location', 1, [(0, tuple(A(list(c['home'])) + A(0, 0, .100)))])
        if hasattr(self, 'pip'): self._bird1()
        if self.set and self.people.get('dad'): self.shine(1, .24)
        if w: self._trip(w)

    def _bird1(self):
        b = self.pip
        x, y = at(0, 1035, 985, z=0.)[:2]
        k, way = 1.12, -28.  # he stands turned to the table and looks back at the lens
        put(b.root, 1, (x, y + .06, 0.), (0., -3., way), k)
        for t, s in (('L', 1), ('R', -1)): put(b.foot[t], 1, (x + s * .078 * k * math.cos(rad(way)), y + .02 + s * .078 * k * math.sin(rad(way)), 0.), s * 12 + way, k)
        pose(b.rig, 'head', 1, [(0, (21, 12, 0)), (8, (21, 14, 0)), (17, (20, 18, 1))])
        pose(b.rig, 'neck', 1, [(0, (2, 4, 0))])
        for t in 'LR': self._flip(1, t, 2, 5)
        self._look(1, look_z=-4)

    BIG = 1.17  # the walking Dad is nearer to the lens than his feet suggest

    def _trip(self, w):
        """Dad walks with the box in his arms. His left foot slides away to the right, he tips back and drops toward the lens, to the place where he sits later. All places are picture points of our own plan, at a depth."""
        frames = np.arange(0, 18)
        a, b = A(stage.VIEWS[0]), A(stage.VIEWS[17])

        def spot(f, u, v, y):  # the camera turns a little, so every frame has its own view
            c = a + (b - a) * f / 17
            way = stage._axes(tuple(c)) @ Vector(((u - 960) / c[5], (540 - v) / c[5], -1.))
            return A(c[:3]) + A(way) * (y - c[1]) / way.y
        line = lambda rows: through([(f, tuple(spot(f, u, v, y))) for f, u, v, y in rows], frames)
        turn = lambda t, z: Matrix.Rotation(rad(z), 3, 'Z') @ Matrix.Rotation(rad(t), 3, 'Y')
        # hips, and how far the body tips: below 0 the head goes to the left
        big = self.BIG
        hip = line([(0, 1356, 296, 4.92), (2, 1398, 292, 4.87), (4, 1448, 290, 4.83), (6, 1515, 312, 4.79), (7, 1580, 325, 4.75), (8, 1650, 370, 4.69), (9, 1738, 455, 4.60), (10, 1820, 705, 4.46), (11, 1935, 1040, 4.30), (12, 2060, 1350, 4.15), (13, 2180, 1650, 4.0), (17, 2500, 2200, 3.6)])
        tip = through([(0, 1.), (2, 0.), (4, -4.), (5, -7.), (6, -9.), (7, -12.), (8, -16.), (9, -24.), (10, -31.), (12, -32.), (17, -30.)], frames)[:, 0]
        yaw = np.interp(frames, [0, 8, 17], [14., 8., 0.])
        M = [Matrix.LocRotScale(Vector(h) - turn(t, z) @ Vector((0, .07, -.68)) * big, turn(t, z), Vector((big,) * 3)) for h, t, z in zip(hip, tip, yaw)]
        key(w.rig, 'scale', 1, [(0, (big,) * 3)])
        each = lambda ob, path, v, **kw: key(ob, path, 1, [(int(f), tuple(float(i) for i in q)) for f, q in zip(frames, v)], how='LINEAR', **kw)
        each(w.rig, 'location', [m.translation for m in M])
        each(w.rig, 'rotation_euler', np.stack([0 * tip, tip, yaw], -1), deg=True)
        # ankles: the right one stands until the body pulls it, the left one steps and slides
        feet = dict(R=line([(0, 1212, 908, 5.13), (2, 1212, 908, 5.13), (4, 1300, 950, 4.93), (6, 1405, 985, 4.62), (7, 1597, 1012, 4.40), (8, 1800, 1030, 4.16), (9, 2040, 1035, 3.94), (10, 2350, 1020, 3.80), (11, 2650, 1010, 3.64), (13, 3050, 1000, 3.3)]),
                    L=line([(0, 1520, 1000, 4.58), (2, 1590, 1005, 4.58), (4, 1765, 1022, 4.52), (6, 1925, 1036, 4.42), (7, 2070, 1008, 4.39), (8, 2260, 945, 4.30), (9, 2480, 890, 4.18), (10, 2700, 855, 4.02), (11, 2920, 850, 3.80), (13, 3260, 850, 3.45)]))
        for t, v in feet.items():
            each(w.foot[t], 'location', [m.inverted() @ Vector(q) for m, q in zip(M, v)])
            key(w.foot[t], 'rotation_euler', 1, [(0, (0, 0, 0)), (3, (0, 0, 0)), (6, (18 if t == 'R' else -22, 0, 0)), (10, (-20, 0, 0))], deg=True)
            # the knees bend toward the lens, also when the legs swing away
            k, n = w.rig.pose.bones['shin_' + t].constraints[0], L.link(bpy.data.objects.new('walker_knee_' + t, None))
            rest = w.rig.data.bones['shin_' + t].head_local
            n.location, k.pole_target = rest + Vector((0, -.6, 0)), n
            def ahead(deg):
                k.pole_angle = rad(deg)
                bpy.context.view_layer.update()
                return w.rig.evaluated_get(bpy.context.evaluated_depsgraph_get()).pose.bones['shin_' + t].head.y
            ahead(min((-90, 0, 90, 180), key=ahead))
            side = Vector((.088 if t == 'L' else -.088, .065, -.730))
            mid_ = [(A(m @ side) + q) / 2 for m, q in zip(M, v)]
            each(n, 'location', [q + (A(a[:3]) - q) * .30 for q in mid_])
        # the box: its front looks to the lens. The hands hold its two sides low, then they open and the box flies on
        box, k = self.set['box'], (1.36, .80, 1.36)
        mid = line([(0, 1543, 101, 4.54), (2, 1554, 88, 4.50), (4, 1632, -35, 4.40), (6, 1652, -47, 4.34), (7, 1702, -52, 4.32), (8, 1741, -41, 4.28), (9, 1925, 50, 4.22), (10, 2060, 250, 4.14), (11, 2290, 540, 4.02), (12, 2560, 900, 3.90), (17, 3400, 2200, 3.4)])
        ang = through([(0, (9, 1, 8)), (4, (9, -2, 8)), (6, (8, -4, 5)), (7, (8, -6, 1)), (8, (8, -10, -5)), (9, (9, -19, -14)), (10, (11, -23, -20)), (13, (20, -32, -22)), (17, (30, -50, -10))], frames)
        W_, D_, H_ = (v * q for v, q in zip(Q.BOX, k))
        B = [Matrix.LocRotScale(Vector(m), Matrix.Rotation(rad(e[2]), 3, 'Z') @ Matrix.Rotation(rad(e[1]), 3, 'Y') @ Matrix.Rotation(rad(e[0]), 3, 'X'), None) for m, e in zip(mid, ang)]
        low = [m @ Matrix.Translation((0, 0, -H_ / 2)) for m in B]  # its own origin is in the bottom
        each(box, 'location', [m.translation for m in low])
        each(box, 'rotation_euler', ang, deg=True)
        key(box, 'scale', 1, [(0, k)])
        free = dict(R=line([(0, 1300, 300, 4.7), (8, 1470, -40, 4.28), (9, 1440, 30, 4.22), (10, 1492, 190, 4.12), (11, 1586, 350, 4.0), (12, 1712, 575, 3.88), (13, 1828, 800, 3.75), (17, 2150, 1700, 3.3)]), L=line([(0, 1800, 300, 4.7), (9, 1690, 210, 4.18), (10, 1590, 250, 4.10), (11, 1650, 370, 3.98), (12, 1772, 590, 3.86), (13, 1890, 815, 3.73), (17, 2200, 1720, 3.3)]))  # both hands go up before his face
        for t, s in (('R', -1), ('L', 1)):
            c = w.hand[('dad_walk', t + 'c')]
            v = []
            for f, m, q in zip(frames, M, low):
                hold = q @ Vector((-W_ / 2 - .078, .165 - D_ / 2, .100) if t == 'R' else (W_ / 2 + .012, .075 - D_ / 2, -.030))  # the right palm lies on the side of the box with the fingers under the edge, the left one carries it from below
                v.append(m.inverted() @ hold.lerp(Vector(free[t][f]), float(ease(7.7, 9.1, f) if t == 'R' else ease(8.6, 10., f))))
            each(c, 'location', v)
        show(w.rig, 1)
        d = self.people['dad']  # his own head comes along: it is in the picture for some frames of the fall
        each(d.rig, 'location', [m.translation for m in M])
        each(d.rig, 'rotation_euler', np.stack([0 * tip, tip, yaw], -1), deg=True)
        key(d.rig, 'scale', 1, [(0, (big,) * 3)])
        pose(d.rig, 'head', 1, [(0, (8, 10, 0)), (7, (0, 12, -4)), (10, (-10, 10, -26)), (17, (-14, 10, -26))])  # his raised arms hide the head
        face(d.head, 1, jaw=[(0, .1), (6, .1), (9, .8)], lid=[(0, 0.), (9, -.5)], brow_up=[(0, 0.), (9, .7)])
        for s in (2, 3): put(d.rig, s, at(120, *self.DAD, y=3.79 * self.SIT), -4, self.SIT)
        self._drag(low, spot, feet, (W_, D_, H_))

    def _drag(self, box, spot, feet, size):
        """Tinsel and lights that hang from the box down over his slippers to the floor behind the penguin. A loose string: the box pulls it, the rest falls by itself."""
        frames = list(range(0, 14))
        w, d, h = size
        far = [m @ Vector((w * .53, -d * .50, h * 1.0)) for m in box]
        between_ = lambda v, t: A(v[int(t)]) + (A(v[min(int(t) + 1, 17)]) - A(v[int(t)])) * (t - int(t))
        # when the box flies up, the string slips off it and is pulled away to the right, so it runs tight and low before his shins
        frames_ = np.arange(0, 18)
        drop = through([(f, tuple(spot(f, u, v, y))) for f, u, v, y in ((0, 1900, 200, 4.25), (3, 1920, 250, 4.2), (4, 1960, 360, 4.15), (5, 2090, 520, 4.12), (6, 2380, 760, 4.10), (7, 2800, 960, 4.05), (8, 3120, 1010, 4.0), (9, 3420, 1010, 3.95), (13, 4300, 1010, 3.7), (17, 4600, 1010, 3.5))], frames_)
        pin = lambda t: between_(far, min(max(t, 0.), 17.)) * float(1 - ease(3., 6., t)) + between_(drop, min(max(t, 0.), 17.)) * float(ease(3., 6., t))
        ball = lambda s, up, r: lambda t: (between_(feet[s], min(max(t, 0.), 17.)) + A(0, -.03, up), r * self.BIG)
        toe = lambda t: ball('R', .12, 0.)(t)[0] + A(-.02, -.13, 0)  # the string goes round the ankle of his back foot, so this foot pulls the tail along
        a, b = pin(0), toe(0)  # it sags between the box and his right slipper, the end lies on the rug
        first = [a, *(a + (b - a) * t - A(-.05, .52, .42) * 4 * t * (1 - t) for t in (.25, .5, .75)), b, b + A(-.16, .05, -.05), b + A(-.36, .12, -.06), b + A(-.62, .20, -.06), b + A(-.92, .32, -.06)]  # the tail lies on the rug behind the penguin
        form = decor.hang(pin, first, frames, n=110, thick=.045, round_=(ball('R', -.02, .085), ball('L', .10, .060), ball('L', .26, .070)), hook=(0., toe))

        def timing(ob):
            for i in range(1, len(frames)):
                key(ob.data.shape_keys, f'key_blocks["{i}"].value', 1, [(f, 1. if j == i else 0.) for j, f in enumerate(frames)] + [(17, 1. if i == len(frames) - 1 else 0.)], how='LINEAR')
        obs = decor.morph([Q.tinsel(f'drag_tinsel_{t}', form[t], r=.062, count=24000, seed=41, n=300, width=.0020) for t in frames], 'drag', timing)
        to_us = lambda p: np.tile(A(.45, -1., .1), (len(p), 1))
        obs += decor.morph([Q.lights(f'drag_lights_{t}', form[t] + A(.040, -.036, .012), to_us, count=22, seed=42, wire=.0038, size=1.50, colors=('green', 'yellow', 'blue', 'yellow', 'red'))[0] for t in frames], 'drag', timing)
        for o in obs:
            show(o, 1)
            if 'glow' in o: key(o, '["glow"]', 1, 2.6)
            key(o, 'hide_render', 1, [(0, 0.), (12, 1.)], how='CONSTANT')  # it is out of the picture by then

    def shot2(self):
        toss.build()
        for o in self.lamps.values():
            if o.type == 'LIGHT': show(o, 1, 3, 4, 5, 6)

    def shot3(self):
        m, b = self.people.get('mum'), self.people.get('boy')
        if m:
            put(m.rig, 3, at(53, 504, 281, y=4.78), 6)
            pose(m.rig, 'neck', 3, [(53, (-2, 13, 0)), (63, (2, 12, 0))])
            pose(m.rig, 'head', 3, [(53, (-3, 32, 8)), (57, (-2, 32, 8)), (63, (6, 28, 4)), (70, (8, 27, 1)), (84, (9, 27, 1))])
            face(m.head, 3, lid=[(53, .10), (57, .12), (59, .42), (61, .16), (65, .02), (84, .03)],
                 jaw=[(53, .07), (57, .08), (63, .21), (70, .25), (84, .24)], brow_in=[(53, -.30), (58, -.30), (65, -.05), (84, -.05)], brow_up=[(53, .32), (58, .32), (65, .55), (84, .50)], lip_up=[(53, .12), (66, .22)], narrow=[(53, .05), (66, .24)], lip_down=[(53, .15), (66, .30)])
        if b:
            put(b.rig, 3, at(53, 1259, 536, y=4.75), 6)
            pose(b.rig, 'neck', 3, [(53, (-4, 11, 0)), (58, (-4, 11, 0)), (68, (1, 12, 5))])
            c = b.hand[('boy_rest', 'Rc')]
            key(c, 'location', 3, tuple(A(list(c['home'])) + A(.0125, 0, .014)))
            pose(b.rig, 'head', 3, [(53, (-9, 30, 12)), (57, (-8, 30, 12)), (64, (0, 31, 4)), (70, (3, 32, -1)), (84, (4, 32, -1))])
            face(b.head, 3, lid=[(53, -.10), (58, -.02), (60, .30), (62, -.08), (66, -.30), (84, -.26)],
                 jaw=[(53, .075), (58, .10), (64, .26), (70, .31), (84, .30)], brow_up=[(53, .20), (66, .55)], brow_in=[(53, .06), (66, .30)], narrow=[(53, .06), (66, .26)], lip_up=[(53, .15), (66, .05)], lip_down=[(53, .05), (66, .20)])

    def _gazes(self):
        """In shot 3 Mum and the Boy look at the same thing: first the decorations high in the air, then Dad on the floor. In shot 4 they look at Dad."""
        for k, small in (('mum', .93), ('boy', .90)):  # in the wide views their heads are a little smaller beside the bodies
            if k in self.people:
                for s in SHOTS: key(self.people[k].rig, 'pose.bones["head"].scale', s, [(SHOTS[s][0], (small if s in (4, 6) else 1.,) * 3)])
        near = at(53, 1256, 514, y=4.75)
        high, low = near + A(1.50, -1.45, .95), near + A(1.75, -1.20, -.05)
        if 3 in self.shots:  # the small lamp for the eyes hangs where the iris mirrors it to the lens, a little over the pupil
            b, eye, lens = bpy.data.objects['Eye spark 3'], at(53, 860, 420, y=4.76), A(stage.VIEWS[53][:3])
            rows = []
            for f, goal in ((53, high), (57, high), (61, low), (84, low)):
                g, v = unit(unit(goal - eye) + A(-.03, 0, -.09)), unit(lens - eye)
                rows.append((f, eye + (2 * (g @ v) * g - v) * 3.2))
            key(b, 'location', 3, [(f, tuple(p)) for f, p in rows])
            key(b, 'rotation_euler', 3, [(f, tuple(math.degrees(q) for q in Vector(eye - p).to_track_quat('-Z', 'Y').to_euler())) for f, p in rows], deg=True)
        for k in ('mum', 'boy'):
            a = self.people.get(k)
            if a is None or not set(self.shots) & {3, 4}: continue
            flush(a.rig)
            if 3 in self.shots: meet(a, 3, [(53, high), (57, high), (61 if k == 'boy' else 60, low), (70, low), (84, low)])
            if 4 in self.shots: meet(a, 4, [(85, at(120, *self.DAD, y=3.79 * self.SIT) + A(.6, .5, 0))])  # a little past him, so the eyes turn as far as in the upload

    # what Mum and the Boy show in the wide view until they laugh
    STARE = dict(mum=dict(look_x=23, look_z=0, lid=-.08, jaw=.30, brow_up=.45, brow_in=.12, narrow=.20, lip_up=.12, lip_down=.05, smile=-.18, frown=.25), boy=dict(look_x=22, look_z=0, lid=-.15, jaw=.34, brow_up=.35, brow_in=.16, narrow=-.10, lip_up=.02, lip_down=-.25, smile=-.08, frown=.22))

    @staticmethod
    def _breath(f0, f1, step, deep):
        return [(f, deep * (i % 2)) for i, f in enumerate(np.arange(f0, f1 + .1, step / 2))]

    @staticmethod
    def _blink(open_, f):
        """The lid value of open eyes with one quick blink at frame f."""
        return [(85, open_), (f - 2, open_), (f, .95), (f + 1, .90), (f + 4, open_), (205, open_)]

    CUT = dict(L=(.030, 0, .042), R=(-.018, 0, .042))  # where Mum's hands work in the wide shots, from their home place

    def _wide_family(self, s, f):
        m, b = self.people.get('mum'), self.people.get('boy')
        if m:
            put(m.rig, s, at(120, 286 if s == 4 else 306, 259, y=5.10), 8)
            pose(m.rig, 'neck', s, [(f, (0, 8, 0))])
            pose(m.rig, 'head', s, [(f, (7, 19.5, 1))] if s == 6 else [(85, (7, 19.5, 1)), (112, (7.8, 19.9, 1.4)), (138, (6.8, 19.3, .8)), (166, (8, 20.1, 1.6)), (190, (7.2, 19.1, 1.)), (205, (7, 19.5, 1))])
            if s == 4: pose(m.rig, 'chest', 4, [(f_, (v, 0, 0)) for f_, v in self._breath(85, 205, 44, .7)])  # she breathes
            for t in 'LR':
                c = m.hand[('mum_hold', t + 'c')]
                key(c, 'location', s, [(f, tuple(A(list(c['home'])) + A(*self.CUT[t])))])
                key(c, 'rotation_euler', s, [(f, (14, 0, 0))], deg=True)
            face(m.head, s, **{**self.STARE['mum'], **({} if s == 6 else dict(lid=self._blink(-.08, 143), jaw=[(85, .32), (120, .28), (160, .32), (205, .30)]))})
        if b:
            put(b.rig, s, at(120, 526 if s == 4 else 560, 376, y=5.05), 6)
            pose(b.rig, 'neck', s, [(f, (0, 8, 0))])
            pose(b.rig, 'head', s, [(f, (4, 16, 3))] if s == 6 else [(85, (4, 16, 3)), (106, (3.2, 16.6, 2.4)), (130, (4.6, 15.8, 3.4)), (158, (3.4, 16.8, 2.6)), (184, (4.4, 16, 3.4)), (205, (4, 16, 3))])
            if s == 4: pose(b.rig, 'chest', 4, [(f_, (v, 0, 0)) for f_, v in self._breath(85, 205, 36, .8)])
            for t, out, up in (('L', .010, .012), ('R', -.010, .021)):  # both lie on the back part of the table
                c = b.hand[('boy_hold', t + 'c')]
                key(c, 'location', s, [(f, tuple(A(list(c['home'])) + A(out, 0, up)))])
            face(b.head, s, **{**self.STARE['boy'], **({} if s == 6 else dict(lid=self._blink(-.15, 170), jaw=[(85, .38), (112, .34), (150, .38), (205, .36)]))})

    WORRY = dict(brow_in=.80, brow_up=.15, jaw=.135, lip_up=.04, lip_down=.04, frown_L=.95, frown_R=.70, wide_L=.40, wide_R=.26, square_L=.95, square_R=.10)

    def shot4(self):
        self._wide_family(4, 85)
        d = self.people.get('dad')
        if d:
            self._sit(4)
            pose(d.rig, 'head', 4, [(85, (0, -4, 4)), (130, (0, -4, 4)), (205, (1, -5, 4))])
            face(d.head, 4, cross=[(85, 4), (104, 3)], look_x=[(85, 2), (185, 1), (190, -10), (205, -12)], look_z=-1, lid=[(85, -.45), (112, -.40), (114, .9), (115, .9), (118, -.38), (205, -.38)], **self.WORRY)
        if self.set and d: self.shine(4, [(85, .30), (93, .56), (205, .56)])
        if self.set: self._star4()
        if hasattr(self, 'pip'): self._bird4()

    S4 = .84  # the size of the star in the wide shot

    def _star4(self):
        s, k = self.set['star'], self.S4
        foot = at(120, 842, 950, z=0.)
        rest = tuple(foot + A(0, 0, .1236 * k))
        key(s, 'scale', 4, [(85, (k,) * 3)])
        key(s, '["glow"]', 4, 0.)
        for c in s.children: key(c, '["glow"]', 4, 0.)
        way = [(194, rest), (195, tuple(at(120, 842, 850, y=2.52))), (196, tuple(at(120, 850, 813, y=2.54))), (197, tuple(at(120, 890, 706, y=2.58))), (198, tuple(at(120, 925, 642, y=2.60))), (200, tuple(at(120, 970, 578, y=2.64))), (202, tuple(at(120, 1015, 580, y=2.68))), (205, tuple(at(120, 1088, 568, y=2.74)))]
        glide(s, 'location', 4, [(85, rest), (193, rest)] + way)
        glide(s, 'rotation_euler', 4, [(85, (0, 0, 4)), (194, (0, 0, 4)), (196, (0, 1, 4)), (198, (-14, -2, 9)), (200, (-24, -4, 15)), (202, (-22, -4, 18)), (205, (-20, -5, 22))], deg=True)  # it leans back to him while he lifts it

    def _bird4(self):
        b, s = self.pip, self.set.get('star')
        foot = lambda u, v: at(120, u, v, z=0.) + A(0, .115, .006)  # the measured place is the toe, the foot object starts at the heel
        # planted feet: they move only inside their own step
        R0, L0 = foot(772, 800), foot(868, 800)
        R1, L1, L2, R3 = foot(768, 826), foot(866, 822), foot(874, 866), foot(782, 905)
        L3, R4 = foot(1030, 880) + A(-.075, -.030, 0), foot(914, 912) + A(-.066, -.020, 0)
        def steps(t, rows):
            keys, turns = [], []
            for (f0, f1, p, q, a0, a1) in rows:
                h = (p + q) / 2 + A(0, 0, .032)
                keys += [(f0, tuple(p)), ((f0 + f1) / 2, tuple(h)), (f1, tuple(q))]
                turns += [(f0, (0, 0, a0)), ((f0 + f1) / 2, (-12, 0, (a0 + a1) / 2)), (f1, (0, 0, a1))]
            key(b.foot[t], 'location', 4, [(85, tuple(rows[0][2]))] + keys)
            key(b.foot[t], 'rotation_euler', 4, [(85, (0, 0, rows[0][4]))] + turns, deg=True)
            key(b.foot[t], 'scale', 4, [(85, (1.,) * 3)])
        steps('R', [(173, 177, R0, R1, -8, -8), (187, 191, R1, R3, -8, -4), (198.3, 202.3, R3, R4, -4, 34)])
        steps('L', [(177, 180.5, L0, L1, 12, 12), (182.5, 186.3, L1, L2, 12, 14), (195.8, 199.6, L2, L3, 14, 52)])
        mid = lambda p, q, back=.02: tuple((p + q) / 2 + A(0, back, 0))
        root = [(85, mid(R0, L0)), (173, mid(R0, L0)), (177, mid(R1, L0)), (180.5, mid(R1, L1)), (182.5, mid(R1, L1)), (186.3, mid(R1, L2)), (188.5, tuple(A(mid(R3, L2, .05)) - A(0, 0, .020))), (191, tuple(A(mid(R3, L2, .05)) - A(0, 0, .028))), (194, tuple(A(mid(R3, L2, .07)) - A(0, 0, .012))), (196, tuple(A(mid(R3, L2, .06)) - A(0, 0, .012))), (198, tuple(A(mid(R3, L2, .05)) + A(.035, 0, -.066))), (200, tuple(A(mid(R3, L2, .05)) + A(.085, 0, -.050))), (202, tuple(A(mid(R4, L3, .04)) + A(-.005, 0, -.066))), (205, tuple(A(mid(R4, L3, .04)) + A(.045, 0, -.060)))]
        lean = A(-.077, 0, 0)  # he stands a little further left and looks into the lens, and is on his place before his feet come into view
        root = [(f, tuple(mid_ + (lean - A(0, 0, .042)) * k)) for f, mid_, k in ((85, A(root[0][1]), 1.), (89, A(root[0][1]), .75), (95, A(root[0][1]), 0.))] + root[1:]
        key(b.root, 'location', 4, root)
        key(b.root, 'scale', 4, [(85, (1.,) * 3)])
        key(b.root, 'rotation_euler', 4, [(85, (0, 0, 7)), (173, (0, 0, 4)), (175, (0, 5, 2)), (177, (0, 0, 0)), (179, (0, -6, 0)), (181.5, (0, 0, 0)), (184.5, (0, -5, 0)), (186.6, (0, 0, 0)), (189, (0, 5, 0)), (191, (0, 1, 0)), (193, (0, 0, 0)), (195.5, (0, 0, 4)), (197, (0, 0, 14)), (198.5, (0, 0, 27)), (200, (0, 0, 38)), (202, (0, 0, 44)), (205, (0, 0, 46))], deg=True)
        # the head leads: Dad, the Boy, the star
        pose(b.rig, 'head', 4, [(85, (-13, 15, 0)), (89, (-11, 14, 0)), (94, (-4, 13, 0)), (100, (0, 16, 0)), (126, (1, 18, 0)), (129, (3, -6, 0)), (133, (0, -52, 3)), (149, (0, -53, 3)), (152, (7, -16, 0)), (155, (15, 4, 0)), (173, (15, 4, 0)), (179, (14, 3, -8)), (185, (16, 2, 6)), (188.5, (12, 0, 0)), (191, (16, 0, 0)), (194, (-16, 2, 0)), (195.8, (-13, 4, 0)), (198, (8, 12, 0)), (200.5, (3, 20, 0)), (205, (2, 22, 0))])
        pose(b.rig, 'neck', 4, [(85, (12, 3, 0)), (89, (11, 3, 0)), (99, (0, 4, 0)), (126, (0, 4, 0)), (133, (0, -18, 0)), (149, (0, -18, 0)), (155, (6, 2, 0)), (186, (13, 0, 0)), (188.5, (18, 0, 0)), (191, (15, 0, 0)), (194, (-10, 0, 0)), (195.8, (-9, 0, 0)), (198, (4, 4, 0)), (200, (2, 6, 0)), (205, (2, 8, 0))])
        pose(b.rig, 'chest', 4, [(85, (0, 0, 0)), (186, (3, 0, 0)), (188.5, (14, 0, 0)), (191, (16, 0, 0)), (193, (31, 0, 0)), (194, (34, 0, 0)), (195, (32.5, 0, 0)), (196, (29, 0, 0)), (198, (5, 0, 0)), (200, (-2, 0, 0)), (202, (-4, 0, 0)), (205, (-4, 0, 0))])
        pose(b.rig, 'belly', 4, [(85, (0, 0, 0)), (187, (0, 0, 0)), (188.5, (5, 0, 0)), (191, (10, 0, 0)), (193, (25, 0, 0)), (194, (27.5, 0, 0)), (195, (26, 0, 0)), (196, (23, 0, 0)), (198, (4, 0, 0)), (200, (0, 0, 0)), (202, (-3, 0, 0)), (205, (-3, 0, 0))])
        pose(b.rig, 'hips', 4, [(85, (0, 0, 0)), (188, (0, 0, 0)), (191, (6, 0, 0)), (193, (15.5, 0, 0)), (194, (17, 0, 0)), (195, (16, 0, 0)), (196, (14, 0, 0)), (198, (3, 0, 0)), (200, (0, 0, 0))])
        for t, o in (('L', 0), ('R', 1)):
            self._flip(4, t, [(85, 2), (173, 2), (180, 8 if o else -4), (186, -4 if o else 8), (190, 10), (194, 40), (196, 40), (200, 34), (205, 34)], [(85, 1), (173, 1), (181, 13), (187, 4), (191, 7), (194, 8)], 0, [(85, 0), (190, 0), (194, 12)])
            self._hold(4, t, [(85, 0.), (190, 0.), (193.6, 1.), (205, 1.)])
        self._look(4, beak=[(85, .66), (92, .60), (100, .54), (126, .55), (129, .25), (134, .60), (149, .50), (155, .0), (194, .05), (199, .12), (205, .10)], blink=[(85, 0), (126.5, 0), (128, 1), (129.5, .8), (131, 0), (150, 0), (152, .85), (154, 0)], look_z=[(85, 0), (152, 0), (156, -10), (196, -10), (199, 0)], frown=[(85, 0.), (120, 0.), (129, .3), (156, .35), (199, .1)])
        if s:  # the tips hold the cone from both sides, low under the points
            for t, side in (('L', 1), ('R', -1)):
                c = b.reach['star' + t]
                c.parent = s
                key(c, 'location', 4, [(85, (side * .22, .10, .02)), (190, (side * .22, .10, .02)), (194, (side * .034, .018, -.066)), (197, (side * .030, .016, -.070)), (205, (side * .030, .012, -.072))])

    def shot5(self):
        d = self.people.get('dad')
        if d:
            put(d.rig, 5, at(206, 1267, 583, d=1.96), -36, 1.)
            pose(d.rig, 'neck', 5, [(206, (2, -5, 0))])
            pose(d.rig, 'head', 5, [(206, (3, -9, 1)), (218, (3, -9, 1)), (224, (-3, -8, 1)), (250, (-5, -6, 1))])  # he faces the star
            face(d.head, 5, look_x=[(206, -6), (218, -6), (221, -8)], look_z=[(206, -5), (218, -5), (221, 24), (250, 26)], lid=[(206, -.12), (218, -.12), (222, -.62), (250, -.50)], brow_in=[(206, .70), (232, .55), (250, .35)], brow_up=[(206, -.45), (218, -.45), (223, .0), (240, .2), (250, .4)],
                 narrow=[(206, .40), (222, .25), (236, 0)], jaw=[(206, .004), (222, .004), (240, 0)], lip_up=[(206, 0), (236, 0)], lip_down=[(206, .0), (236, 0)], frown=[(206, .16), (226, .12), (235, 0)], smile=[(206, -.06), (229, -.03), (240, .27), (250, .42)], cheek=[(206, 0), (233, 0), (250, .5)], low=[(206, 0), (233, 0), (250, .4)])
            if self.set: self.shine(5, [(206, .022), (240.4, .022), (241, .36), (244, .47), (250, .50)])
        if hasattr(self, 'pip'): self._bird5()

    LAMP5 = [(206, 0.), (240.4, 0.), (241, .24), (244, .42), (247, .55), (250, .55)]

    def _bird5(self):
        b, h = self.pip, 38.
        rows = [(206, 635, 565, 4), (210, 681, 510, 5), (214, 744, 420, 7), (217, 768, 358, 9), (222, 838, 330, 12), (226, 855, 332, 13), (230, 845, 350, 12), (234, 795, 392, 8), (240, 650, 550, 3), (244, 604, 574, 2), (247, 590, 575, 2), (250, 582, 576, 2)]
        nods = [(206, -18, 5), (217, -23, 5), (222, -25, 6), (230, -24, 6), (238, -22, 8), (241, -24, 8), (250, -24, 8)]
        nod = lambda f: tuple(float(np.interp(f, [r[0] for r in nods], [r[i] for r in nods])) for i in (1, 2))
        glide(b.root, 'location', 5, [(f, tuple(self._eye_root(at(206, u, v, d=1.98), h, lean, neck=(0, 3), head=nod(f)))) for f, u, v, lean in rows])
        key(b.root, 'rotation_euler', 5, [(206, (0, 0, h))], deg=True)
        key(b.root, 'scale', 5, [(206, (1.,) * 3)])
        glide(b.rig, 'pose.bones["hips"].rotation_euler', 5, [(f, (lean, 0., 0.)) for f, _, _, lean in rows], deg=True)
        pose(b.rig, 'chest', 5, [(206, (0, 0, 0))])
        pose(b.rig, 'belly', 5, [(206, (0, 0, 0))])
        pose(b.rig, 'neck', 5, [(206, (0, 3, 0)), (222, (-2, 3, 0)), (240, (0, 3, 0))])
        pose(b.rig, 'head', 5, [(f, (x, y, 0)) for f, x, y in nods])
        self._flip(5, 'R', [(206, -4), (222, -8), (240, -2)], [(206, 8), (222, 16), (240, 8)])
        self._flip(5, 'L', [(206, 95), (222, 122), (231, 118), (236, 74), (240, 45), (246, 22), (250, 18)], [(206, 10), (240, 14), (250, 8)], 0, [(206, 10), (232, 10), (240, 9)])
        self._point(5, 'L', [(206, 1.), (230.5, 1.), (235, .0), (250, 0.)])
        for s in SHOTS: key(b.rig, 'pose.bones["flip_a_L"].scale', s, [(SHOTS[s][0], (1., .86 if s == 5 else 1., 1.))])  # so the tip ends at the cone of the star
        self._look(5, blink=[(206, 0), (236, 0), (238, .9), (240, 0)], look_z=[(206, 4), (222, 6), (240, 10)])
        if 'star' in self.set:
            c = b.reach['starL']
            c.parent = self.set['star']
            key(c, 'location', 5, [(206, (.004, .060, -.108)), (222, (.004, .064, -.112)), (230, (.012, .066, -.108)), (232, (-.040, .01, -.115)), (250, (-.30, 0, -.35))])

    def shot6(self):
        self._wide_family(6, 251)
        m, b, d = (self.people.get(k) for k in ('mum', 'boy', 'dad'))
        if d:
            w = self.WORRY
            self._sit(6)
            pose(d.rig, 'head', 6, [(251, (0, -4, 4)), (254, (2, -4, 4)), (259, (-6, -3, 1)), (270, (-8, -5, 3)), (280, (-7, -2, 0)), (290, (-9, -5, 3)), (301, (-8, -3, 1))])
            pose(d.rig, 'chest', 6, [(f, (v, 0, 0)) for f, v in beat(258, 301, 3.5, -1.0, .9)])
            face(d.head, 6, lean=.08, look_x=[(251, -2), (258, -3)], look_z=[(251, -1), (255, -1), (258, 24)], lid=[(251, -.40), (253.5, .1), (255.2, 1.), (256.2, 1.), (258.5, -.42)], brow_in=[(251, .80), (259, .4)], brow_up=[(251, .15), (259, .38)],
                 jaw=[(251, w['jaw']), (253, w['jaw']), (255.5, .05), (258.5, .46)] + [(f, .48 + v) for f, v in beat(266, 301, 4, -.08, .06)], smile=[(251, 0), (253, 0), (255.8, .50), (259, .92)], bite=[(251, 0), (255, .1), (259, .35)], cheek=[(251, 0), (255, .1), (259, .8)], low=[(251, 0), (255, 0), (260, .5)],
                 **{q: [(251, w[q]), (253, w[q]), (257, last)] for q, last in dict(lip_up=.18, lip_down=0., frown_L=0., frown_R=0., wide_L=.2, wide_R=.2, square_L=0., square_R=0.).items()})
            if self.set: self.shine(6, [(251, .55), (256.5, .55), (260, .30), (301, .30)])
        if m:
            k = self.STARE['mum']
            pose(m.rig, 'head', 6, [(251, (7, 19.5, 1)), (254, (9, 18, 1)), (258, (8, 18, 2)), (264, (3, 19, 4)), (268, (8, 19, 4)), (274, (4, 21, 5)), (280, (8, 21, 4)), (287, (3, 21, 5)), (293, (7, 20, 4)), (301, (4, 21, 5))])
            pose(m.rig, 'neck', 6, [(251, (0, 8, 0)), (254, (1, 8, 0)), (259, (3, 8, 0)), (268, (5, 8, 0)), (274, (3, 8, 0)), (280, (5, 8, 0)), (287, (2, 8, 0)), (293, (4, 8, 0)), (301, (3, 8, 0))])
            pose(m.rig, 'chest', 6, [(251, (0, 0, 0)), (258, (0, 0, 0)), (268, (7, 0, -2)), (274, (3, 0, -1)), (280, (6, 0, -2)), (287, (2, 0, -1)), (293, (6, 0, -2)), (301, (4, 0, -1))])
            face(m.head, 6, lean=.18, look_x=[(251, k['look_x']), (256, 6)], look_z=k['look_z'], lid=[(251, k['lid']), (253, k['lid']), (255, .1), (256.5, .95), (258, .6), (301, .6)], happy=[(251, 0), (254.5, 0), (257.2, 1.), (301, 1.)], jaw=[(251, k['jaw']), (253, k['jaw']), (255, .03), (256, .04), (257, .25), (258, .40), (259.5, .43), (264, .44), (269, .51), (276, .58), (281, .53), (287, .54), (293, .51), (301, .54)],
                 brow_up=[(251, k['brow_up']), (258, .15), (264, .35)], brow_in=[(251, k['brow_in']), (257, 0)], narrow=[(251, k['narrow']), (253, k['narrow']), (255, 0)], lip_up=[(251, k['lip_up']), (259, 1.15)], lip_down=[(251, k['lip_down']), (255, k['lip_down']), (259, .30)], frown=[(251, k['frown']), (253, k['frown']), (255, 0)], smile=[(251, k['smile']), (253, k['smile']), (255, .35), (257, .62), (259.5, .66), (276, .72), (301, .68)], cheek=[(251, 0), (255, .25), (259, 1.)], bite=[(251, 0), (255, .3), (259, 1.)], wide=[(251, 0), (255, .05), (259.5, .10)], lip_in=[(251, 0), (254, 0), (259, .70)])
            # a short rise with the first breath, then she bends over the table and shakes a little. The hands stay where they lie
            sink = [(251, 0.), (254.5, 0.), (258.5, .012), (263.5, -.036), (274, -.031), (280, -.037), (287, -.031), (293, -.037), (301, -.033)]
            home, k_ = at(120, 306, 259, y=5.10), m.rig.scale[2]
            key(m.rig, 'location', 6, [(f, tuple(A(home) + A(0, 0, v))) for f, v in sink])
            for t, drop in (('L', (-.040, -.045, -.045)), ('R', (.034, -.045, -.055))):
                c = m.hand[('mum_hold', t + 'c')]
                h = A(list(c['home'])) + A(*self.CUT[t])
                key(c, 'location', 6, [(f, tuple(h + A(drop) * (f > 255) - A(0, 0, v / k_))) for f, v in sink])
                key(c, 'rotation_euler', 6, [(251, (14, 0, 0)), (254.5, (14, 0, 0)), (258.5, (-12 if t == 'L' else 4, 0, 0))], deg=True)  # the hands lie down flat
        if b:
            k = self.STARE['boy']
            pose(b.rig, 'head', 6, [(251, (4, 16, 3)), (254, (4, 15, 3)), (257, (4, 8, 1)), (262, (-2, 3, 2)), (267, (3, 4, 4)), (272, (-2, 3, 0)), (278, (4, 5, 3)), (284, (-2, 3, 0)), (290, (3, 4, 4)), (296, (-1, 3, 1)), (301, (2, 4, 3))])
            pose(b.rig, 'chest', 6, [(f, (v, 0, 0)) for f, v in beat(258, 301, 3, -2.2, 2.2)])
            face(b.head, 6, lean=.10, look_x=[(251, k['look_x']), (256, 6)], look_z=k['look_z'], lid=[(251, k['lid']), (253, k['lid']), (254.8, .95), (257, .5), (301, .5)], happy=[(251, 0), (253, 0), (256, 1.), (301, 1.)], jaw=[(251, k['jaw']), (253, k['jaw']), (254.8, .02), (257, .05), (258.2, .16), (259.2, .22), (260.2, .42), (261.3, .63), (265, .66), (270.5, .59), (278, .65), (284.5, .60), (291, .64), (301, .60)],
                 brow_up=[(251, k['brow_up']), (257, .2), (263, .45)], brow_in=[(251, k['brow_in']), (256, .1)], narrow=[(251, k['narrow']), (254.5, 0)], lip_up=[(251, k['lip_up']), (261, .95)], frown=[(251, k['frown']), (253, k['frown']), (254.8, 0)], smile=[(251, k['smile']), (253, k['smile']), (255, .60), (257, .74), (261, .80)], cheek=[(251, 0), (255, .5), (261, 1.1)], bite=[(251, 0), (255, .2), (260, 1.)], wide=[(251, 0), (255, .1), (260, .85)], lip_in=[(251, 0), (255, 0), (260, .45)], lip_down=[(251, k['lip_down']), (254.8, 0), (261, .35)])
            c = b.hand[('boy_hold', 'Rc')]
            h = A(list(c['home']))
            key(c, 'location', 6, [(251, tuple(h + A(-.010, 0, .021))), (255, tuple(h + A(-.010, 0, .021))), (259, tuple(h + A(-.038, -.03, .008)))])
            c = b.hand[('boy_hold', 'Lc')]
            h = A(list(c['home']))
            key(c, 'location', 6, [(251, tuple(h + A(.010, 0, .012))), (255, tuple(h + A(.010, 0, .012))), (259, tuple(h + A(.050, -.03, .014)))])
            key(c, 'rotation_euler', 6, [(251, (0, 0, 0)), (255, (0, 0, 0)), (259, self._laid('boy_hold', 'L', (-.20, -.97, -.10), (.05, -.10, 1.)))], deg=True)
        if hasattr(self, 'pip'): self._bird6()

    @staticmethod
    def _laid(pose_, side, along, back):
        """Turns a hand from the way it was built to a new one. along: where the fingers point, back: where the back of the hand looks. Degrees for its control."""
        def frame(y, z):
            y = unit(A(y))
            z = unit(A(z) - y * (A(z) @ y))
            return np.stack([np.cross(y, z), y, z], 1)
        _, y, z = dress.GRIPS[pose_][side]
        return tuple(math.degrees(v) for v in Matrix((frame(along, back) @ frame(y, z).T).tolist()).to_euler('ZXY'))

    CLAPS = (276, 284, 291, 299)

    def _bird6(self):
        b, h = self.pip, 44.
        y, big = 3.38, .97  # he stands a little nearer to the lens here than at the sofa
        rows = [(251, 1014, 366, 0), (263, 1014, 366, 0), (268, 1046, 412, 5), (272, 1016, 378, 1), (276, 976, 330, -4), (280, 982, 354, -1), (284, 1018, 400, 3), (288, 1012, 375, 0), (291, 1000, 369, 0), (295, 998, 372, 0), (299, 996, 370, 0), (301, 996, 372, 0)]
        necks = [(251, 0, 8), (264, 0, 8), (268, 16, 4), (272, 0, 6), (276, -3, 6), (281, -2, 6), (284, 3, 6), (288, -2, 6), (291, 0, 6), (295, -2, 6), (299, 0, 6), (301, 0, 6)]
        heads = [(251, -4, 24, 0), (264, -4, 24, 0), (268, 24, 6, 0), (272, 6, 16, 0), (276, -9, 20, 0), (281, -6, 20, 2), (284, 4, 18, 0), (288, -2, 18, 2), (291, 0, 18, 0), (295, -3, 18, 2), (299, 1, 18, 0), (301, -2, 18, 1)]
        when = lambda keys, f: tuple(float(np.interp(f, [k[0] for k in keys], [k[i] for k in keys])) for i in (1, 2))
        stand = [(f, self._eye_root(at(120, u, v, y=y), h, lean * 2.5, neck=when(necks, f), head=when(heads, f), size=big)) for f, u, v, lean in rows]
        level = stand[0][1][2]
        glide(b.root, 'location', 6, [(f, (p[0], p[1], .006 + min(max(p[2] - level, -.045), .030))) for f, p in stand])  # his body sinks and rises a little over his feet
        key(b.root, 'rotation_euler', 6, [(251, (0, 0, h))], deg=True)
        key(b.root, 'scale', 6, [(251, (big,) * 3)])
        o = stand[0][1] * A(1, 1, 0) + A(0, 0, .006)
        c, s = math.cos(rad(h)), math.sin(rad(h))
        for t, k in (('L', 1), ('R', -1)): put(b.foot[t], 6, o + A(k * .078 * c + .035 * s, k * .078 * s - .035 * c, 0) * big, h + k * 10, big)
        pose(b.rig, 'hips', 6, [(f, (l, 0, 0)) for f, _, _, l in rows])
        pose(b.rig, 'chest', 6, [(f, (l * 1.5, 0, 0)) for f, _, _, l in rows])
        pose(b.rig, 'neck', 6, [(f, (x, z, 0)) for f, x, z in necks])
        pose(b.rig, 'head', 6, [(f, v) for f, *v in heads])
        for t in 'LR':
            self._flip(6, t, [(251, 2), (263, 2), (266, 8), (270, 22), (273, 34), (276, 32), (280, 30), (301, 30)], [(251, 6), (264, 6), (269, 4), (273, 2)])
            self._hold(6, t, [(251, 0.), (264, 0.), (268, 1.), (301, 1.)], 'clap')
        self.big6 = big
        blink = [(251, 0), (264, 0), (266.5, .95), (268, 1), (271.5, 1), (273.5, 0), (280, 0), (282.5, 1), (301, 1)]
        self._look(6, blink=blink, laugh=[(251, 0), (264, 0), (266.5, 1), (271.5, 1), (273.5, .2), (280, .2), (282.5, 1), (301, 1)], beak=[(251, .16), (266, .12), (272, .60), (276, 1.10), (280, .85), (284, .24), (288, .18), (291, .22), (295, .16), (299, .22), (301, .16)])

    def _clap(self):
        """Both flippers meet palm to palm before the chest and part again. The upper arms hang down, from the elbow on each one points at its place in the middle.
        A tip is about 12 mm thick, so the places stop just before each other. Written frame by frame, because the elbows move with the body."""
        b, scene = self.pip, bpy.context.scene
        flush(b.rig, b.root)
        rows = lambda *k: A(k).T
        gap = through([(262, .19), (266, .19), (270, .17), (273, .14), (276, .009), (280, .105), (284, .009), (287.5, .135), (291, .009), (295, .135), (299, .009), (301, .06)], np.arange(251, 302))[:, 0]
        up = through([(262, -85), (266, -70), (270, -30), (273, 38), (276, 52), (280, 56), (284, 48), (288, 54), (291, 48), (295, 54), (299, 48), (301, 52)], np.arange(251, 302))[:, 0]
        spots = dict(L=[], R=[])
        for i, f in enumerate(range(251, 302)):
            scene.frame_set(f)
            r = b.rig.evaluated_get(bpy.context.evaluated_depsgraph_get())
            e = {t: A(r.matrix_world @ r.pose.bones['flip_a_' + t].tail) for t in 'LR'}
            across = unit((e['L'] - e['R']) * A(1, 1, 0))
            half, long = np.linalg.norm(e['L'] - e['R']) / 2, .28 * self.big6
            g = max(gap[i], .009)
            way = A(across[1], -across[0], 0) * math.cos(rad(up[i])) + A(0, 0, math.sin(rad(up[i])))
            for t, k in (('L', 1), ('R', -1)):
                spots[t].append((f, tuple((e['L'] + e['R']) / 2 + across * k * g + way * math.sqrt(max(long ** 2 - (half - g) ** 2, .0001)))))
        for t in 'LR': key(b.reach['clap' + t], 'location', 6, spots[t], how='LINEAR')

    # ---------- after all keys are known ----------
    def finish(self):
        self._gazes()
        if hasattr(self, 'pip') and 6 in self.shots: self._clap()
        if self.set and 'dad' in self.people and set(self.shots) & {5, 6}:
            flush(self.people['dad'].rig)
            self._crown()
        self.mark = mark.build()
        light.finish(self.scene, self.mark)
        flush()
        broken = [f'{o.name} {c.data_path}' for o in [*bpy.data.objects, *bpy.data.shape_keys] if o.animation_data for c in o.animation_data.drivers if not c.driver.is_valid]
        if broken: raise RuntimeError(f'{len(broken)} controls do not move anything: {broken[:6]}')

    SEAT = A(.000, .032, .320)  # middle of the star over Dad's hair, in head space
    CARRY = [(206, 890, 495, -39), (210, 945, 390, -39), (214, 999, 270, -36), (217, 1012, 205, -33), (222, 1120, 140, -29), (226, 1191, 150, -19)]

    def _crown(self):
        """The star in shots 5 and 6. The flipper carries it over the hair, from F230 on it follows Dad's head. Written frame by frame, so nothing slides."""
        s, a = self.set['star'], self.people['dad']
        for shot, k in ((5, .92), (6, 1.)):
            if shot not in self.shots: continue
            key(s, 'scale', shot, [(SHOTS[shot][0], (k * (self.SIT if shot == 6 else 1.),) * 3)])
            yaw = math.degrees(-stage.VIEWS[206][4]) if shot == 5 else 0.
            loc, rot = [], []
            frames = range(SHOTS[shot][0], SHOTS[shot][1] + 1)
            way = through([(f, tuple(at(206, u, v, d=2.02)) + (t,)) for f, u, v, t in self.CARRY], frames) if shot == 5 else None
            for i, f in enumerate(frames):
                H = a.bone_at('head', f)
                seat, up = A(H @ Vector(self.SEAT + A(0, 0, (k - 1) * .11))), A(H.to_3x3() @ Vector((0, 0, 1)))
                e = (math.degrees(math.atan2(-up[1], up[2])) * .8, math.degrees(math.atan2(up[0], up[2])), yaw)
                w = float(ease(224.5, 230, f)) if shot == 5 else 1.
                p = way[i][:3] * (1 - w) + seat * w if way is not None else seat
                r = A(0, way[i][3], yaw) * (1 - w) + A(e) * w if way is not None else A(e)
                loc.append((f, tuple(p))); rot.append((f, tuple(r)))
            key(s, 'location', shot, loc, how='LINEAR')
            key(s, 'rotation_euler', shot, rot, deg=True, how='LINEAR')
            glow = [(206, 0.), (240.4, 0.), (241, 1.5), (244, 1.9), (247, 2.1), (250, 2.1)] if shot == 5 else [(251, 0.)]
            for o in [s] + list(s.children): key(o, '["glow"]', shot, glow)
        d = bpy.data.lights.new('Star lamp', 'POINT')
        d.color, d.shadow_soft_size = (1., .56, .22), .07
        o = L.link(bpy.data.objects.new('Star lamp', d))
        o.parent, o.location = s, (0, .0, 0)
        o.visible_camera = o.visible_glossy = False
        key(d, 'energy', 5, [(f, v * 24.) for f, v in self.LAMP5])
        for i in (1, 2, 3, 4, 6): key(d, 'energy', i, 0.)
