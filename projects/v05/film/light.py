"""Daylight of the room, the render setup and the colour view."""
import math
import bpy
import numpy as np
import look as L
from head import A, rad, unit

hexa = lambda c: A(L.linear(c))


def engine(s, samples=128):
    s.render.engine = 'CYCLES'
    p = bpy.context.preferences.addons['cycles'].preferences
    p.compute_device_type = 'OPTIX'
    p.get_devices()
    for d in p.devices: d.use = d.type == 'OPTIX'
    s.cycles.device, s.cycles.samples = 'GPU', samples
    s.cycles.transparent_max_bounces = 12
    s.render.motion_blur_shutter = .36
    s.cycles.denoising_use_gpu, s.render.compositor_device = True, 'GPU'  # needs much less main memory
    s.view_settings.view_transform, s.view_settings.look, s.view_settings.exposure = 'AgX', 'AgX - Base Contrast', .0


def daylight():
    """Warm window light from the right, the sun through a barred window for the floor, a soft room fill."""
    w = bpy.data.worlds.new('Room air')
    bpy.context.scene.world = w
    b = w.node_tree.nodes['Background']
    b.inputs[0].default_value, b.inputs[1].default_value = (.46, .58, .82, 1), .36
    out = [L.area('Window key', (3.3, 2.6, 2.2), (.2, 4.4, .5), 1.9, 250, 5000, 2.2), L.area('Back window', (3.3, 8.8, 2.5), (0, 8., .6), 2.2, 280, 5000, 2.4),
           L.area('Room fill', (-2.2, .4, 3.4), (-.4, 4.6, .4), 3.6, 60, 8500), L.area('Kitchen fill', (-3., 14.0, 4.6), (-3.6, 17., 2.2), 3.5, 300, 5400), L.area('Ceiling bounce', (.0, 7.5, 4.6), (0, 7.0, 0), 4.5, 130, 7800)]
    # the sun, with real bars in its way: a big dark plate with narrow openings, high at the right
    d = bpy.data.lights.new('Sun', 'SUN')
    d.energy, d.angle, d.use_temperature, d.temperature = 13., rad(1.1), True, 3900
    sun = L.link(bpy.data.objects.new('Sun', d))
    ray = unit(A(-1., .12, -.36))  # the way the light travels
    sun.rotation_euler = (math.atan2(math.hypot(ray[0], ray[1]), -ray[2]), 0, math.atan2(ray[0], -ray[1]) + 0)
    from mathutils import Vector
    sun.rotation_euler = Vector(ray).to_track_quat('-Z', 'Y').to_euler()
    out.append(sun)
    out.append(blind(ray))
    return out


def finish(s, mark):
    """After the render: a soft shine round very bright things, then the corner mark over the picture. It comes in from F002 to F007."""
    from moves import key
    t = bpy.data.node_groups.new('Finish', 'CompositorNodeTree')
    s.compositing_node_group = t
    t.interface.new_socket('Image', in_out='OUTPUT', socket_type='NodeSocketColor')
    n = L.Nodes(t)
    shine = n.add('CompositorNodeGlare', {'Image': n.add('CompositorNodeRLayers', scene=s).outputs['Image'], 'Type': 'Bloom', 'Threshold': 2.2, 'Smoothness': .3, 'Strength': .22, 'Saturation': 1.6, 'Size': .42}, name='Shine')
    over = n.add('CompositorNodeAlphaOver', {'Background': shine.outputs['Image'], 'Foreground': n.add('CompositorNodeRLayers', scene=mark).outputs['Image']}, name='Mark over picture')
    t.links.new(over.outputs[0], n.add('NodeGroupOutput').inputs[0])
    for shot, keys in ((1, .22), (5, [(206, .22), (240.4, .22), (241, .40), (246, .66), (250, .66)]), (6, [(251, .66), (256.5, .66), (260, .22), (301, .22)])):  # it is stronger while the string is lit
        key(t, 'nodes["Shine"].inputs["Strength"].default_value', shot, keys)
    for shot, keys in ((1, 2.2), (5, [(206, 2.2), (240.4, 2.2), (241, 1.1), (250, 1.0)]), (6, [(251, 1.0), (256.5, 1.0), (260, 2.2), (301, 2.2)])):  # the lit star is golden, not white, so its shine starts lower
        key(t, 'nodes["Shine"].inputs["Threshold"].default_value', shot, keys)
    key(t, 'nodes["Mark over picture"].inputs["Factor"].default_value', 1, [(1, 0.), (2, .17), (7, 1.)], how='LINEAR')


SLOTS = [  # openings: where their light lands on the floor (x, y) and its half size along and across the light. Large panes, so the patches are wide and soft
    (-1.45, 3.10, .42, .14), (-.25, 2.86, .20, .12), (-.42, 4.85, .24, .32), (-1.25, 5.35, .42, .28), (.28, 5.65, .30, .16), (-2.55, 7.50, .30, .06), (-2.55, 7.72, .30, .05)]


def blind(ray, x=5.2):
    """A plate at x with holes. Each hole is placed by following the sun back from a spot on the floor."""
    lo_y, hi_y, lo_z, hi_z = -9., 22., -2., 9.
    holes = []
    for fx, fy, a, b in SLOTS:
        k = (x - fx) / -ray[0]
        y, z = fy - ray[1] * k, -ray[2] * k
        holes.append((y - b, y + b, z - a * -ray[2] / -ray[0], z + a * -ray[2] / -ray[0]))
    # cut the plate into cells and leave out the cells inside a hole
    ys = np.unique([lo_y, hi_y] + [v for h in holes for v in h[:2]])
    zs = np.unique([lo_z, hi_z] + [v for h in holes for v in h[2:]])
    v = [(x, y, z) for y in ys for z in zs]
    f = []
    for i in range(len(ys) - 1):
        for j in range(len(zs) - 1):
            cy, cz = (ys[i] + ys[i + 1]) / 2, (zs[j] + zs[j + 1]) / 2
            if any(h[0] < cy < h[1] and h[2] < cz < h[3] for h in holes): continue
            n = len(zs)
            f.append((i * n + j, (i + 1) * n + j, (i + 1) * n + j + 1, i * n + j + 1))
    ob = L.mesh_object('sun_blind', v, f, material=L.material('Blind', (.02, .02, .02), 1.)[0])
    ob.visible_camera = ob.visible_glossy = ob.visible_diffuse = ob.visible_transmission = False
    return ob
