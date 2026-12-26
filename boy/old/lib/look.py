"""Reusable look tools for the film. Runs only inside the pinned Blender 5.2.6.

- fibers(): short down, lying feathers and wool fuzz that stay attached to a moving surface.
- yarn(): real knitted loops that follow a UV surface. One chart cell is one stitch.
- shader, light and render setup shared by EEVEE and Cycles.
All geometry is made here from numbers. Units are metres.
"""
import bpy
import math
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

# 1: full detail. 6: every hair, tinsel and down has only a sixth of its strands, a little thicker. Only for staging and timing checks, never for the film
THIN = 1.
POINTS = .56  # share of the points that a head hair keeps


# ---------- small helpers ----------

def linear(hex_color):
    """#RRGGBB display colour to the linear value a shader needs."""
    c = [int(hex_color[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return np.array([v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in c])


def unit(rows):
    """Directions of length 1. A zero row stays zero."""
    size = np.sqrt(np.square(rows).sum(-1))[..., None]
    return np.divide(rows, size, out=np.zeros_like(rows, dtype=float), where=size > 0)


def ease(start, end, at):
    """Soft step from 0 at start to 1 at end. start may be larger than end."""
    part = np.clip(np.subtract(at, start) / (end - start), 0, 1)
    return 3 * part ** 2 - 2 * part ** 3


def waves(p, scale, seed):
    """Cheap smooth noise in about -1..1, from a few random sine waves."""
    rng = np.random.default_rng(seed)
    k = rng.normal(size=(7, 3)) * scale
    return np.sin(p @ k.T + rng.uniform(0, 6.283, 7)).sum(1) / 3.2


def link(ob, collection=None):
    (collection or bpy.context.scene.collection).objects.link(ob)
    return ob


def mesh_object(name, verts, faces, uv=None, material=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(np.asarray(verts).tolist(), [], faces)
    if uv is not None:
        layer = me.uv_layers.new(name='UVMap')
        layer.data.foreach_set('uv', np.asarray(uv, np.float32).ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if material:
        me.materials.append(material)
    me.update()
    return link(bpy.data.objects.new(name, me))


def tube(name, rows, cols, point, material=None, caps=True):
    """Tube from point(u, v) arrays. u wraps around, v runs along. The UV map is u, v."""
    u, v = np.meshgrid(np.linspace(0, 1, cols + 1), np.linspace(0, 1, rows + 1))
    p = point(u[:, :-1].ravel(), v[:, :-1].ravel())
    faces, uvs = [], []
    for j in range(rows):
        for i in range(cols):
            faces.append((j * cols + i, j * cols + (i + 1) % cols, (j + 1) * cols + (i + 1) % cols, (j + 1) * cols + i))
            uvs += [(i / cols, j / rows), ((i + 1) / cols, j / rows), ((i + 1) / cols, (j + 1) / rows), (i / cols, (j + 1) / rows)]
    return mesh_object(name, p, faces, uvs, material)


# ---------- shaders ----------

class Nodes:
    """Add a node, fill its inputs and link it in one line."""
    def __init__(self, tree):
        self.tree = tree

    def add(self, node_type, values={}, **settings):
        node = self.tree.nodes.new(node_type)
        for setting in settings:
            setattr(node, setting, settings[setting])
        for slot, value in values.items():
            if hasattr(value, 'is_output'):  # another node feeds this input
                self.tree.links.new(value, node.inputs[slot])
            else:
                node.inputs[slot].default_value = value
        return node


def material(name, color=(.5, .5, .5), rough=.5, **extra):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    for k, v in extra.items():
        b.inputs[k.replace('_', ' ')].default_value = v
    return m, Nodes(m.node_tree), b


def fiber_material(name, rough=.5, specular=.3):
    """Colour comes from the 'col' value stored on every fiber point."""
    m, n, b = material(name, rough=rough, Specular_IOR_Level=specular)
    n.tree.links.new(n.add('ShaderNodeAttribute', attribute_name='col').outputs['Color'], b.inputs['Base Color'])
    return m


def yarn_material(name):
    m, n, b = material(name, rough=.82, Specular_IOR_Level=.18, Sheen_Weight=.25, Sheen_Roughness=.45)
    n.tree.links.new(n.add('ShaderNodeAttribute', attribute_name='col').outputs['Color'], b.inputs['Base Color'])
    # Two-ply twist: slanted ridges from the distance along and around the yarn.
    along = n.add('ShaderNodeAttribute', attribute_name='along').outputs['Fac']
    around = n.add('ShaderNodeAttribute', attribute_name='around').outputs['Fac']
    phase = n.add('ShaderNodeMath', {0: along, 1: 2.2, 2: around}, operation='MULTIPLY_ADD').outputs[0]
    ply = n.add('ShaderNodeMath', {0: n.add('ShaderNodeMath', {0: phase, 1: 12.566}, operation='MULTIPLY').outputs[0]}, operation='SINE').outputs[0]
    bump = n.add('ShaderNodeBump', {'Height': ply, 'Strength': .5, 'Distance': .0006})
    n.tree.links.new(bump.outputs[0], b.inputs['Normal'])
    return m


# ---------- fibers on a moving surface ----------

def sample_surface(ob, count, seed):
    """Random roots on a mesh. Returns position, normal and UV for each root."""
    me = ob.data
    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    vi, li = np.empty(nt * 3, np.int32), np.empty(nt * 3, np.int32)
    me.loop_triangles.foreach_get('vertices', vi)
    me.loop_triangles.foreach_get('loops', li)
    co, no = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    me.vertices.foreach_get('normal', no)
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers['UVMap'].data.foreach_get('uv', uv)
    vi, li = vi.reshape(-1, 3), li.reshape(-1, 3)
    # Blender tools can return the same faces in another order. Sort them, so each build gets the same fibers.
    turn = (vi.argmin(1)[:, None] + np.arange(3)) % 3
    vi, li = np.take_along_axis(vi, turn, 1), np.take_along_axis(li, turn, 1)
    order = np.lexsort(vi.T[::-1])
    vi, li = vi[order], li[order]
    co, no, uv = co.reshape(-1, 3), no.reshape(-1, 3), uv.reshape(-1, 2)
    if (no * (co - co.mean(0))).sum() < 0:
        raise ValueError(f"{ob.name}: faces point inward, so fibers would grow into the body")
    tri = co[vi]
    area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    rng = np.random.default_rng(seed)
    pick = rng.choice(nt, count, p=area / area.sum())
    a, b = np.sqrt(rng.random(count)), rng.random(count)
    w = np.stack([1 - a, a * (1 - b), a * b], 1) * .97 + .01  # keep roots off triangle edges
    mix = lambda x: (x * w[..., None]).sum(1)
    return mix(co[vi[pick]]), unit(mix(no[vi[pick]])), mix(uv[li[pick]])


def coat(roots, outward, lay, size, flat, *, points=5, tuft=.35, tufts=2000, scatter=.18, uneven=.3, bend=.35, seed=1):
    """Points for each strand. lay is the direction the coat lies in. flat 0 stands up and 1 lies down."""
    rng = np.random.default_rng(seed)
    count = roots.shape[0]
    along = unit(lay - outward * np.einsum('ij,ij->i', lay, outward)[:, None])
    size = np.broadcast_to(size, count) * (1 + uneven * rng.uniform(-1, .6, count))
    flat = np.broadcast_to(flat, count)[:, None]
    stand = unit(outward * (1 - flat) + along * flat + rng.normal(size=(count, 3)) * scatter)
    # Bend towards the surface direction, and never point into the skin.
    lie = unit(along * (flat + .15) + outward * .22 + rng.normal(size=(count, 3)) * scatter * .7)
    t = np.linspace(0, 1, points)[:, None]
    strands = roots[:, None] + size[:, None, None] * (stand[:, None] * t * (1 - bend * t) + lie[:, None] * bend * t ** 2)
    # Pull neighbouring tips together into small tufts.
    leaders = rng.choice(count, min(tufts, count), replace=False)
    tree = KDTree(len(leaders))
    for i, leader in enumerate(leaders):
        tree.insert(roots[leader], i)
    tree.balance()
    lead = np.array([leaders[tree.find(p)[1]] for p in roots])
    pull = (tuft * rng.uniform(.5, 1.2, count))[:, None, None] * t ** 1.6
    shape = strands[lead] - roots[lead][:, None] + (roots * .55 + roots[lead] * .45)[:, None]
    return strands * (1 - pull) + shape * pull


def node_group(name):
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    return g, Nodes(g)


def fiber_nodes():
    """Follow the skin, let the tips lag, and keep fibers above a flat support."""
    if 'Fibers follow surface' in bpy.data.node_groups:
        return bpy.data.node_groups['Fibers follow surface']
    g, n = node_group('Fibers follow surface')
    g.interface.new_socket('Tip lag (world)', in_out='INPUT', socket_type='NodeSocketVector')
    g.interface.new_socket('Support height', in_out='INPUT', socket_type='NodeSocketFloat').default_value = -100
    gi, go = n.add('NodeGroupInput'), n.add('NodeGroupOutput')
    deform = n.add('GeometryNodeDeformCurvesOnSurface', {0: gi.outputs[0]})
    me = n.add('GeometryNodeObjectInfo', {'Object': n.add('GeometryNodeSelfObject').outputs[0]}, transform_space='ORIGINAL')
    world = me.outputs['Transform']
    back = n.add('FunctionNodeInvertMatrix', {0: world}).outputs[0]
    f = n.add('GeometryNodeSplineParameter').outputs['Factor']
    f2 = n.add('ShaderNodeMath', {0: f, 1: f}, operation='MULTIPLY').outputs[0]
    lag = n.add('FunctionNodeTransformDirection', {'Direction': gi.outputs[1], 'Transform': back}).outputs[0]
    offset = n.add('ShaderNodeVectorMath', {0: lag, 'Scale': f2}, operation='SCALE').outputs[0]
    moved = n.add('GeometryNodeSetPosition', {'Geometry': deform.outputs[0], 'Offset': offset})
    p = n.add('FunctionNodeTransformPoint', {'Vector': n.add('GeometryNodeInputPosition').outputs[0], 'Transform': world}).outputs[0]
    xyz = n.add('ShaderNodeSeparateXYZ', {0: p})
    z = n.add('ShaderNodeMath', {0: xyz.outputs[2], 1: gi.outputs[2]}, operation='MAXIMUM').outputs[0]
    q = n.add('ShaderNodeCombineXYZ', {0: xyz.outputs[0], 1: xyz.outputs[1], 2: z}).outputs[0]
    local = n.add('FunctionNodeTransformPoint', {'Vector': q, 'Transform': back}).outputs[0]
    done = n.add('GeometryNodeSetPosition', {'Geometry': moved.outputs[0], 'Position': local})
    g.links.new(done.outputs[0], go.inputs[0])
    return g


def curves(name, pts, radius, color, mat):
    """Curves object from (strands, points, 3), with radius and colour per point."""
    n, k, _ = pts.shape
    data = bpy.data.hair_curves.new(name)
    data.add_curves([k] * n)
    data.position_data.foreach_set('vector', pts.astype(np.float32).ravel())
    r = data.attributes.get('radius') or data.attributes.new('radius', 'FLOAT', 'POINT')
    r.data.foreach_set('value', np.broadcast_to(radius, (n, k)).astype(np.float32).ravel())
    c = data.attributes.new('col', 'FLOAT_COLOR', 'POINT')
    rgba = np.ones((n, k, 4), np.float32)
    rgba[..., :3] = color
    c.data.foreach_set('color', rgba.ravel())
    data.materials.append(mat)
    return link(bpy.data.objects.new(name, data))


def fibers(name, surface, pts, uv, radius, color, mat):
    """Attach strands to a deforming mesh. The mesh needs a clean UV map."""
    surface.add_rest_position_attribute = True
    ob = curves(name, pts, radius, color, mat)
    ob.data.surface = surface
    ob.data.surface_uv_map = 'UVMap'
    ob.data.attributes.new('surface_uv_coordinate', 'FLOAT2', 'CURVE').data.foreach_set('vector', uv.astype(np.float32).ravel())
    ob.parent = surface
    ob.modifiers.new('Fibers', 'NODES').node_group = fiber_nodes()
    return ob


def socket_id(mod, name):
    return next(s.identifier for s in mod.node_group.interface.items_tree if s.item_type == 'SOCKET' and s.name == name and s.in_out == 'INPUT')


def set_input(ob, mod_name, socket, value, frame=None):
    mod = ob.modifiers[mod_name]
    slot = getattr(mod.properties.inputs, socket_id(mod, socket))
    slot.value = value
    if frame is not None:
        slot.keyframe_insert('value', frame=frame)


# ---------- contact ----------

def settle(root, body, frames, clearance):
    """Key the height of root so the lowest point of a bending body is clearance(frame) above the table."""
    scene = bpy.context.scene
    for f in frames:
        scene.frame_set(f)
        ob = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ob.to_mesh()
        low = min((ob.matrix_world @ v.co).z for v in me.vertices)
        ob.to_mesh_clear()
        root.location.z += clearance(f) - low
        root.keyframe_insert('location', index=2, frame=f)


# ---------- knitted yarn ----------

def yarn_nodes():
    """Place every yarn point from its (u, v, height) on the moving surface, then give it thickness."""
    if 'Yarn follows surface' in bpy.data.node_groups:
        return bpy.data.node_groups['Yarn follows surface']
    g, n = node_group('Yarn follows surface')
    g.interface.new_socket('Surface', in_out='INPUT', socket_type='NodeSocketObject')
    g.interface.new_socket('Thickness', in_out='INPUT', socket_type='NodeSocketFloat').default_value = .0014
    g.interface.new_socket('Sides', in_out='INPUT', socket_type='NodeSocketInt').default_value = 6
    gi, go = n.add('NodeGroupInput'), n.add('NodeGroupOutput')
    skin = n.add('GeometryNodeObjectInfo', {'Object': gi.outputs[1]}, transform_space='RELATIVE').outputs['Geometry']
    place = n.add('GeometryNodeInputNamedAttribute', {'Name': 'place'}, data_type='FLOAT_VECTOR').outputs[0]
    uvmap = n.add('GeometryNodeInputNamedAttribute', {'Name': 'UVMap'}, data_type='FLOAT_VECTOR').outputs[0]
    h = n.add('ShaderNodeSeparateXYZ', {0: place}).outputs[2]

    def on_skin(value):
        return n.add('GeometryNodeSampleUVSurface', {'Mesh': skin, 'Value': value, 'Source UV Map': uvmap, 'Sample UV': place}, data_type='FLOAT_VECTOR').outputs[0]
    p = on_skin(n.add('GeometryNodeInputPosition').outputs[0])
    normal = on_skin(n.add('GeometryNodeInputNormal').outputs[0])
    normal = n.add('ShaderNodeVectorMath', {0: normal}, operation='NORMALIZE').outputs[0]
    lift = n.add('ShaderNodeVectorMath', {0: normal, 'Scale': h}, operation='SCALE').outputs[0]
    moved = n.add('GeometryNodeSetPosition', {'Geometry': gi.outputs[0], 'Position': p, 'Offset': lift})
    ring = n.add('GeometryNodeCurvePrimitiveCircle', {'Resolution': gi.outputs[3], 'Radius': 1.0})
    ring = n.add('GeometryNodeStoreNamedAttribute', {'Geometry': ring.outputs[0], 'Name': 'around', 'Value': n.add('GeometryNodeSplineParameter').outputs['Factor']}, data_type='FLOAT', domain='POINT')
    body = n.add('GeometryNodeCurveToMesh', {'Curve': moved.outputs[0], 'Profile Curve': ring.outputs[0], 'Scale': gi.outputs[2]})
    soft = n.add('GeometryNodeSetShadeSmooth', {0: body.outputs[0]})
    g.links.new(soft.outputs[0], go.inputs[0])
    return g


def yarn(name, surface, chart, size, mat, *, rib=None, thickness=.0014, points=12, sides=6, seed=3):
    """Stockinette loops over the full UV square.

    chart: (courses, wales, 3) linear colours, one cell per stitch, course 0 at v = 0.
    size: surface size in metres as (around, along). rib: True for courses knitted as a 2x2 rib.
    """
    courses, wales, _ = chart.shape
    w, c = size[0] / wales, size[1] / courses
    a = np.arange(wales * points + 1) / points  # stitch position along one course
    cell = np.minimum(a.astype(int), wales - 1)
    th = (a - cell) * 2 * math.pi
    rng = np.random.default_rng(seed)
    pts = np.empty((courses, len(a), 3), np.float32)
    for j in range(courses):
        ribbed = rib is not None and rib[j]
        side = np.where((cell // 2) % 2 == 0, 1.0, -1.0) if ribbed else 1.0
        x = a * w + .19 * w * np.sin(2 * th)
        y = (j + .5) * c - .86 * c * np.cos(th)
        # Legs of each V in front, loop heads behind. A rib turns every second pair around.
        z = -.95 * thickness * np.cos(2 * th) * side + (np.where(side > 0, 1.9, -.1) * thickness if ribbed else .8 * thickness)
        wobble = np.interp(a, np.arange(wales + 1), rng.normal(size=wales + 1)) * .05 * w
        pts[j] = np.stack([np.clip((x + wobble) / size[0], 1e-4, 1 - 1e-4), np.clip(y / size[1], 1e-4, 1 - 1e-4), z], 1)
    color = chart[:, cell] * (1 + rng.normal(size=(courses, wales, 1)) * .045)[:, cell]
    ob = curves(name, pts, 1.0, np.clip(color, 0, 1), mat)
    ob.data.attributes.new('place', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', pts.ravel())
    along = np.broadcast_to(a * 1.0, (courses, len(a))).astype(np.float32)
    # Each stitch has enough points already. The default adds 12 more between every two.
    ob.data.attributes.new('resolution', 'INT', 'CURVE').data.foreach_set('value', [2] * courses)
    ob.data.attributes.new('along', 'FLOAT', 'POINT').data.foreach_set('value', along.copy().ravel())
    ob.parent = surface
    mod = ob.modifiers.new('Yarn', 'NODES')
    mod.node_group = yarn_nodes()
    for k, v in {'Surface': surface, 'Thickness': thickness, 'Sides': sides}.items():
        set_input(ob, 'Yarn', k, v)
    return ob


# ---------- light and render setup ----------

def aim(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat('-Z', 'Y').to_euler()


def area(name, location, target, size, watts, kelvin, size_y=None, spread=180):
    d = bpy.data.lights.new(name, 'AREA')
    d.shape, d.size = ('RECTANGLE', size) if size_y else ('DISK', size)
    if size_y:
        d.size_y = size_y
    d.energy, d.use_temperature, d.temperature, d.spread = watts, True, kelvin, math.radians(spread)
    ob = link(bpy.data.objects.new(name, d))
    ob.location = location
    aim(ob, target)
    ob.visible_camera = False
    return ob


def camera(name, location, target, lens, fstop=None, focus=None):
    ob = link(bpy.data.objects.new(name, bpy.data.cameras.new(name)))
    ob.data.lens, ob.data.clip_start = lens, .01
    ob.location = location
    aim(ob, target)
    if fstop:
        ob.data.dof.use_dof = True
        ob.data.dof.aperture_fstop = fstop
        ob.data.dof.focus_distance = (Vector(focus or target) - ob.location).length
    return ob


def new_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.frame_start, s.frame_end = 0, 301
    s.render.fps, s.render.fps_base = 25, 1
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = 1920, 1080, 100
    s.view_settings.view_transform = 'AgX'
    s.view_settings.look = 'AgX - Medium High Contrast'
    s.render.use_motion_blur, s.render.motion_blur_shutter = True, .5
    s.render.motion_blur_position = 'CENTER'
    s.render.hair_type = 'STRIP'
    e = s.eevee
    e.taa_render_samples, e.use_raytracing, e.motion_blur_steps = 64, True, 4
    e.shadow_ray_count, e.shadow_step_count = 2, 8
    c = s.cycles
    c.samples, c.use_adaptive_sampling, c.use_denoising = 64, False, True
    c.denoiser, c.denoising_input_passes, c.denoising_prefilter = 'OPENIMAGEDENOISE', 'RGB_ALBEDO_NORMAL', 'ACCURATE'
    c.denoising_use_gpu = True
    c.max_bounces, c.diffuse_bounces, c.glossy_bounces, c.transmission_bounces = 6, 4, 3, 4
    c.sample_clamp_indirect, c.caustics_reflective, c.caustics_refractive = 4, False, False
    s.cycles_curves.shape = 'RIBBONS'
    return s


def cut(scene, frame, cam):
    m = scene.timeline_markers.new(cam.name, frame=frame)
    m.camera = cam


def report():
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in bpy.context.scene.objects:
        if ob.type in ('MESH', 'CURVES'):
            e = ob.evaluated_get(dg)
            d = e.data
            print('OBJECT', ob.name, ob.type, len(getattr(d, 'curves', [])), 'strands', len(getattr(d, 'vertices', getattr(d, 'points', []))), 'points')
