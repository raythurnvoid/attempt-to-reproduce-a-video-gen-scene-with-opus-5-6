"""Shot 2: the decorations hang in the air for a moment and fall. A small set of its own under a pale ceiling, 40 m beside the room.
Every piece has a few keys: picture place (u, v), distance from the camera in metres, turn. Places and sizes are single measured points, the forms are the props of the film."""
import math
import bpy
import numpy as np
from mathutils import Vector
import decor
import look as L
import props as Q
import room
from head import A, rad, unit
from moves import glide, key, show
from solid import curve, mesh
from stage import at

P = lambda u, v, d: at(35, u, v, d=d)
TIMES = (18, 35, 45, 51)


def fly(ob, keys, turn):
    glide(ob, 'location', 2, [(f, tuple(P(u, v, d))) for f, u, v, d in keys])
    glide(ob, 'rotation_euler', 2, turn, deg=True)


def build():
    out = []
    # the ceiling and the wall that meets it low on the right
    x, y, z = 40., 3.4, 1.
    white, trim, blue = room.paint('Ceiling pale', '#d5c5c3', .9, .02), room.paint('Ceiling trim', '#cdbfba', .7, .02), room.paint('Toss wall', '#5d6b82', .8, .04)
    out.append(L.mesh_object('toss_ceiling', [(x - 6, y, z - 5), (x + 6, y, z - 5), (x + 6, y, z + 5), (x - 6, y, z + 5)], [(0, 1, 2, 3)], material=white))
    a, b = at(35, 1590, 1080, y=y), at(35, 1920, 832, y=y)
    d = unit(b - a)
    a, b = a - d * 3, b + d * 3
    n = A(d[2], 0, -d[0]) * (1 if d[0] > 0 else -1)  # from the edge away from the ceiling's middle
    for name, s, e, near, deep, m in (('toss_trim', -.095, .0, .004, .055, trim), ('toss_wall', .0, .0, .055, 3.2, blue)):  # a slanted trim, then the wall that comes to us
        v = [a + n * s - A(0, near, 0), b + n * s - A(0, near, 0), b + n * e - A(0, deep, 0), a + n * e - A(0, deep, 0)]
        out.append(L.mesh_object(name, [tuple(q) for q in v], [(0, 1, 2, 3)], material=m))
    # balls: cap angle on the picture (0 right, 90 up) and how far the cap leans to us
    cap = lambda rows: [(f, (lean, 90 - ang, 0.)) for f, ang, lean in rows]
    b = Q.ball('toss_red_high', 'frost', .034)
    fly(b, [(18, 375, 470, .92), (26, 363, 381, .93), (35, 335, 346, .89), (40, 300, 354, .83), (45, 245, 387, .72), (48, 190, 430, .655), (51, 126, 490, .57), (52, 100, 515, .54)], cap([(18, 235, -15), (26, 258, -12), (35, 276, -5), (40, 300, 0), (45, 332, 5), (48, 362, 8), (51, 390, 10), (52, 399, 10)]))
    out.append(b)
    b = Q.ball('toss_red_low', 'frost', .034)
    fly(b, [(18, 354, 747, .765), (26, 270, 777, .72), (30, 225, 855, .67), (35, 156, 1026, .60), (40, 60, 1330, .52), (52, -300, 2300, .4)], cap([(18, 92, 12), (30, 96, 14), (52, 120, 30)]))
    out.append(b)
    b = Q.ball('toss_gold_low', 'gold', .034)
    fly(b, [(18, 624, 609, .84), (26, 576, 555, .815), (30, 543, 555, .775), (35, 495, 588, .72), (40, 420, 672, .62), (45, 282, 870, .485), (48, 170, 1030, .42), (52, 0, 1400, .34)], cap([(18, 186, 25), (26, 170, 28), (35, 141, 30), (40, 112, 28), (45, 80, 24), (52, 60, 20)]))
    out.append(b)
    b = Q.ball('toss_gold_high', 'gold', .034)
    fly(b, [(18, 1098, 321, .80), (26, 1134, 198, .77), (30, 1170, 141, .735), (35, 1227, 75, .655), (40, 1335, 0, .567), (45, 1545, -90, .455), (52, 2100, -260, .32)], cap([(18, 250, -100), (35, 235, -115), (52, 215, -130)]))
    out.append(b)
    b = Q.ball('toss_red_far', 'red', .034)
    fly(b, [(18, 1018, 424, 1.50), (30, 1052, 405, 1.46), (35, 1066, 392, 1.42), (40, 1100, 380, 1.34), (45, 1161, 385, 1.24), (48, 1194, 430, 1.12), (51, 1234, 492, .94), (52, 1246, 515, .90)], cap([(18, 260, 10), (52, 285, 30)]))
    out.append(b)
    # the star: leans right, turns upright and rushes at us
    s = Q.star('toss_star', .105)
    fly(s, [(18, 972, 435, 1.20), (26, 960, 378, 1.10), (30, 958, 369, 1.06), (35, 955, 375, 1.02), (40, 954, 400, .900), (45, 953, 500, .670), (48, 960, 620, .515), (51, 966, 876, .365), (52, 968, 985, .325)],
        [(18, (10, 29, 8)), (26, (6, 24, 6)), (35, (0, 16, 2)), (40, (-4, 10, 0)), (45, (-8, 8, 0)), (51, (-12, 6, 2)), (52, (-13, 6, 2))])
    out.append(s)
    # a loose blue bulb
    bp, bq = Q.lathe(Q.BULB, 24)
    sp, sq = Q.lathe(Q.SOCKET, 18)
    lone = Q.join_meshes('toss_bulb', [(bp, bq, 0), (sp, sq, 1)], [Q.bulb_mat('blue'), Q.wire_mat()])
    lone['glow'] = 0.
    lone.scale = (1.3,) * 3
    fly(lone, [(18, 948, 669, 2.0), (26, 936, 560, 1.95), (35, 855, 470, 1.8), (40, 804, 384, 1.6), (45, 729, 300, 1.35), (48, 625, 255, 1.12), (51, 414, 200, .90), (52, 330, 185, .84)], [(18, (35, 140, 0)), (35, (30, 200, 0)), (45, (52, 235, 4)), (52, (66, 252, 10))])
    out.append(lone)
    # the strings: at each moment only the top, the width and the distance are given, the form is our own arch with own waves
    near = {18: (1.40, (915, 420), 740, 1390), 35: (1.34, (980, 378), 645, 1462), 45: (1.22, (1000, 405), 536, 1746), 51: (1.08, (1100, 440), 490, 1910)}
    far = {18: (2.4, (1095, 420), (1240, 1110)), 35: (2.3, (1100, 440), (1250, 1110)), 45: (2.1, (1150, 470), (1320, 1130)), 51: (1.9, (1240, 560), (1450, 1200))}
    fuzzy = {18: (1.55, (960, 1190), (1240, 920), (1450, 700), (1570, 560)), 35: (1.50, (1050, 1190), (1255, 890), (1450, 650), (1770, 545)), 45: (1.40, (1310, 1210), (1440, 960), (1650, 710), (2010, 620)), 51: (1.24, (1570, 1240), (1720, 1000), (1920, 800), (2240, 690))}  # where it comes in, two places on its bend, its end

    def timing(ob):
        k = ob.data.shape_keys
        for i in range(1, len(TIMES)):
            row = [(f, 1. if f == TIMES[i] else 0.) for f in TIMES]
            if i == len(TIMES) - 1: row.append((52, 1. + 1. / (TIMES[-1] - TIMES[-2])))
            k.key_blocks[str(i)].slider_max = 2.
            key(k, f'key_blocks["{i}"].value', 2, row, how='LINEAR')
    to_us = lambda p: np.tile(A(0, -1., .25), (len(p), 1))
    line = lambda d, way, bow=0.: [P(u, v, d + bow * math.sin(math.pi * i / (len(way) - 1))) for i, (u, v) in enumerate(way)]
    string = lambda t: line(near[t][0], decor.arch(*near[t][1:], seed=4) + np.random.default_rng(3).normal(0, 9., (19, 2)) * A([0] + [1] * 17 + [0])[:, None], .16)
    behind = lambda t: line(far[t][0], decor.swing(*far[t][1:], -.05, seed=8))
    thick = lambda t: line(fuzzy[t][0], fuzzy[t][1:])
    out += decor.morph([Q.lights(f'toss_string_{t}', string(t), to_us, count=13, seed=6, colors=('red', 'green', 'red', 'red', 'green', 'blue', 'yellow', 'green', 'green', 'blue', 'yellow', 'yellow', 'red'), wire=.0034, size=1.3, aside=(1.05, 1.5))[0] for t in TIMES], 'string', timing)
    out += decor.morph([Q.lights(f'toss_string_far_{t}', behind(t), to_us, count=8, seed=9, colors=('green', 'green', 'red', 'red', 'yellow', 'green', 'red', 'blue'), wire=.0034, size=.85, aside=(1.0, 1.5))[0] for t in TIMES], 'string', timing)
    out += decor.morph([Q.tinsel(f'toss_tinsel_{t}', thick(t), r=.060, count=7000, seed=12, width=.0030, short=.74, bend=.14, lean=.20, core='#b3202f', mat=Q.tinsel_mat('Tinsel bright', '#cc2436', .24, .30, .5, .38)) for t in TIMES], 'tinsel', timing)
    # light: a big soft bounce from the floor, a soft window from the left, a little from the right, and the bright patch low on the ceiling
    for name, loc, to, size, watts, kelvin in (('Toss window', (37.6, -.7, .6), (40., 1.2, 1.1), 1.6, 36, 5600), ('Toss side', (42.4, .2, 1.8), (40., 1.4, 1.), 1.6, 15, 6000), ('Toss floor', (40., .3, -1.5), (40., 1.6, 1.), 1.5, 215, 5400), ('Toss patch', tuple(at(35, 640, 1750, y=2.45)), tuple(at(35, 760, 1000, y=3.4)), .7, 24, 7000)):
        out.append(L.area(name, loc, to, size, watts, kelvin))
    # two small hard lamps that only the tinsel sees: they make the bright points on its strips
    only = bpy.data.collections.new('Tinsel only')
    for o in out:
        if o.name.startswith('toss_tinsel'): only.objects.link(o)
    for i, (loc, watts) in enumerate((((38.6, .6, -.4), 520), ((41.6, .8, 1.9), 420))):
        g = L.area(f'Toss glint {i}', loc, (40.6, 1.6, .9), .10, watts, 5600)
        g.light_linking.receiver_collection = only
        out.append(g)
    for o in out:
        show(o, 2)
        if 'glow' in o: o['glow'] = 1.6  # the string is on, but the daylight is stronger
    return out
