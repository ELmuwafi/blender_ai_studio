import math
import bpy
import mathutils


def clear_scene():
    """تنظيف المشهد بالكامل بأمان في Blender 4.4"""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.frame_start = 1
    scene.frame_end = 120
    scene.render.fps = 24


def _ensure_object_mode():
    try:
        if bpy.context.object and bpy.context.object.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
    except Exception:
        pass


def _resolve_object(obj_or_ref):
    if obj_or_ref is None:
        return None
    if isinstance(obj_or_ref, bpy.types.Object):
        return obj_or_ref
    if isinstance(obj_or_ref, str):
        return bpy.data.objects.get(obj_or_ref)
    if isinstance(obj_or_ref, (list, tuple)):
        for item in obj_or_ref:
            found = _resolve_object(item)
            if found is not None:
                return found
    return None


def _to_vec3(val, default=(0.0, 0.0, 0.0)):
    if val is None:
        return default
    if isinstance(val, (int, float)):
        return (float(val), float(val), float(val))
    if isinstance(val, (list, tuple)) and len(val) >= 3:
        return (float(val[0]), float(val[1]), float(val[2]))
    return default


def set_smooth(obj):
    obj = _resolve_object(obj)
    if obj and obj.type == "MESH" and obj.data and len(obj.data.polygons) > 0:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.update()


def make_material(
    name: str,
    color=(0.7, 0.5, 0.4, 1.0),
    metallic: float = 0.0,
    roughness: float = 0.45,
    subsurface: float = 0.0,
    coat: float = 0.0,
    emission=None,
    emission_strength: float = 0.0,
    bump_strength: float = 0.04,
    bump_scale: float = 25.0,
):
    mat = bpy.data.materials.new(name=str(name))
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")

    if isinstance(color, (list, tuple)) and len(color) == 3:
        color = (float(color[0]), float(color[1]), float(color[2]), 1.0)
    elif isinstance(color, (list, tuple)) and len(color) >= 4:
        color = (float(color[0]), float(color[1]), float(color[2]), float(color[3]))
    else:
        color = (0.7, 0.5, 0.4, 1.0)

    if bsdf:
        if "Base Color" in bsdf.inputs:
            bsdf.inputs["Base Color"].default_value = color
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = float(metallic)
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = float(roughness)
        if "Subsurface Weight" in bsdf.inputs and subsurface > 0:
            bsdf.inputs["Subsurface Weight"].default_value = float(subsurface)
        if "Coat Weight" in bsdf.inputs and coat > 0:
            bsdf.inputs["Coat Weight"].default_value = float(coat)
        if emission is not None and "Emission Color" in bsdf.inputs:
            em_col = (
                (float(emission[0]), float(emission[1]), float(emission[2]), 1.0)
                if len(emission) == 3
                else (float(emission[0]), float(emission[1]), float(emission[2]), float(emission[3]))
            )
            bsdf.inputs["Emission Color"].default_value = em_col
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = float(emission_strength)

        if bump_strength > 0:
            noise = nodes.new(type="ShaderNodeTexNoise")
            noise.inputs["Scale"].default_value = float(bump_scale)
            noise.inputs["Detail"].default_value = 6.0
            bump = nodes.new(type="ShaderNodeBump")
            bump.inputs["Strength"].default_value = float(bump_strength)
            bump.inputs["Distance"].default_value = 0.015
            links.new(noise.outputs["Fac"], bump.inputs["Height"])
            links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    return mat


def attach_to_parent(child, parent):
    parent_obj = _resolve_object(parent)
    if parent_obj is None or child is None:
        return

    children = child if isinstance(child, (list, tuple)) else [child]
    bpy.context.view_layer.update()
    inv_mat = parent_obj.matrix_world.inverted()

    for item in children:
        child_obj = _resolve_object(item)
        if child_obj is None or child_obj == parent_obj:
            continue
        child_obj.parent = parent_obj
        child_obj.matrix_parent_inverse = inv_mat


def create_pivot(name: str, loc=(0.0, 0.0, 0.0), parent=None):
    _ensure_object_mode()
    pivot = bpy.data.objects.new(str(name), None)
    pivot.empty_display_type = "SPHERE"
    pivot.empty_display_size = 0.06
    pivot.location = _to_vec3(loc)
    bpy.context.collection.objects.link(pivot)
    if parent is not None:
        attach_to_parent(pivot, parent)
    return pivot


def create_organic_part(
    name: str,
    blobs: list,
    material=None,
    resolution: float = 0.03,
    smooth_iters: int = 5,
    parent=None,
):
    """نحت جزء عضوي/عضلي مترابط باستخدام Metaballs مع تنعيم احترافي"""
    _ensure_object_mode()
    if not blobs or not isinstance(blobs, (list, tuple)):
        return add_part(name, shape="sphere", material=material, parent=parent)

    mb_data = bpy.data.metaballs.new(str(name) + "_MB")
    mb_data.resolution = max(float(resolution), 0.025)
    mb_data.render_resolution = max(float(resolution), 0.025)
    mb_data.threshold = 0.58

    mb_obj = bpy.data.objects.new(str(name), mb_data)
    bpy.context.collection.objects.link(mb_obj)

    valid_types = {"BALL", "CAPSULE", "PLANE", "ELLIPSOID", "CUBE"}
    for b in blobs:
        if not isinstance(b, dict):
            continue
        el_type = str(b.get("type", b.get("shape", "ELLIPSOID"))).upper()
        if el_type not in valid_types:
            el_type = "ELLIPSOID"
        elem = mb_data.elements.new(type=el_type)
        loc_val = b.get("loc", b.get("location", b.get("pos", (0.0, 0.0, 0.0))))
        elem.co = _to_vec3(loc_val)

        sc_val = b.get("scale", b.get("size", (0.15, 0.15, 0.15)))
        sc = _to_vec3(sc_val, (0.15, 0.15, 0.15))
        elem.radius = float(b.get("radius", 1.0))
        elem.size_x = max(abs(sc[0]), 0.015)
        elem.size_y = max(abs(sc[1]), 0.015)
        elem.size_z = max(abs(sc[2]), 0.015)
        elem.stiffness = float(b.get("stiffness", 2.0))
        elem.use_negative = bool(b.get("negative", False))

        rot_deg = _to_vec3(b.get("rot", b.get("rotation", b.get("rot_deg", (0.0, 0.0, 0.0)))))
        rot_rad = tuple(math.radians(a) for a in rot_deg)
        elem.rotation = mathutils.Euler(rot_rad, "XYZ").to_quaternion()

    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    mb_obj.select_set(True)
    bpy.context.view_layer.objects.active = mb_obj
    bpy.ops.object.convert(target="MESH")

    mesh_obj = bpy.context.active_object
    mesh_obj.name = str(name)

    if smooth_iters > 0 and mesh_obj.type == "MESH" and len(mesh_obj.data.vertices) > 0:
        mod = mesh_obj.modifiers.new(name="SmoothOrganic", type="SMOOTH")
        mod.factor = 0.55
        mod.iterations = int(smooth_iters)
        try:
            bpy.ops.object.modifier_apply(modifier=mod.name)
        except Exception:
            pass

    set_smooth(mesh_obj)
    if material is not None and mesh_obj.type == "MESH":
        if len(mesh_obj.data.materials) == 0:
            mesh_obj.data.materials.append(material)
        else:
            mesh_obj.data.materials[0] = material

    if parent is not None:
        attach_to_parent(mesh_obj, parent)

    return mesh_obj


def sculpt_limb(
    name: str,
    start=(0.0, 0.0, 1.4),
    end=(0.0, 0.0, 1.0),
    r_start: float = 0.08,
    r_mid: float = 0.095,
    r_end: float = 0.06,
    steps: int = 8,
    material=None,
    parent=None,
):
    """نحت طرف عضلي متصل بالكامل بين نقطتين (ذراع، ساعد، فخذ، ساق، رقبة) بدون أي فجوات"""
    p1 = mathutils.Vector(_to_vec3(start))
    p2 = mathutils.Vector(_to_vec3(end))
    blobs = []
    n = max(int(steps), 4)
    for i in range(n):
        t = i / (n - 1)
        pos = p1.lerp(p2, t)
        if t <= 0.5:
            k = t / 0.5
            rad = r_start * (1.0 - k) + r_mid * k
        else:
            k = (t - 0.5) / 0.5
            rad = r_mid * (1.0 - k) + r_end * k
        blobs.append({
            "type": "BALL",
            "loc": (pos.x, pos.y, pos.z),
            "scale": (rad, rad, rad),
            "radius": rad * 1.35,
            "stiffness": 2.0,
        })
    return create_organic_part(name, blobs, material=material, resolution=0.028, smooth_iters=5, parent=parent)


def sculpt_chain(
    name: str,
    points_and_radii: list,
    material=None,
    parent=None,
):
    """نحت سلسلة تشريحية متصلة من قائمة [(x,y,z, rx, ry, rz), ...]"""
    blobs = []
    for i in range(len(points_and_radii)):
        item = points_and_radii[i]
        if len(item) == 4:
            x, y, z, r = item
            blobs.append({"type": "BALL", "loc": (x, y, z), "scale": (r, r, r), "radius": r * 1.25})
        elif len(item) >= 6:
            x, y, z, rx, ry, rz = item[:6]
            blobs.append({"type": "ELLIPSOID", "loc": (x, y, z), "scale": (rx, ry, rz), "radius": 1.0})
    return create_organic_part(name, blobs, material=material, resolution=0.028, smooth_iters=5, parent=parent)


def add_part(
    name: str,
    shape: str = "sphere",
    loc=(0.0, 0.0, 0.0),
    rot_deg=(0.0, 0.0, 0.0),
    scale=(0.2, 0.2, 0.2),
    material=None,
    smooth: bool = True,
    bevel: float = 0.0,
    subdiv: int = 0,
    parent=None,
):
    _ensure_object_mode()
    loc_v = _to_vec3(loc)
    rot_v = _to_vec3(rot_deg)
    scale_v = _to_vec3(scale, (0.2, 0.2, 0.2))
    rot_rad = tuple(math.radians(a) for a in rot_v)
    shape_l = str(shape).lower()

    if shape_l == "cube":
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_v, rotation=rot_rad)
    elif shape_l == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.5, depth=1.0, location=loc_v, rotation=rot_rad)
    elif shape_l == "cone":
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.5, radius2=0.05, depth=1.0, location=loc_v, rotation=rot_rad)
    elif shape_l == "torus":
        bpy.ops.mesh.primitive_torus_add(location=loc_v, rotation=rot_rad, major_radius=0.5, minor_radius=0.15)
    elif shape_l == "plane":
        bpy.ops.mesh.primitive_plane_add(size=1.0, location=loc_v, rotation=rot_rad)
    else:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=20, radius=0.5, location=loc_v, rotation=rot_rad)

    obj = bpy.context.active_object
    obj.name = str(name)
    obj.scale = scale_v

    if bevel and float(bevel) > 0:
        b_mod = obj.modifiers.new(name="Bevel", type="BEVEL")
        b_mod.width = float(bevel)
        b_mod.segments = 3

    if subdiv and int(subdiv) > 0:
        s_mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
        s_mod.levels = int(subdiv)
        s_mod.render_levels = int(subdiv)

    if smooth:
        set_smooth(obj)

    if material is not None:
        if len(obj.data.materials) == 0:
            obj.data.materials.append(material)
        else:
            obj.data.materials[0] = material

    if parent is not None:
        attach_to_parent(obj, parent)

    return obj


def animate_rotation(obj, keyframes_deg: dict):
    target = _resolve_object(obj)
    if target is None or not isinstance(keyframes_deg, dict):
        return
    for frame, deg in sorted(keyframes_deg.items(), key=lambda x: int(x[0])):
        vec = _to_vec3(deg)
        target.rotation_euler = tuple(math.radians(a) for a in vec)
        target.keyframe_insert(data_path="rotation_euler", frame=int(frame))


def animate_location(obj, keyframes_loc: dict):
    target = _resolve_object(obj)
    if target is None or not isinstance(keyframes_loc, dict):
        return
    for frame, pos in sorted(keyframes_loc.items(), key=lambda x: int(x[0])):
        target.location = _to_vec3(pos)
        target.keyframe_insert(data_path="location", frame=int(frame))


def animate_scale(obj, keyframes_scale: dict):
    target = _resolve_object(obj)
    if target is None or not isinstance(keyframes_scale, dict):
        return
    for frame, sc in sorted(keyframes_scale.items(), key=lambda x: int(x[0])):
        target.scale = _to_vec3(sc, (1.0, 1.0, 1.0))
        target.keyframe_insert(data_path="scale", frame=int(frame))


def create_animation(obj, keyframes, anim_type: str = "rotation"):
    if isinstance(keyframes, dict):
        if "rotation" in keyframes and isinstance(keyframes["rotation"], dict):
            animate_rotation(obj, keyframes["rotation"])
        if "location" in keyframes and isinstance(keyframes["location"], dict):
            animate_location(obj, keyframes["location"])
        if "scale" in keyframes and isinstance(keyframes["scale"], dict):
            animate_scale(obj, keyframes["scale"])
        if all(str(k).isdigit() for k in keyframes.keys()):
            if anim_type == "location":
                animate_location(obj, keyframes)
            elif anim_type == "scale":
                animate_scale(obj, keyframes)
            else:
                animate_rotation(obj, keyframes)


def setup_studio(bg_color=(0.04, 0.045, 0.065), add_pedestal: bool = True):
    scene = bpy.context.scene

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (bg_color[0], bg_color[1], bg_color[2], 1.0)
        bg.inputs["Strength"].default_value = 0.85

    lights_spec = [
        ("KeyLight", "AREA", 850, (1.0, 0.95, 0.88), (2.6, -3.0, 3.4), (55, 0, 38), 2.2),
        ("FillLight", "AREA", 360, (0.72, 0.86, 1.0), (-3.0, -2.4, 2.2), (68, 0, -52), 3.0),
        ("RimLight", "AREA", 650, (0.95, 0.88, 1.0), (0.0, 3.0, 2.9), (-60, 0, 180), 2.5),
    ]
    for l_name, l_type, energy, color, loc, rot_d, size in lights_spec:
        ld = bpy.data.lights.new(l_name, type=l_type)
        ld.energy = energy
        ld.color = color
        if hasattr(ld, "size"):
            ld.size = size
        lo = bpy.data.objects.new(l_name, ld)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot_d)
        scene.collection.objects.link(lo)

    if add_pedestal:
        floor_mat = make_material(
            "StudioPedestalMat",
            color=(0.13, 0.14, 0.18, 1.0),
            metallic=0.25,
            roughness=0.35,
            bump_strength=0.02,
        )
        add_part("StudioPedestal", shape="cylinder", loc=(0, 0, -0.05), scale=(2.8, 2.8, 0.1), material=floor_mat, bevel=0.02)