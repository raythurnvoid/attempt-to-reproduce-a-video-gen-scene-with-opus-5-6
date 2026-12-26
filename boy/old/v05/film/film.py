"""The whole film as one scene: who and what stands where in each shot, and how it moves. World: x right, y away from the wide camera, z up, metres."""
import math
import bpy
import numpy as np
from mathutils import Matrix, Vector
import look as L
import cast
import dress
import hair
import light
import person
import play
import rig
import room
import solid
import stage
import wear as W
from head import A, ease, rad, unit
from moves import SHOTS, key, pose, show
from stage import at
from play import put


class Film(play.Play):
    pull = None  # the camera way of shot 4. None: our way with a small lens change. A number: only this share of the measured way, to compare

    def __init__(self, shots=(1, 2, 3, 4, 5, 6), who=('mum', 'boy', 'dad', 'bird'), things=True, groom=True, samples=64):
        self.shots, self.groom = shots, groom
        self.scene = L.new_scene()
        light.engine(self.scene, samples)
        self.cameras()
        self.lamps = {o.name: o for o in light.daylight()}
        for k, by in {'Room fill': {1: 0., 3: 0., 4: 0., 6: 0.}, 'Window key': {1: 0., 3: 1.15, 4: 0., 6: 0.}, 'Ceiling bounce': {1: .60, 3: .30, 4: .60, 6: .60}, 'Kitchen fill': {1: .75, 3: .46}, 'Back window': {1: .65, 3: .40, 4: .65, 6: .65}}.items():  # the close shot of Mum and the Boy is moodier
            for s in SHOTS: key(self.lamps[k].data, 'energy', s, self.lamps[k].data.energy * by.get(s, 1.))
        for s in SHOTS:
            for k, v in (('size', 1.9), ('size_y', 2.2)): key(self.lamps['Window key'].data, k, s, v * (1.7 if s == 3 else 1.))  # near a big window the shadow of a nose is soft
            key(self.scene.world.node_tree, 'nodes["Background"].inputs[1].default_value', s, {1: .27, 2: .30, 3: .22, 4: .27, 6: .27}.get(s, .36))
            key(self.scene.world.node_tree, 'nodes["Background"].inputs[0].default_value', s, (.86, .70, .62, 1) if s == 2 else (.46, .58, .82, 1))  # shot 2 has only the ceiling, so its air has the colour of the room below
        self.mats = person.materials()
        self.people, self.set = {}, {}
        if things: self.things()
        for w in who: getattr(self, w)()
        if 'tree' in self.set:  # the lamps in front do not reach into the tree. It gets the back window from the right and the sun, so its left side stays dark
            c = bpy.data.collections.new('No room fill')
            eyes_ = bpy.data.collections.get('Eyes without windows')
            for o in [*(eyes_.objects if eyes_ else ()), self.set['tree'], *self.set['tree'].children_recursive]:
                c.objects.link(o)
                c.collection_objects[-1].light_linking.link_state = 'EXCLUDE'
            for k in ('Room fill', 'Window key', 'Ceiling bounce'): self.lamps[k].light_linking.receiver_collection = c
            only = bpy.data.collections.new('Tree only')  # in the other shots it stands free, so it gets its own share of the window light from the front right
            for o in [self.set['tree'], *self.set['tree'].children_recursive]: only.objects.link(o)
            b = L.area('Tree light', (3.4, 5.0, 2.6), (2.30, 8.5, 1.0), 1.6, 1., 5600)
            b.light_linking.receiver_collection = only
            for s in SHOTS: key(b.data, 'energy', s, 0. if s == 5 else 620. if s == 1 else 470. if s in (4, 6) else 260.)
        if things: self.wide_key()
        self.held()
        if things and 'dad' in self.people: self.wound()
        for s in shots: getattr(self, f'shot{s}')()
        self.finish()

    def wide_key(self):
        """The window light of the wide views. It comes from the front right and low. People and small things get all of it, the floor, the rug and the big furniture less, so Dad and the penguin stand out."""
        big = [o for k in ('tiles', 'rug', 'sofa', 'chair') if k in self.set for o in (self.set[k], *self.set[k].children_recursive)]
        tree = [self.set['tree'], *self.set['tree'].children_recursive] if 'tree' in self.set else []
        eyes_ = bpy.data.collections.get('Eyes without windows')
        faces = [self.people[k].head.skin for k in ('mum', 'boy') if k in self.people]
        b = self.lamps['Room fill wide'] = L.area('Room fill wide', (-2.2, .4, 3.4), (-.4, 4.6, .4), 3.6, 1., 8500)  # the cool fill leaves out the two faces at the table, so they keep a warm shaded side
        c = bpy.data.collections.new('No faces')
        sofa = [self.set['sofa'], *self.set['sofa'].children_recursive] if 'sofa' in self.set else []
        wall = [self.set['wall'], *self.set['wall'].children_recursive] if 'wall' in self.set else []
        for o in [*faces, *tree, *sofa, *wall, *(eyes_.objects if eyes_ else ())]:
            c.objects.link(o)
            c.collection_objects[-1].light_linking.link_state = 'EXCLUDE'
        b.light_linking.receiver_collection = c
        for s in SHOTS: key(b.data, 'energy', s, {1: 69., 3: 48., 4: 75., 6: 75.}.get(s, 0.))
        if wall:
            b, c = L.area('Wall light', (3.2, 1.6, 1.75), (.2, 4.2, .5), 2.6, 1., 5200, 2.4), bpy.data.collections.new('Wall only')
            for o in wall: c.objects.link(o)
            b.light_linking.receiver_collection = c
            for s in SHOTS: key(b.data, 'energy', s, {1: 200., 4: 330., 5: 40., 6: 330.}.get(s, 0.))
        looking = [o for k in ('mum', 'boy') if k in self.people for o in self.people[k].head.eye.values()]
        if looking:  # they look far to the side, so the spark in the iris needs a lamp there
            b = L.area('Eye spark side', (.85, 3.95, 1.32), (-1.3, 5.08, 1.0), .34, 30., 5600)
            b.visible_diffuse = b.visible_transmission = b.visible_volume_scatter = False
            b.data.use_shadow = False
            c = bpy.data.collections.new('Eyes at the table')
            for o in looking:
                for q in (o, *o.children_recursive): c.objects.link(q)
            b.light_linking.receiver_collection = c
            show(b, 4, 6)
        if 'sofa' in self.set:  # late sun through the window lies on the sofa, the cushions and the throws
            b = L.area('Sofa sun', (3.6, 3.3, 2.7), (-1.6, 5.6, .7), .9, 1., 3900)
            c = bpy.data.collections.new('Sofa only')
            for o in (self.set['sofa'], *self.set['sofa'].children_recursive): c.objects.link(o)
            b.light_linking.receiver_collection = c
            for s in SHOTS: key(b.data, 'energy', s, {1: 60., 4: 105., 6: 105.}.get(s, 0.))
        for name, watts, obs, state in (('Wide key', 500., [*big, *wall, *tree, *(eyes_.objects if eyes_ else ())], 'EXCLUDE'), ('Wide key low', 300., big, 'INCLUDE')):
            b = self.lamps[name] = L.area(name, (3.2, 1.6, 1.75), (.2, 4.2, .5), 3.3, 1., 5200, 2.4)
            c = bpy.data.collections.new(name + ' parts')
            for o in obs:
                c.objects.link(o)
                c.collection_objects[-1].light_linking.link_state = state
            b.light_linking.receiver_collection = c
            for s in SHOTS: key(b.data, 'energy', s, watts * ({'Wide key low': 3.0, 'Wide key': .55}[name] if s == 1 else 1.) if s in (1, 4, 6) else 0.)

        if hasattr(self, 'pip'):  # the white bib gets a little more of the same window light
            b = self.lamps['Bib light'] = L.area('Bib light', (3.2, 1.6, 1.75), (.2, 4.2, .5), 3.3, 1., 5200, 2.4)
            c = bpy.data.collections.new('Penguin only')
            for o in (self.pip.root, *self.pip.root.children_recursive): c.objects.link(o)
            b.light_linking.receiver_collection = c
            for s in SHOTS: key(b.data, 'energy', s, 240. if s in (4, 6) else 0.)
        if hasattr(self, 'pip'):  # sun through one small pane falls on his belly while he laughs beside Dad: a narrow beam, as wide as the pane
            p = Vector(at(120, 1040, 655, y=3.21))
            b = L.area('Belly sun', tuple(p + Vector((1.25, -.95, .85))), tuple(p), .12, .16, 5000, .17, 4)
            b.visible_glossy = False
            c = bpy.data.collections.new('Penguin belly')
            for o in (self.pip.root, *self.pip.root.children_recursive): c.objects.link(o)
            b.light_linking.receiver_collection = c
            for s in SHOTS: key(b.data, 'energy', s, 1.1 if s == 6 else 0.)
        p = Vector(at(120, 770, 889, z=0.))  # a stripe of sun from a narrow pane lies on the rug beside the star
        b = L.area('Rug stripe', tuple(p + Vector((.30, -.55, 2.3))), tuple(p), .30, 1., 4000, .055, 3)
        b.visible_glossy = False
        for s in SHOTS: key(b.data, 'energy', s, .5 if s == 4 else 0.)
        heads = [self.people[k].head for k in ('mum', 'boy') if k in self.people]
        if heads:  # a big soft light opens the shaded side of both faces at the table
            b = L.area('Family soft', (-1.7, 2.2, 1.35), (-.75, 4.9, 1.0), 1.4, 1., 5200)
            c = bpy.data.collections.new('Family faces')
            for h in heads: c.objects.link(h.skin)
            b.light_linking.receiver_collection = c
            for s in SHOTS: key(b.data, 'energy', s, {4: 6., 6: 5.}.get(s, 0.))
        if heads:  # in the first shot the bright table and the white sheet throw light up into the two bent faces
            b = L.area('Table glow', (-.75, 4.62, .60), (-.75, 5.05, 1.05), .55, 1., 5200, 1.3)
            b.data.use_shadow = False
            c = bpy.data.collections.new('Bent faces')
            for h in heads:
                c.objects.link(h.skin)
                for e in h.eye.values():
                    for q in (e, *e.children_recursive): c.objects.link(q)
            b.light_linking.receiver_collection = c
            for s in SHOTS: key(b.data, 'energy', s, 3.2 if s == 1 else 0.)
        if heads:  # in the close shot the hair, the sofa and the Boy get their own share of the window light, Mum's face stays moodier
            grooms = [o for h in heads for o in h.root.children if o.type == 'CURVES']
            boy = [self.people['boy'].head.skin] if 'boy' in self.people else []
            for name, loc, to, size, watts, kelvin, obs in (('Hair light close', (-1.9, 2.9, 1.7), (-.3, 4.8, 1.05), 1.2, 8., 5000, grooms), ('Boy light close', (1.7, 3.2, 1.9), (.15, 4.75, 1.0), 1.2, 34., 4900, boy), ('Face fill close', (.3, 2.7, 1.75), (-.3, 4.76, 1.05), 1.3, 9., 6200, [h.skin for h in heads]), *((f'Wool light close {k}', (1.7, 2.6, 2.2), (x, 4.75, .6), 1.4, w_, 4900, [o for v in self.people[k].wear.values() for o in v]) for k, x, w_ in (('mum', -.5, 58.), ('boy', .15, 125.)) if k in self.people), ('Sofa light close', (1.8, 2.8, 2.6), (-.2, 5.8, .7), 1.6, 80., 6200, [o for o in self.set['sofa'].children_recursive if o.name.startswith('sofa_')] if 'sofa' in self.set else [])):
                b, c = L.area(name, loc, to, size, 1., kelvin), bpy.data.collections.new(name + ' parts')
                for o in obs: c.objects.link(o)
                b.light_linking.receiver_collection = c
                for s in SHOTS: key(b.data, 'energy', s, watts if s == 3 and obs else 0.)
        if 'walker' in self.people:  # the window on the right lights his jeans
            b = L.area('Walker light', (3.6, 3.4, 1.7), (.9, 4.6, .6), 1.5, 1., 5000)
            c = bpy.data.collections.new('Walker only')
            w = self.people['walker']
            for o in [*w.wear['dad_walk'], *w.legwear]:
                if o.name not in c.objects: c.objects.link(o)
            b.light_linking.receiver_collection = c
            for s in SHOTS: key(b.data, 'energy', s, 2000. if s == 1 else 0.)
        if 'dad' in self.people:  # a big soft light from the other side, only for his face, so the side away from the window stays warm and open
            b = self.lamps['Dad soft'] = L.area('Dad soft', (-1.1, 1.5, 1.05), (.55, 3.03, .80), 1.3, 1., 5000)
            c = bpy.data.collections.new('Dad face')
            c.objects.link(self.people['dad'].head.skin)
            b.light_linking.receiver_collection = c
            for s in SHOTS: key(b.data, 'energy', s, 6. if s in (4, 6) else 0.)

    # ---------- cameras ----------
    def cameras(self):
        self.cam = {}
        for s in SHOTS:
            c = L.link(bpy.data.objects.new(f'Camera {s}', bpy.data.cameras.new(f'Camera {s}')))
            c.data.sensor_width, c.data.clip_start, c.data.clip_end = 36., .02, 80
            self.cam[s] = c
            L.cut(self.scene, SHOTS[s][0], c)
        self.scene.camera = self.cam[1]
        path = {1: (0, 17), 2: (35,), 3: (53,), 4: (85, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98, 120), 5: (206,), 6: (120,)}
        for s, fs in path.items():
            v = {f: stage.VIEWS[f] for f in fs}
            if s == 4 and self.pull:
                end = A(v[120][:3])
                v = {f: (*(end + (A(c[:3]) - end) * self.pull), *c[3:]) for f, c in v.items()}
            elif s == 4:
                v = {f: self.way_back(f) for f in v}
                key(self.cam[s].data, 'lens', s, [({120: 104}.get(f, f), c[5] * 36 / 1920) for f, c in v.items()])
            when = {120: 104} if s == 4 else {120: 251}
            key(self.cam[s], 'location', s, [(when.get(f, f), tuple(c[:3])) for f, c in v.items()])
            key(self.cam[s], 'rotation_euler', s, [(when.get(f, f), (math.pi / 2 - c[3], 0., -c[4])) for f, c in v.items()])
            if s != 4 or self.pull: self.cam[s].data.lens = np.mean([c[5] for c in v.values()]) * 36 / 1920
        # one small bright lamp by each camera is only for the spark in the eyes
        for s, d in {1: 3.2, 3: 3.5, 4: 2.6, 5: 1.95, 6: 3.7}.items():
            b = L.area(f'Eye spark {s}', (0, 0, 0), (0, 0, -1), .12 * d, 5. * d * d, 5600)
            b.parent, b.location, b.rotation_euler = self.cam[s], (-.11 * d, .16 * d, 0.), (0., 0., 0.)
            b.visible_diffuse = b.visible_transmission = b.visible_volume_scatter = False
            show(b, s)
            if s == 3:  # they look up and to the side, so their lamp hangs high on the right. It mirrors in the upper part of the iris
                b.parent, b.data.size = None, 1.15
                b.location = at(53, 860, 420, y=4.76) + A(2.05, -.75, 2.05)
                b.rotation_euler = (Vector(at(53, 860, 420, y=4.76)) - b.location).to_track_quat('-Z', 'Y').to_euler()
                b.data.energy = 950.
            if s == 6:
                b.scale, b.data.energy = (.45,) * 3, .9 * d * d
            if s == 4:  # near his face it is a small spot, or it would mirror as a big disc
                key(b, 'scale', s, [(85, (.34,) * 3), (91, (.40,) * 3), (104, (.50,) * 3)])
                key(b.data, 'energy', s, [(85, .60 * d * d), (91, .8 * d * d), (104, 1.0 * d * d)])
        # a soft lamp near Dad's face in the star shot, too close to him to reach the tree
        b = L.area('Face fill', (0, 0, 0), (0, 0, -1), .9, 21, 5400)
        b.parent, b.location = self.cam[5], (-.62, .22, -.42)
        b.rotation_euler = (Vector((.26, -.04, -1.96)) - b.location).to_track_quat('-Z', 'Y').to_euler()
        show(b, 5)
        for s, (f, d) in {1: (3.2, 3.1), 2: (5.6, 1.6), 3: (2.9, 3.22), 5: (2.2, 1.95), 6: (7., 3.7)}.items(): self.focus(s, f, [(SHOTS[s][0], d)])
        self.focus(4, [(85, 3.4), (93, 4.4), (104, 7.)], [(85, 1.13), (93, 2.18), (98, 3.0), (104, 3.45)])  # in the wide view Mum and the Boy are sharp too

    def way_back(self, f):
        """The pull from Dad's face to the wide view. He sits nearer to the wide camera and is smaller by the same share. The camera comes closer by that share too,
        and a slightly longer lens (13% at the start, 0 at the end) gives the sofa behind him its measured size again. Dad himself never moves. At the start the camera also looks a little further right and up (25 points each)."""
        deep, sofa, c = 3.79, stage.ROOM['sofay'], stage.VIEWS[f]
        far, near = at(120, *self.DAD, y=deep), at(120, *self.DAD, y=deep * self.SIT)
        d, start = (deep - c[1]) * self.SIT, float(ease(98, 84, f))
        zoom = (sofa - near[1]) / (sofa - c[1] - d)
        late = float(np.exp(-((f - 91) / 2.6) ** 2)) * (f < 98)  # in the fast part a longer lens and a small turn, so the table and the Boy do not come in too early
        zoom += .11 * late
        long = c[5] * zoom
        u, v = stage.see(f, far)
        stage.VIEWS['pull'] = view = (0., 0., 0., c[3] - 25 * start / long, c[4] + (25 * start + 56 * late) / long, long)
        p = near - at('pull', u + 28 * start, v - 3 * start, y=1.) * d * zoom
        return (*p, *view[3:])

    def focus(self, s, stop, keys):
        c = self.cam[s].data
        c.dof.use_dof = True
        key(c, 'dof.aperture_fstop', s, stop if isinstance(stop, list) else [(SHOTS[s][0], stop)])
        key(c, 'dof.focus_distance', s, keys)

    # ---------- people ----------
    def _person(self, name, poses, scale, legs=None):
        q = person.Person(name, cast.PEOPLE[name], cast.LOOK[name], self.mats)
        a = rig.Actor(name, poses, scale, q, legs)
        self.people[name] = a
        return a, q

    def _hair(self, name, tag, shots, way=None, **kw):
        """One groom. It hangs on the head and shows only in the given shots. way: the turn, nod and tilt it was made for, then long hair hangs from the body."""
        q = self.people[name].head
        if not self.groom or not set(shots) & set(self.shots): return
        out = hair.STYLE[name](q.h, hair.material(f'{name} hair'), **kw)
        if way:
            spot = L.link(bpy.data.objects.new(f'{name}_{tag}_hair_hangs', None))
            rig.on_bone(spot, self.people[name].rig, 'chest', self._turned(self.people[name], *way))
            group = hair.hang(spot)
            for o in out: o.modifiers.new('Hang', 'NODES').node_group = group
        for o in out:
            o.name = f'{o.name}_{tag}'
            o.parent = q.root
            show(o, *shots)

    def mum(self):
        a, q = self._person('mum', ('mum_hold', 'mum_rest'), 1.22)
        for p, s in (('mum_hold', (1, 4, 6)), ('mum_rest', (3,))):
            for o in a.wear[p]: show(o, *s)
        self.mum_kneel = self._lap(a, 'mum')
        for tag, shots, *way in (('low', (1,), 3, 27, -2, 0, 8), ('up', (3,), 42, 1, 9), ('wide', (4, 6), 16, 7, 1, 8, 0, .93)):
            self._hair('mum', tag, shots, way, body=self.shoulders(a, way), down=self.down(way), **dict(up=dict(ends=(-.215, -.300)), low=dict(ends=(-.232, -.245), wavy=1.15), wide=dict(wavy=1., calm=.045)).get(tag, {}))
        for s in 'LR': show(a.head.eye[s], 1, 3, 4, 6)

    def boy(self):
        a, q = self._person('boy', ('boy_hold', 'boy_rest'), 1.15)
        for p, s in (('boy_hold', (1, 4, 6)), ('boy_rest', (3,))):
            for o in a.wear[p]: show(o, *s)
        self.boy_kneel = self._lap(a, 'boy')
        self._hair('boy', 'all', (1, 3, 4, 6))

    def dad(self):
        a, q = self._person('dad', ('dad_sit',), 1., 'dad_sit')
        for o in a.wear['dad_sit']: show(o, 4, 5, 6)
        for o in a.legwear: 
            if o.parent == a.rig: show(o, 4, 6)
        self._hair('dad', 'all', (1, 4, 5, 6))
        if 1 in self.shots:
            w = rig.Actor('dad_walker', ('dad_walk',), 1., None, 'dad_walk')
            self.people['walker'] = w
            for o in w.wear['dad_walk'] + [o for o in w.legwear if o.parent == w.rig]: show(o, 1)

    def shoulders(self, a, way):
        """The body as the hair sees it from a turned head: in head space."""
        M = self._turned(a, *way)
        J, k = W.POSE[a.poses[0]], W.SIZE[a.name]
        f = W.body(J, k, -.020)
        R, t = np.array(M)[:3, :3], np.array(M)[:3, 3]
        return lambda p: f(p @ R.T + t)

    def _turned(self, a, turn, nod, tilt=0., neck=0., bow=0., small=1.):
        """Head space to person space for a turned head. neck, bow: turn and nod of the neck below it. small: size of the head."""
        n = a.rig.data.bones['neck'].matrix_local
        b = a.rig.data.bones['head'].matrix_local
        e = Matrix.Rotation(rad(turn), 4, 'Y') @ Matrix.Rotation(rad(nod), 4, 'X') @ Matrix.Rotation(rad(tilt), 4, 'Z') @ Matrix.Scale(small, 4)
        return n @ Matrix.Rotation(rad(neck), 4, 'Y') @ Matrix.Rotation(rad(bow), 4, 'X') @ n.inverted() @ b @ e @ b.inverted()

    def down(self, way):
        a = self.people['mum']
        return np.array(self._turned(a, *way))[:3, :3].T @ A(0, 0, -1.)

    def _lap(self, a, who):
        """Kneeling legs under the table: only seen in the dark there."""
        J = {k: A(v) for k, v in W.POSE[a.poses[0]].items()}
        z0 = dict(mum=-.905, boy=-.745)[who]
        k = dict(mum=1., boy=.74)[who]
        f = lambda p: W.joins(.04, *[W.join(W.limb(p, J['hips'] + A(s * .07 * k, 0, -.02), A(s * .12 * k, -.32 * k, z0 + .085 * k), .085 * k, .068 * k), W.limb(p, A(s * .12 * k, -.32 * k, z0 + .085 * k), A(s * .11 * k, .10 * k, z0 + .055 * k), .066 * k, .045 * k), .02) for s in (1, -1)], W.egg(p, J['hips'] + A(0, .02, -.02), (.135 * k, .11 * k, .11 * k)))
        p, q = solid.surface(f, (-.30, -.48, z0 - .02), (.30, .30, J['hips'][2] + .14), .011)
        w = .004 * np.sin(p @ A(60., 90., 30.)) * np.sin(p @ A(-40., 50., 70.))
        ob = solid.mesh(who + '_kneeling', p + unit(p - p.mean(0)) * w[:, None], q, W.knit(who + ' trousers', W.hexa('#2b3b55' if who == 'mum' else '#1b2036'), deep=.0004, fuzz=.1), np.stack([p[q][..., 0], p[q][..., 2]], -1))
        rig.bind(ob, a.rig, {'hips': np.ones(len(p))})
        show(ob, 1, 4, 6)
        return ob

    # ---------- things of the set ----------
    def things(self):
        r = self.set
        if self.shots == (3,):  # the close shot of Mum and the Boy sees only this much of the room
            for k in ('tiles', 'wall', 'kitchen', 'sofa', 'curtain'): r[k] = getattr(room, k)()
            self.close_set()
            return
        for k in ('tiles', 'rug', 'wall', 'kitchen', 'sofa', 'tree', 'curtain', 'table', 'books', 'chair'):
            r[k] = getattr(room, k)()
        r['books'].parent = r['table']
        wide = (1, 3, 4, 5, 6)
        for k, o in list(r.items()):
            if k not in ('books',): show(o, *(wide if k not in ('table', 'chair') else (1, 4, 6) if k == 'table' else (1, 4, 5, 6)))
        for s in wide: put(r['tree'], s, (2.39, 8.5, 0.) if s in (4, 6) else (2.46, 8.5, 0.), 0, .94 if s in (4, 6) else 1.)
        show(bpy.data.objects['window'], 1, 3, 4, 6)  # in the close star shot the bright window would sit right beside Dad
        put(r['tree'], 5, at(206, 1390, 1040, d=5.2) * A(1, 1, 0) + A(0, 0, -.55), 40)
        c = at(0, 1012, 752, z=stage.ROOM['tablez'])
        put(r['table'], 1, (c[0], c[1], 0.))
        put(r['chair'], 1, (.79, 4.37, 0.), -45, .92)
        for s in (4, 6): put(r['chair'], s, (.784, 3.33, 0.), -46, .86)
        lens, far = A(stage.VIEWS[206][:3]), A(2.15, 7.35, .14)
        put(r['chair'], 5, lens + (far - lens) * .75 - A(0, 0, .16), -70, 1.)
        if 3 in self.shots: self.close_set()
        self.star_set()
        self.bits()

    def star_set(self):
        """In the close star shot the lens is low: the sofa seat comes up a little and the two cushions are smaller, so one sees the seat under them."""
        y, c = stage.ROOM['sofay'], stage.VIEWS[206]
        up = float(at(206, 300, 838, y=y - .10)[2]) - .575
        size = lambda wide, d: wide * (y - d - c[1]) / c[5]
        new = {f'sofa_seat{i}': (0., 0., up) for i in range(3)}
        new['cushion_stripes'], new['cushion_ochre'] = at(206, 140, 690, y=y - .24), at(206, 345, 705, y=y - .20)
        scale = dict(cushion_stripes=size(330, .24) / .56, cushion_ochre=size(270, .20) / .50)
        for k, place in new.items():
            o = bpy.data.objects[k]
            home = tuple(o.location)
            for s in SHOTS:
                if s != 5 and 3 in self.shots and k in scale: continue  # close_set has these
                key(o, 'location', s, [(SHOTS[s][0], tuple(place) if s == 5 else home)])
                if k in scale: key(o, 'scale', s, [(SHOTS[s][0], (scale[k] if s == 5 else 1.,) * 3)])
        for o in bpy.data.objects['sofa_arm_R'], bpy.data.objects['sofa_base'], bpy.data.objects['sofa_frame_low']:  # behind the penguin the sofa ends, so the dark corner of the room shows between him and Dad
            show(o, *(s for s in SHOTS if s != 5))

    def close_set(self):
        """Behind Mum and the Boy the room is dressed a little differently: open shelves, the wall further right, the sofa a bit to the left."""
        r, x = self.set, lambda u: at(53, u, 300, y=stage.ROOM['kitchen'])[0]
        r['shelves'] = room.shelves(x(1484), x(1732), x(1790))
        show(r['shelves'], 3)
        f = bpy.data.objects['fridge']  # its blue edge shows beside Mum
        x0, y0, z0 = f.location
        for s in SHOTS: key(f, 'location', s, [(SHOTS[s][0], (x0 - (.28 if s == 3 else 0.), y0, z0))])
        for k, d in (('wall', .60), ('sofa', -.16)):
            for s in SHOTS: key(r[k], 'location', s, [(SHOTS[s][0], (d if s == 3 else 0., 0., 0.))])
        y = stage.ROOM['sofay']
        for name, place, size in (('stripes', (-.310, y - .27, .712), 1.42), ('ochre', (.13, y - .20, .80), 1.15), ('orange2', (-2.535, y - .25, .78), 1.22), ('orange1', (-2.12, y - .2, .74), 1.)):
            o = bpy.data.objects['cushion_' + name]
            home = tuple(o.location)
            for s in SHOTS:
                key(o, 'location', s, [(SHOTS[s][0], place if s == 3 else home)])
                key(o, 'scale', s, [(SHOTS[s][0], (size if s == 3 else 1.,) * 3)])
