"""The Boy's own head: one hand-placed mesh of about 900 points with whole face poses. Used only for him.

How it is made: a grid of rows (crown to neck) and columns (nose line to the back of the head) wraps the head. Holes in the grid hold closed loops of
points: 16 round each eye, 20 round the mouth, 10 round each ear, 4 round each nostril. All numbers are typed by hand in millimetres for this child.
A pose is a full second set of places for lids, lips, cheeks, jaw and brows. No slider formula of the other heads is used here, and nothing reads a picture.
Head space: middle between the eyes = 0, the face looks to -Y, +X is his left side, +Z is up."""
import math
import numpy as np

A = lambda *v: np.array(v if len(v) > 1 else v[0], float)
ROWS, COLS = 21, 16
EYE, MOUTH, EAR, NOSTRIL = 'eye', 'mouth', 'ear', 'nostril'
BALL, EYE_AT = 33., A(47.8, -52., 0.)  # size and place of his left eyeball

# ---------- the calm face: rows of (x, y, z) from the nose line outwards ----------
FACE = {
    4: [(0, -91, 60), (14, -91, 60), (28, -89, 61), (42, -85, 61), (56, -77, 60), (69, -66, 59), (80, -53, 57), (90, -37, 54), (98, -19, 51), (104, 2, 49)],
    5: [(0, -91, 36), (11, -91, 35), (19, -90, 33), (26, -88.5, 30), (38, -88.5, 33), (51, -84.5, 34), (63, -77, 32), (75, -65.5, 28), (86, -50, 21), (98, -23, 21), (105, 4, 24)],
    6: [(0, -88, 15), (8, -88, 14), (14.5, -86.5, 13), (20.5, -84.8, 13), None, None, None, None, (88, -49, 8), (100, -20, 8), (104, 7, 10)],
    7: [(0, -89.5, -2), (6.5, -89, -2), (12.5, -86, -2), (18, -81.3, -3), None, None, None, None, (89, -48, -6), (101, -18, -6), (104, 9, -4)],
    8: [(0, -101, -18), (8, -99, -18), (15, -91.5, -19), (22, -85, -21), (34, -86.5, -28.5), (47, -86, -32), (60, -80.5, -31.5), (73, -70, -28), (87, -51.5, -22), (100, -19, -21), (103, 10, -20)],
    9: [(0, -121, -38), (10.5, -118, -38.5), (19.5, -106, -41), (25, -91, -39), (35.5, -89, -43), (48, -89, -45.5), (62, -83.5, -45), (75.5, -72, -41.5), (88, -53, -37), (100, -19, -36), (103, 10, -38)],
    10: [(0, -117, -51.5), (8, -114, -52), (19.5, -104, -52), (26, -92, -51), (37, -90.5, -57), (49.5, -88.5, -60), (63, -82, -60), (76.5, -70, -57), (88, -52, -53), (98.5, -19, -53), (101.5, 9, -56)],
    11: [(0, -101, -57), (8, -100.5, -57.3), (17, -97.5, -58), (27, -93, -64), (38, -90, -73), (50.5, -84.5, -76), (64, -76, -76), (76, -63.5, -73), (86.5, -46.5, -71), (96, -17, -70), (98.5, 9, -71)],
    12: [None, None, None, None, (39, -87.5, -91), (51, -80.5, -93), (63, -70.5, -93), (74, -57.5, -91), (83, -41, -89), (91, -15, -87), (92.5, 10, -86)],
    13: [(0, -92, -116), (9, -91.5, -115.5), (18, -89.5, -114), (28, -86, -111), (38, -81, -107.5), (48, -74, -109), (58.5, -64, -109), (68, -51, -107), (76.5, -35, -104), (83, -12, -101.5), (84, 10, -101)],
    14: [(0, -93, -128), (9, -92, -127.5), (17.5, -88.5, -126), (26.5, -82.5, -123.5), (35.5, -75, -121), (44.5, -66, -121), (53, -55.5, -120), (61, -42.5, -118), (67.5, -27, -116), (72, -7, -114), (72, 13, -113)],
    15: [(0, -80, -141), (8.5, -79, -140.5), (16.5, -75, -139), (24.5, -68.5, -136.5), (32, -60.5, -134.5), (39.5, -51, -132.5), (46, -40, -130), (51.5, -27, -127), (55.5, -12, -124.5), (57.5, 4, -122.5), (56.5, 18, -121)],
    16: [(0, -50, -143), (8, -49, -143), (15, -46, -142.5), (21.5, -41, -141.5), (27, -34, -141), (32, -25.5, -140), (36.5, -16, -139), (40, -5, -138), (42.5, 7, -137), (43.5, 18, -136), (43, 28, -135)]}
BACK = {4: 160, 5: 158, 6: 154, 7: 149, 8: 141, 9: 131, 10: 119, 11: 108, 12: 98, 13: 89, 14: 82, 15: 77, 16: 74}  # y of the back of the head and the nape
TURN = np.radians([0, 9, 18, 27, 37, 47, 57, 67, 78, 90, 102, 112, 122, 140, 160, 180])


def skull():
    """All places of the calm grid. The upper skull is a plain egg, it lies under the hair."""
    g = {}
    c, r = A(0, 36, 50), A(111, 125, 107)
    for row, (z, back) in {0: (151, 9), 1: (138, 0), 2: (116, 0), 3: (89, 0)}.items():
        k = math.sqrt(max(0, 1 - ((z - c[2]) / r[2]) ** 2))
        for i, t in enumerate(TURN):
            g[row, i] = A(r[0] * k * math.sin(t), c[1] + back - r[1] * k * math.cos(t), z)
    for row, line in FACE.items():
        for i, p in enumerate(line):
            if p: g[row, i] = A(p)
        k = math.sqrt(1 - ((57 - c[2]) / r[2]) ** 2)
        if row == 4: g[4, 10] = A(108, 22, 48)
        x, y, z = g[row, 10]
        for i, f in zip(range(11, 16), np.radians([20, 38, 58, 76, 90])):
            wide = x + (5 * math.sin(2 * f) if row < 9 else 2 * math.sin(2 * f))
            g[row, i] = A(wide * math.cos(f) ** .82 if i < 15 else 0, y + (BACK[row] - y) * math.sin(f), z + (1.5 if row > 10 else 0) * math.sin(f))
    for row, (z, y, rx, ry) in {17: (-151, 30, 37.5, 39), 18: (-172, 33, 37, 38), 19: (-215, 36, 39.5, 40), 20: (-290, 42, 47, 47)}.items():
        for i, t in enumerate(TURN): g[row, i] = A(rx * math.sin(t), y - ry * math.cos(t), z + (3 if row == 17 else 0) * math.cos(t))
    return g


# ---------- the loops ----------
EYE_HOLE = [(7, 3), (6, 3), (5, 3), (5, 4), (5, 5), (5, 6), (5, 7), (5, 8), (6, 8), (7, 8), (8, 8), (8, 7), (8, 6), (8, 5), (8, 4), (8, 3)]  # inner corner, upper lid, outer corner, lower lid
MOUTH_HOLE = [(11, 0), (11, 1), (11, 2), (11, 3), (11, 4), (12, 4), (13, 4), (13, 3), (13, 2), (13, 1), (13, 0)]  # upper middle, corner, lower middle
EAR_HOLE = [(7, 10), (7, 11), (7, 12), (8, 12), (9, 12), (10, 12), (10, 11), (10, 10), (9, 10), (8, 10)]
NOSTRIL_HOLE = [(10, 1), (10, 2), (11, 2), (11, 1)]
SIDEWAYS = A(-37, -27, -14, 1, 16, 30, 42, 51), A(47, 32, 15, -2, -18, -32)  # where the lid points sit, in degrees to the side seen from the middle of the ball


def direction(a, e):
    a, e = np.radians(a), np.radians(e)
    return np.stack([np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)], -1)


def eye_loops(p, grid):
    """Loops 1..6 from the soft skin round the eye to the back of the lid edge. The lids lie on the eyeball in every pose."""
    a = np.concatenate([[p['inner'][0]], SIDEWAYS[0], [p['outer'][0]], SIDEWAYS[1]])
    e = np.concatenate([[p['inner'][1]], p['up'], [p['outer'][1]], p['low']]).astype(float)
    edge = np.stack([a, e], -1)
    home = np.array([grid[q] for q in EYE_HOLE]) - EYE_AT
    far = np.stack([np.degrees(np.arctan2(home[:, 0], -home[:, 1])), np.degrees(np.arctan2(home[:, 2], np.hypot(home[:, 0], home[:, 1])))], -1)
    way = far - edge
    way[:, 0] *= np.concatenate([[1], np.full(8, .45), [1], np.full(6, .45)])
    way /= np.linalg.norm(way, axis=1, keepdims=True)
    fold = np.concatenate([[p.get('fold_in', 5)], p['fold_up'], [p.get('fold_out', 8)], p['fold_low']]).astype(float)[:, None]
    r = lambda k, d: np.concatenate([[d], np.broadcast_to(p.get(k, (d, d))[0], 8), [np.mean(p.get(k, (d, d)))], np.broadcast_to(p.get(k, (d, d))[1], 6)])[:, None]
    ball = lambda q, rad_: EYE_AT + direction(q[:, 0], q[:, 1]) * rad_
    crease = ball(edge + way * fold, r('r_fold', 36.2))
    plate = ball(edge + way * fold * .48, r('r_lid', 36.0))
    out = home + EYE_AT
    puff = np.concatenate([[.4], np.full(8, p.get('puff', (.7, .6))[0]), [.3], np.full(6, p.get('puff', (.7, .6))[1])])[:, None]
    mid = (crease + out) / 2
    mid = mid + (mid - EYE_AT) / np.linalg.norm(mid - EYE_AT, axis=1, keepdims=True) * puff
    return [mid, crease, plate, ball(edge, 35.1), ball(edge, 33.25), ball(edge + way * 9, 33.2)]


def mouth_loops(p, grid):
    """Loops 1..9: skin round the lips, the edge of the red, the full part, the line where the lips meet, then the inside of the mouth."""
    x, y, z = (A(p[k]) for k in 'xyz')
    line = np.stack([x, y, z], -1)
    up = np.arange(11) < 5
    s = np.where(up, 1., -1.)
    s[5] = 0
    high = np.concatenate([p['upper'], [0], p['lower']]).astype(float)
    pad = np.concatenate([p.get('pad_up', (3.4, 3.6, 3.2, 2.2, 1.)), [0], p.get('pad_low', (1., 2.4, 3.4, 3.8, 3.9))]).astype(float)
    side = np.zeros(11)
    side[[4, 5, 6]] = .55, 1., .55
    side[[3, 7]] = .18
    move = lambda o, h, w, d: o + np.stack([side * w, -d, s * h], -1)
    full = move(line, high * .50, 1.2, pad)
    red = move(line, high * 1.0, 2.4, pad * p.get('edge', .72))
    skin = move(line, high * 1.0 + 3.2 * np.concatenate([[.9, 1.1, 1, .9, .7], [0], [.7, .9, 1, 1, 1]]), 5.0, pad * p.get('skin', .55) - A(p.get('tuck', np.zeros(11))))
    home = np.array([grid[q] for q in MOUTH_HOLE])
    mid = (skin + home) / 2 + np.stack([np.zeros(11), -A(p.get('puff', (-.4, .5, .8, 1., 1., 1., .8, .4, -.4, -1.2, -1.5))), np.zeros(11)], -1)
    c = line.mean(0)
    back = lambda k, dy, dz: np.stack([x * k, y + dy, z + s * dz], -1)
    deep = np.stack([x * .5, np.full(11, -44.), c[2] + s * 6.], -1)
    return [mid, skin, red, full, line, back(1., 5., 2.6), back(.97, 14., 7.), back(.82, 32., 9.), deep]


def ear_loops(p, grid):
    """The ear stands out from the head: up its back, over the rolled rim, down into the bowl."""
    o, turn = A(103.5, 13, -29), np.radians([128, 92, 56, 20, -18, -54, -90, -126, -160, 160])  # 0 = back, 90 = up
    back, up = A(.66, .74, .02), A(.10, -.17, .98)
    n = np.cross(back, up)
    n = n / np.linalg.norm(n) * (1 if np.cross(back, up)[0] > 0 else -1)
    tall, wide = A(33, 35, 34.5, 32, 29.5, 30, 32.5, 31, 29, 30), A(21, 22, 25, 25.5, 23.5, 20, 17, 17, 17, 19)
    c, s = np.cos(turn), np.sin(turn)
    front = np.clip((-c - .1) / .8, 0, 1)  # 1 at the front, where the ear grows out of the cheek
    mid = o + back * 14
    ring = lambda k, h: mid + back * (wide * c * k)[:, None] + up * (tall * s * k)[:, None] + n * np.broadcast_to(h, 10)[:, None]
    deep = 1 - front * .8
    return [ring(.80 + .12 * front, -5.5 * deep + 1 * front), ring(.97, -4 * deep + 1.5 * front), ring(1.03, .5 * deep + 2.2 * front), ring(.95, 3.0 * deep + 2.0 * front), ring(.80, 1.0 * deep + 0 * front), ring(.62, -.5 * deep - 1.5 * front), ring(.42, -4.5), ring(.20, -8.)]


def nostril_loops(p, grid):
    h = np.array([grid[q] for q in NOSTRIL_HOLE])
    c = h.mean(0) + A(0, 0, .3)
    return [c + (h - c) * .54 + A(0, .2, .4), c + (h - c) * .42 + A(0, 1.5, 4.), c + (h - c) * .28 + A(0, 4., 9.)]


HOLES = {EYE: (EYE_HOLE, eye_loops), MOUTH: (MOUTH_HOLE, mouth_loops), EAR: (EAR_HOLE, ear_loops), NOSTRIL: (NOSTRIL_HOLE, nostril_loops)}
EMPTY = {(r, c) for r in (5, 6, 7) for c in range(3, 8)} | {(r, c) for r in (11, 12) for c in range(4)} | {(r, c) for r in (7, 8, 9) for c in (10, 11)} | {(10, 1)}  # cells of the grid that a hole replaces

# ---------- the poses ----------
CALM = dict(
    eye=dict(inner=(-41, -6), outer=(56, -7), up=(7.5, 18.5, 25.5, 28, 26, 20.5, 11, 1.5), low=(-13, -18.5, -21, -21.5, -19, -13), fold_up=(8, 9, 9, 9, 9, 9, 8, 8), fold_low=(8, 9, 10, 10, 9, 8)),
    mouth=dict(x=(0, 6.5, 13, 18.5, 22.5, 24.5, 22, 18, 12.5, 6.5, 0), y=(-99.5, -99, -97.5, -95, -91.5, -88.5, -91.5, -94.5, -96.5, -98, -98.5), z=(-88.6, -88.4, -88.9, -89.8, -90.8, -91.5, -91.2, -90.3, -89.4, -89.0, -89.2),
               upper=(7.0, 7.8, 6.4, 4.2, 1.9), lower=(2.4, 5.4, 7.8, 9.2, 9.6)), jaw=0.)
POSES = {}
# F053: he looks up. Brows up, mostly inside. The upper lids go up with the eyes, the lower lids rise a little. The lips part, two teeth show.
POSES['up'] = dict(
    eye=dict(inner=(-41, -4), outer=(56, -9), up=(12, 24, 31.5, 33, 30, 23, 12, 1), low=(-14, -17.5, -19, -18.5, -15.5, -10.5), fold_up=(8, 8.5, 8.5, 8, 8, 8, 8, 8), fold_low=(8, 9, 10, 10, 9, 8)),
    mouth=dict(x=(0, 8, 16, 23.2, 28.4, 31, 28, 22.8, 15.6, 7.8, 0), y=(-100.5, -100, -97.6, -93.2, -88, -84.4, -87.8, -92.6, -96.4, -98.5, -99.2), z=(-86.4, -86.3, -87.0, -88.6, -89.7, -90.0, -90.1, -90.4, -91.0, -91.5, -91.6),
               upper=(5.2, 5.8, 4.8, 3.2, 1.6), lower=(1.8, 4.2, 6.2, 7.4, 7.8), pad_up=(2.6, 2.8, 2.5, 1.8, .9)),
    grid={(4, 0): (0, -91.5, 62), (4, 3): (42, -86, 65), (4, 5): (69, -67, 62), (5, 0): (0, -91.5, 39), (5, 2): (19, -91, 39), (5, 3): (26.5, -89.5, 36.5), (5, 4): (38, -89.5, 39.5), (5, 5): (51, -85.5, 39.5), (5, 6): (63, -78, 36.5), (5, 7): (75, -66, 31), (5, 8): (86, -50, 23),
          (8, 4): (34, -87, -27), (8, 5): (47, -86.5, -30), (8, 6): (60, -81, -29.5), (9, 5): (48, -89.5, -44.5),
          (13, 0): (0, -91.5, -119), (13, 2): (18, -89, -116.7), (13, 4): (38, -80.5, -109.5), (14, 0): (0, -92.5, -131), (14, 2): (17.5, -88, -129), (14, 4): (35.5, -74.5, -123), (15, 0): (0, -79, -144), (15, 3): (24.5, -67.5, -139), (15, 6): (46, -39.5, -131.5)}, jaw=3.)
# F251: he stares. The mouth is a small dark arch with the corners down.
POSES['oh'] = dict(
    eye=dict(inner=(-41, -6), outer=(56, -7), up=(9.5, 21.5, 29, 31.5, 29.5, 23.5, 13, 2), low=(-13.5, -19.5, -22, -22.5, -20, -13.5), fold_up=(8, 8.5, 8.5, 8, 8, 8, 8, 8), fold_low=(8, 9, 10, 10, 9, 8)),
    mouth=dict(x=(0, 6, 12, 17, 20.5, 22.3, 20.5, 16.8, 11.5, 5.8, 0), y=(-103, -102.5, -100, -96, -92, -89.5, -92, -95, -97.5, -99, -99.5), z=(-83.6, -83.8, -85.4, -88.6, -92.6, -95.8, -97.4, -98.6, -99.3, -99.7, -99.8),
               upper=(6.8, 7.4, 6.2, 4.6, 2.4), lower=(2.4, 5.0, 7.0, 8.0, 8.4), pad_up=(4.2, 4.4, 3.8, 2.6, 1.2)),
    grid={(4, 0): (0, -91.5, 62), (4, 3): (42, -86, 65), (4, 5): (69, -67, 62.5), (5, 0): (0, -91.5, 38), (5, 2): (19, -91, 36.5), (5, 3): (26.5, -89.5, 34.5), (5, 4): (38, -89.5, 38.5), (5, 5): (51, -85.5, 39.5), (5, 6): (63, -78, 37), (5, 7): (75, -66, 32), (5, 8): (86, -50, 23.5),
          (11, 3): (25, -93.5, -64.5), (12, 5): (48, -80.5, -93), (13, 0): (0, -91, -124.5), (13, 2): (17.5, -88.5, -122), (13, 4): (36, -80, -113), (14, 0): (0, -90.5, -137), (14, 2): (17.5, -86, -135), (14, 4): (34.5, -73, -127.5), (15, 0): (0, -77, -149.5), (15, 3): (24, -66, -144), (15, 6): (44, -38.5, -135.5)}, jaw=8.5)
# F254: first the lids fall shut and the lips close to a small smile. The cheeks are still soft.
POSES['shut'] = dict(
    eye=dict(inner=(-41, -8.5), outer=(56, -9.5), up=(-9, -10, -10.6, -10.8, -10.6, -10.2, -9.8, -9.6), low=(-9.9, -10.5, -11, -11.2, -10.7, -9.6), fold_up=(10, 17, 24, 27, 26, 22, 16, 10), fold_low=(8, 9, 10, 10, 9, 8), r_lid=(36.3, 36.0), r_fold=(36.9, 37.6), puff=(-.8, .5)),
    mouth=dict(x=(0, 7.8, 15.5, 22.5, 27.5, 30, 27, 22, 15, 7.6, 0), y=(-99, -98.5, -96.5, -92.5, -88, -84.5, -88, -92, -95.5, -97.5, -98), z=(-88.6, -88.4, -88.4, -88.2, -87.6, -87.0, -87.9, -88.7, -88.9, -89.0, -89.2),
               upper=(5.8, 6.4, 5.4, 3.6, 1.7), lower=(2.0, 4.6, 6.8, 8.0, 8.4)),
    grid={(5, 0): (0, -91, 36.5), (5, 3): (26, -88.5, 31), (5, 5): (51, -85, 35), (8, 5): (47, -87.5, -30), (9, 5): (48.5, -90.5, -43.5), (10, 4): (36.5, -91.5, -56), (12, 5): (49.5, -80.5, -91)}, jaw=0.)
# F256: a wide closed smile. The cheeks rise and press the lower lids up, the corners go back into the cheeks.
POSES['smile'] = dict(
    eye=dict(inner=(-41, -8), outer=(56, -9), up=(-7.6, -6.8, -5.8, -5.2, -5.2, -5.9, -7.2, -8.4), low=(-8.4, -6.6, -5.7, -5.8, -6.7, -7.9), fold_up=(9, 15.5, 21, 23.5, 23, 20, 14, 9), fold_low=(7, 9, 10, 10, 9, 7), r_lid=(36.4, 36.5), r_fold=(37.0, 38.6), puff=(-1.0, .9)),
    mouth=dict(x=(0, 10, 20, 29.5, 36, 39, 35.3, 28.8, 19.5, 9.8, 0), y=(-98.5, -97.8, -94.5, -88.5, -81.5, -77, -81.5, -88, -93.5, -96.5, -97), z=(-87.6, -87.3, -86.2, -84.0, -81.3, -79.8, -81.8, -84.7, -86.8, -87.9, -88.2),
               upper=(4.6, 5.0, 4.4, 3.2, 1.6), lower=(1.9, 4.0, 5.8, 6.8, 7.2), pad_up=(2.6, 2.8, 2.6, 2.0, 1.), pad_low=(1., 2.2, 3.0, 3.3, 3.4)),
    grid={(5, 0): (0, -91, 37), (5, 2): (19, -90.5, 35), (5, 3): (26.5, -89.5, 33.5), (5, 5): (51, -85.5, 36.5), (5, 7): (75, -66, 29.5), (6, 3): (21, -86.3, 13), (7, 3): (18.5, -83, -3), (8, 3): (22, -87, -19.5), (8, 4): (34, -90, -24.5), (8, 5): (47, -91, -26.5), (8, 6): (60.5, -85, -26), (8, 7): (73.5, -73, -23.5), (9, 0): (0, -121.5, -39), (9, 2): (19.5, -106, -41), (9, 3): (24.5, -92.5, -39), (9, 4): (36, -94, -39), (9, 5): (49.5, -95.5, -40), (9, 6): (64, -88, -40), (9, 7): (77, -74, -37.5),
          (10, 2): (19.5, -103.5, -52), (10, 3): (26, -94, -51.5), (10, 4): (38, -95, -52.5), (10, 5): (51.5, -95, -53.5), (10, 6): (65.5, -87, -54), (10, 7): (77.5, -73, -52.5), (11, 0): (0, -101, -58), (11, 2): (18, -97, -59), (11, 3): (30, -93.5, -62), (11, 4): (43.5, -91, -66), (11, 5): (56, -86, -68.5), (11, 6): (67, -78, -70), (12, 4): (48, -83, -80), (12, 5): (57.5, -79, -84), (12, 6): (65.5, -69.5, -86), (13, 0): (0, -91.5, -114), (13, 2): (20, -88, -111.5), (13, 4): (42, -77.5, -102.5), (13, 6): (58, -62.5, -105), (14, 0): (0, -92.5, -127), (14, 4): (35.5, -74, -119.5)}, jaw=0.)
# F258-259: the lips open to a band of teeth. The corners are already wide, the jaw has only started.
POSES['onset'] = dict(
    eye=dict(inner=(-41, -8.5), outer=(56, -8.6), up=(-7.7, -6.6, -5.4, -4.7, -4.6, -5.1, -6.2, -7.5), low=(-7.3, -5.6, -5.0, -5.3, -6.2, -7.8), fold_up=(9, 15, 20, 22, 22, 19, 14, 8), fold_out=6, fold_low=(6, 8, 10, 10, 9, 7), r_lid=(36.6, 36.4), r_fold=(37.4, 38.0), puff=(-.8, .4)),
    mouth=dict(x=(0, 12.8, 25.6, 36.8, 44.8, 48.5, 44.4, 36.4, 25.4, 12.9, 0), y=(-99, -98, -93.4, -85.6, -77, -71.5, -75.8, -83.4, -90.4, -94.6, -95.6), z=(-82.2, -81.8, -80.4, -77.8, -74.8, -73.2, -78.4, -85.8, -91.6, -94.6, -95.4),
               upper=(4.2, 4.6, 4.0, 3.1, 1.7), lower=(2.0, 4.0, 5.6, 6.6, 7.0), pad_up=(1.6, 1.8, 1.7, 1.4, .8), pad_low=(1., 2.0, 2.7, 3.0, 3.0)),
    grid={(5, 0): (0, -91, 36), (5, 2): (19, -90.6, 33.5), (5, 3): (26.5, -89.5, 31.5), (5, 5): (51, -85.6, 36), (5, 7): (75, -66, 30), (6, 3): (21, -86.6, 13.5), (7, 3): (18.5, -83.5, -2.5), (8, 3): (22.5, -87.5, -18.5), (8, 4): (34.5, -91.5, -22.5), (8, 5): (47.5, -92.8, -24), (8, 6): (61, -87, -23.5), (8, 7): (74, -74.5, -21), (9, 0): (0, -120.5, -38.5), (9, 1): (10.8, -117.5, -39), (9, 2): (20.5, -105.5, -41), (9, 3): (26.5, -93, -38), (9, 4): (36.5, -96, -37), (9, 5): (50.5, -98, -37.5), (9, 6): (65.5, -90.5, -37), (9, 7): (78.5, -75.5, -34.5), (9, 8): (89.5, -55, -32.5),
          (10, 0): (0, -116.5, -51.5), (10, 2): (21, -103, -51.5), (10, 3): (29, -94.5, -50.5), (10, 4): (40.5, -96.5, -49.5), (10, 5): (53.5, -97, -50), (10, 6): (67.5, -89, -50.5), (10, 7): (79.5, -74, -49.5), (11, 0): (0, -100.5, -56.5), (11, 2): (20, -96.8, -58), (11, 3): (34, -93.8, -60.5), (11, 4): (50, -89.8, -62.5), (11, 5): (62.5, -86, -64.5), (11, 6): (73, -78, -66), (11, 7): (81.5, -65, -67), (12, 4): (57.5, -80, -75), (12, 5): (66, -76, -80), (12, 6): (74, -67.5, -83), (12, 7): (80.5, -56.5, -85),
          (13, 0): (0, -90, -115), (13, 1): (11, -89.5, -114.3), (13, 2): (22, -86.5, -111.5), (13, 3): (34, -80.5, -106), (13, 4): (46, -73.5, -97.5), (13, 5): (53.5, -68, -100.5), (13, 6): (60.5, -60, -102.5), (14, 0): (0, -91, -130), (14, 2): (18, -86.5, -128), (14, 4): (36.5, -72, -120.5), (14, 6): (52.5, -53.5, -119), (15, 0): (0, -77.5, -144), (15, 3): (24.5, -66.5, -139.5), (15, 6): (44.5, -39, -133)}, jaw=5.)
# F262-276: the full laugh. The jaw drops, the lower lip makes a wide flat bow, the upper lip lies thin on the teeth, the cheek pads sit high and round under the lids.
POSES['laugh'] = dict(
    eye=dict(inner=(-41, -8.8), outer=(56, -8.6), up=(-7.8, -6.4, -5.0, -4.2, -4.1, -4.7, -6.0, -7.6), low=(-7.3, -5.2, -4.5, -4.8, -5.9, -7.9), fold_up=(9, 15, 20, 22, 21.5, 19, 14, 8), fold_out=6, fold_low=(6, 8, 10, 10, 9, 7), r_lid=(36.6, 36.4), r_fold=(37.4, 38.2), puff=(-.8, .4)),
    mouth=dict(x=(0, 13.4, 26.8, 38.6, 47.2, 51.2, 47.2, 39.2, 28, 14.4, 0), y=(-99, -97.8, -92.8, -84.4, -75.4, -69.8, -73.4, -80.4, -87.2, -91, -92), z=(-81.2, -80.7, -78.9, -75.7, -72.2, -70.2, -80.4, -91.8, -100.6, -105.2, -106.2),
               upper=(4.4, 4.8, 4.2, 3.2, 1.8), lower=(2.4, 4.8, 6.8, 8.0, 8.4), pad_up=(1.3, 1.5, 1.5, 1.3, .8), pad_low=(1.2, 2.1, 2.7, 3.0, 3.0)),
    grid={(5, 0): (0, -91, 36.5), (5, 2): (19, -90.7, 34), (5, 3): (26.5, -89.6, 32), (5, 4): (38.5, -89, 35), (5, 5): (51, -85.8, 36.5), (5, 6): (63, -77.6, 34.5), (5, 7): (75, -66, 30.5), (6, 3): (21, -86.8, 14), (7, 3): (18.5, -83.8, -2), (8, 3): (23, -88, -17.5), (8, 4): (35, -92.5, -21), (8, 5): (48, -94.2, -22.5), (8, 6): (61.5, -88.5, -22), (8, 7): (74.5, -75.5, -19.5), (8, 8): (88, -53, -17), (9, 0): (0, -120, -38.5), (9, 1): (11, -117, -39), (9, 2): (21, -105, -41), (9, 3): (27.5, -93.5, -37.5), (9, 4): (37.5, -97.5, -35.5), (9, 5): (51.5, -100, -35.5), (9, 6): (67, -92.5, -35), (9, 7): (80, -77, -32.5), (9, 8): (90.5, -56, -31),
          (10, 0): (0, -116, -51.5), (10, 2): (21.5, -102.5, -51.5), (10, 3): (30, -95, -50), (10, 4): (41.5, -97.8, -48), (10, 5): (55, -98.6, -48), (10, 6): (69.5, -90.5, -48.5), (10, 7): (81.5, -75, -47.5), (10, 8): (90.5, -54, -47), (11, 0): (0, -100.5, -56), (11, 2): (21, -96.5, -57.8), (11, 3): (36, -93.8, -59.5), (11, 4): (52.5, -90, -60.5), (11, 5): (65.5, -86.5, -62.5), (11, 6): (76, -78.5, -65), (11, 7): (85, -65.5, -67), (11, 8): (91, -48, -67.5), (12, 4): (60.5, -79, -73.5), (12, 5): (68.5, -75.5, -79), (12, 6): (75.8, -67.5, -83.5), (12, 7): (82, -56.5, -86), (12, 8): (87, -41, -86),
          (13, 0): (0, -87.6, -127), (13, 1): (13, -87, -126.2), (13, 2): (26, -84, -122.8), (13, 3): (39, -77.8, -115.5), (13, 4): (50.5, -70.4, -105.5), (13, 5): (59.5, -65, -105.5), (13, 6): (66.5, -57.5, -106), (13, 7): (72.2, -47, -105.2), (13, 8): (77.8, -33, -103.2), (14, 0): (0, -87.5, -142.5), (14, 1): (10, -86.6, -142), (14, 2): (20, -83, -139.8), (14, 3): (30.5, -76.5, -135.5), (14, 4): (41, -68, -129.5), (14, 5): (49, -59.5, -126), (14, 6): (56.5, -49.5, -123), (14, 7): (63, -38.5, -119.5),
          (15, 0): (0, -72, -154.5), (15, 1): (8.5, -71, -154), (15, 2): (16.8, -67.5, -152), (15, 3): (25, -61, -148.5), (15, 4): (32.5, -53.5, -144.5), (15, 5): (39.5, -45, -140.5), (15, 6): (45.5, -35.5, -137), (15, 7): (50.5, -24.5, -133.5), (16, 0): (0, -46, -150), (16, 3): (22, -37, -147.5)}, jaw=16.)
UNEVEN = dict(smile=(.93, 1.), onset=(.94, 1.), laugh=(.945, 1.))  # share of the mouth and cheek move on his right and his left side: nobody laughs the same on both sides


# ---------- the mesh ----------
class Mesh:
    def __init__(self):
        self.id, self.quads, self.tris = {}, [], []
        grid = skull()
        self.grid = grid
        half = []
        cell = lambda r, c: ((r, c), (r, c + 1), (r + 1, c + 1), (r + 1, c))
        for r in range(ROWS - 1):
            for c in range(COLS - 1):
                if (r, c) not in EMPTY: half.append(tuple(('g',) + q for q in cell(r, c)))
        self.loops = {}
        for name, (hole, f) in HOLES.items():
            n, open_ = len(f(CALM.get(name, {}), grid)), name == MOUTH
            rings = [[('g',) + q for q in hole]] + [[(name, k, i) for i in range(len(hole))] for k in range(1, n + 1)]
            self.loops[name] = rings
            m = len(hole)
            for a, b in zip(rings, rings[1:]):
                for i in range(m - 1 if open_ else m): half.append((a[i], a[(i + 1) % m], b[(i + 1) % m], b[i]))
            if name == NOSTRIL: half.append(tuple(rings[-1]))
            if name == EAR:
                e = rings[-1]
                half += [(e[0], e[1], e[2], e[9]), (e[9], e[2], e[3], e[8]), (e[8], e[3], e[4], e[7]), (e[7], e[4], e[5], e[6])]
        middle = lambda q: (q[0] == 'g' and q[2] in (0, COLS - 1)) or (q[0] == MOUTH and q[2] in (0, 10))
        self.key = []  # (name, side) of every point: side 0 on the middle line, 1 his left, -1 his right
        def vid(q, side):
            k = (q, 0 if middle(q) else side)
            if k not in self.id:
                self.id[k] = len(self.key)
                self.key.append(k)
            return self.id[k]
        for side in (1, -1):
            for f in half:
                v = [vid(q, side) for q in f]
                self.quads.append(v[::-1] if side == 1 else v)
        top = self.top = len(self.key)
        self.key.append((('top', 0, 0), 0))
        for side in (1, -1):
            for c in range(COLS - 1):
                t = [vid(('g', 0, c), side), vid(('g', 0, c + 1), side), top]
                self.tris.append(t if side == 1 else t[::-1])
        self.faces = self.quads + self.tris
        self.n = len(self.key)
        self._stencils()
        self.calm = self.solve({**{('g',) + k: v for k, v in grid.items()}, **self.ring_places(CALM, grid), ('top', 0, 0): A(0, 45, 154.5)}, None)
        self.calm_grid = grid

    def ring_places(self, pose, grid):
        """The places of all loop points of a pose. Ears stay as they are."""
        out = {}
        for name, (hole, f) in HOLES.items():
            if name in pose or pose is CALM:
                for k, ring in enumerate(f(pose.get(name, {}), grid), 1):
                    for i, p in enumerate(ring): out[name, k, i] = p
        return out

    def _stencils(self):
        """The neighbours of each point, and where a point ends up on the smooth surface that Blender makes from the mesh."""
        n = self.n
        near, opp = [set() for _ in range(n)], [[] for _ in range(n)]
        for f in self.faces:
            for i, v in enumerate(f):
                near[v] |= {f[i - 1], f[(i + 1) % len(f)]}
                if len(f) == 4: opp[v].append(f[(i + 2) % 4])
        self.near = near
        self.L = np.eye(n)
        self.S = np.eye(n)
        for v in range(n):
            self.L[v, list(near[v])] -= 1 / len(near[v])
            k = len(near[v])
            if len(opp[v]) == k and v != self.top:  # inside a field of four-sided faces
                self.S[v] = 0
                self.S[v, v] = k * k / (k * (k + 5))
                for w in near[v]: self.S[v, w] += 4 / (k * (k + 5))
                for w in opp[v]: self.S[v, w] += 1 / (k * (k + 5))

    def full(self, places, share=(1., 1.), base=None):
        """Places given once for the left half become places of both sides. share: how much of the move away from base each side gets (right, left)."""
        idx, pos = [], []
        for q, p in places.items():
            for side in (1, -1):
                k = self.id.get((q, side), self.id.get((q, 0)) if side == 1 else None)
                if k is None: continue
                t = A(p) * A(side if self.key[k][1] else 1, 1, 1)
                if base is not None and self.key[k][1]: t = base[k] + (t - base[k]) * share[1 if side == 1 else 0]
                idx.append(k)
                pos.append(t)
        return np.array(idx), np.array(pos)

    def solve(self, places, base, share=(1., 1.)):
        """Mesh points whose smooth surface passes through the given places. Points without a place lie on the smoothest surface (base None) or make the smoothest move away from base."""
        idx, want = self.full(places, share, self.surface(base) if base is not None else None)
        free = np.setdiff1d(np.arange(self.n), idx)
        Q = self.L.T @ self.L + 1e-9 * np.eye(self.n)
        K = np.linalg.inv(Q[np.ix_(free, free)]) if len(free) else None
        b = np.zeros((self.n, 3)) if base is None else base
        held = want.copy()
        for turn in range(5):
            P = np.zeros((self.n, 3))
            P[idx] = held - b[idx]
            if K is not None: P[free] = -K @ (Q[np.ix_(free, idx)] @ P[idx])
            P += b
            held = held + (want - (self.S @ P)[idx]) * .8
        return P

    def surface(self, P):
        return self.S @ P

    def pose(self, name):
        """All mesh points of one whole pose."""
        p = POSES[name]
        rest = self.surface(self.calm)
        near = lambda q: ('g',) + q
        still = {near(k): v for k, v in self.calm_grid.items() if k[0] < 4 or k[0] >= 17 or k[1] >= 10}
        grid = dict(self.calm_grid)
        grid.update({k: A(v) for k, v in p.get('grid', {}).items()})
        # first the skin between the given points, so that the loops know where the face around them is
        rough = self.surface(self.solve({**still, **{near(k): A(v) for k, v in p.get('grid', {}).items()}}, self.calm))
        around = {k: rough[self.id[(near(k), 0 if (near(k), 0) in self.id else 1)]] for k in self.calm_grid if (near(k), 0) in self.id or (near(k), 1) in self.id}
        rings = self.ring_places(p, around)
        rings = {k: v for k, v in rings.items() if not (k[0] == EYE and k[1] == 1 and 'puff' not in p['eye'])}
        ears = {k: self.surface(self.calm)[self.id[(k, 1)]] for k in ((EAR, a, b) for a in range(1, 9) for b in range(10))}
        got = {**still, **{near(k): A(v) for k, v in p.get('grid', {}).items()}, **rings, **ears, ('top', 0, 0): rest[self.top]}
        both = self.solve(got, self.calm)
        r, l = UNEVEN.get(name, (1., 1.))
        if r != 1.:  # the uneven part: only below the eyes, soft across the middle
            x, z = rest[:, 0], rest[:, 2]
            t = np.clip((x + 26) / 52, 0, 1)
            k = r + (l - r) * t * t * (3 - 2 * t)
            low = np.clip((-z - 24) / 16, 0, 1)
            k = 1 + (k - 1) * low
            both = self.calm + (both - self.calm) * k[:, None]
        return both

    def value(self, f):
        """One number per point from a function of (loop name, loop number, place in the loop, side)."""
        return np.array([f(*q, s) for q, s in self.key], np.float32)


# ---------- teeth and tongue ----------
def bow(x):
    """The curve of the tooth row, seen from above: it follows the lips of the laugh and then runs back into the dark of the corners."""
    return -92.5 + 30. * (np.abs(x) / 44.) ** 2.6


UPPER = A([(0, -90.0), (6, -90.2), (13, -89.5), (20, -88.3), (27, -86.4), (34, -83.6), (40, -80.2), (47, -75.0)])  # x and height of the biting edge
LOWER = A([(0, -89.0), (6, -89.1), (13, -90.4), (20, -92.6), (27, -95.2), (34, -98.0), (40, -100.), (47, -102.)])


def teeth_parts():
    """Two soft rows of teeth on the bow, gums and a tongue. Each part: points (a, b, 3), kind, share of the jaw move."""
    parts = []
    xs = np.linspace(0, 47, 1200)
    way = np.concatenate([[0], np.cumsum(np.hypot(np.diff(xs), np.diff(bow(xs))))])
    for row, sizes in ((0, (8.9, 7.0, 7.4, 6.8, 6.8, 6.6, 7., 7.)), (1, (5.6, 5.8, 6.6, 6.4, 6.8, 6.8, 7., 7., 7.))):
        line = np.cumsum(sizes)
        s = np.unique(np.concatenate([np.linspace(0, way[-1], 120)] + [q + np.linspace(-.9, .9, 9) for q in (0., *line)]))
        s = s[(s >= 0) & (s <= way[-1])]
        s = np.concatenate([-s[:0:-1], s])
        x = np.sign(s) * np.interp(np.abs(s), way, xs)
        gap = np.abs(np.abs(s)[:, None] - A([0., *line])).min(1)  # to the next line between two teeth
        groove = np.exp(-(gap / .42) ** 2)
        a = np.arctan2(bow(x + .05) - bow(x - .05), .1)
        table, side = (UPPER, -1.) if row == 0 else (LOWER, 1.)
        cut = np.interp(np.abs(x), *table.T) - side * groove * .55
        root = np.where(row == 0, -68., -110.) * np.ones(len(x))
        # the outline of a slice: front from the gum to the edge, round, up the back again
        f, z = A([(-2.9, 0), (-3.3, .25), (-3.4, .5), (-3.2, .72), (-2.8, .88), (-2.1, .97), (-1.1, 1.), (0., .985), (1., .93), (1.8, .8), (2.4, .55), (2.8, .25), (2.9, 0)]).T
        depth = f[None] + groove[:, None] * np.where(f < 0, .42, 0.)[None]
        Z = root[:, None] + (cut - root)[:, None] * z[None]
        back = 3.4 if row == 0 else 6.6
        parts.append((np.stack([x[:, None] - depth * np.sin(a)[:, None], (bow(x) + back)[:, None] + depth * np.cos(a)[:, None], Z], -1), 'tooth', float(row)))
        u, v = np.meshgrid(np.linspace(0, 2 * math.pi, 14, endpoint=False), np.linspace(-1, 1, 40))
        x = v * 45
        parts.append((np.stack([x, bow(x) + (5 if row == 0 else 8) + 4.2 * np.cos(u), (-70.5 if row == 0 else -106.5) + 6. * np.sin(u)], -1), 'gum', float(row)))
    u, v = np.meshgrid(np.linspace(0, 2 * math.pi, 28, endpoint=False), np.linspace(0, 1, 22))
    r = np.sin(math.pi * np.clip(v * .92 + .04, 0, 1)) ** .55
    parts.append((np.stack([24. * r * np.cos(u), -80. + 44. * v, -101. + 7.5 * r * np.sin(u) * (1 - .20 * np.exp(-(np.cos(u) / .25) ** 2) * (np.sin(u) > 0)) + 4 * v], -1), 'tongue', 1.))
    return parts


def jaw_move(p, drop):
    """The lower teeth and the tongue turn round the jaw joint. drop: how many millimetres the lower front teeth go down."""
    hinge = A(0, 14, -52)
    q = p - hinge
    a = drop / 107.
    return np.stack([0 * q[:, 0], q[:, 1] * (math.cos(a) - 1) - q[:, 2] * math.sin(a), q[:, 2] * (math.cos(a) - 1) + q[:, 1] * math.sin(a)], -1)
