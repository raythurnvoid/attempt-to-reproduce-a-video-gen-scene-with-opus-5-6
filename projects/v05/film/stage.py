"""Cameras of the film and the way from a picture point to a place in the room. World: x right, y away from the wide camera, z up, metres."""
import json
import math
import os
import numpy as np
from mathutils import Matrix, Vector

PLAN = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'measure.json')))
ROOM = PLAN['room']
VIEWS = {int(k): tuple(v) for k, v in PLAN['cameras'].items()}  # x, y, z, how far it looks down, how far it looks right, focal length in picture points
VIEWS[53] = (-.85, 1.55, .54, -.076, -.104, 3820.)  # the reaction: lamps, sofa top and the eyes of both people give this longer lens
VIEWS[35] = (40., 0., 1., 0., 0., 2600.)  # the toss: a small set of its own, 40 m away
MIDDLE = 960, 540


def turned(view):
    """The three angles of the camera object of a view."""
    return math.pi / 2 - view[3], 0., -view[4]


def _axes(view):
    """Right, up and back of a view, as columns."""
    pitch, _, yaw = turned(view)
    return Matrix.Rotation(yaw, 3, 'Z') @ Matrix.Rotation(pitch, 3, 'X')


def at(frame, u, v, y=None, z=None, d=None):
    """World point seen at picture point (u, v) of a frame: at depth y, at height z, or d metres along the view."""
    view = VIEWS[frame]
    way = _axes(view) @ Vector(((u - MIDDLE[0]) / view[5], (MIDDLE[1] - v) / view[5], -1.))
    if y is not None: d = (y - view[1]) / way.y
    elif z is not None: d = (z - view[2]) / way.z
    return np.array(view[:3], float) + np.array(way) * d


def see(frame, p):
    """Picture point of a world point."""
    view = VIEWS[frame]
    right, up, back = _axes(view).transposed() @ (Vector([float(q) for q in p]) - Vector(view[:3]))
    return MIDDLE[0] - view[5] * right / back, MIDDLE[1] + view[5] * up / back


def place(ob, view):
    ob.location, ob.rotation_euler, ob.data.lens = view[:3], turned(view), view[5] * 36 / 1920
