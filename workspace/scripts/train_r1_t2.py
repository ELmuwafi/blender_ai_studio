import sys
if 'C:\\Users\\pc\\Desktop\\blender_ai_studio\\blender_bridge' not in sys.path:
    sys.path.insert(0, 'C:\\Users\\pc\\Desktop\\blender_ai_studio\\blender_bridge')

from studio_toolkit import *

clear_scene()
setup_studio(bg_color=(0.04, 0.045, 0.065), add_pedestal=True)

# Define materials
body_material = make_material("Body Material", color=(0.2, 0.2, 0.2, 1), metallic=0.5, roughness=0.3)
eye_material = make_material("Eye Material", color=(1, 1, 1, 1), metallic=0.8, roughness=0.1)
light_material = make_material("Light Material", color=(1, 1, 1, 1), emission=(10, 10, 10), emission_strength=10)

# Create body parts
create_organic_part("Head", [{"loc": (0, 0, 1.62), "scale": (0.2, 0.2, 0.2), "rot": (0, 0, 0), "type": "ELLIPSOID"}], material=body_material, resolution=0.03, smooth_iters=5)
create_organic_part("Chest", [{"loc": (0, 0, 1.28), "scale": (0.3, 0.2, 0.2), "rot": (0, 0, 0), "type": "ELLIPSOID"}], material=body_material, resolution=0.03, smooth_iters=5)
create_organic_part("Pelvis", [{"loc": (0, 0, 0.88), "scale": (0.3, 0.1, 0.1), "rot": (0, 0, 0), "type": "ELLIPSOID"}], material=body_material, resolution=0.03, smooth_iters=5)

# Create limbs
sculpt_limb("Left Arm", start=(0, 0, 1.46), end=(0, -0.5, 1.46), r_start=0.08, r_mid=0.095, r_end=0.06, steps=8, material=body_material)
sculpt_limb("Right Arm", start=(0, 0, 1.46), end=(0, -0.5, 1.46), r_start=0.08, r_mid=0.095, r_end=0.06, steps=8, material=body_material)
sculpt_limb("Left Leg", start=(0, 0, 0.88), end=(0, -0.5, 0.88), r_start=0.08, r_mid=0.095, r_end=0.06, steps=8, material=body_material)
sculpt_limb("Right Leg", start=(0, 0, 0.88), end=(0, -0.5, 0.88), r_start=0.08, r_mid=0.095, r_end=0.06, steps=8, material=body_material)

# Create eyes
add_part("Left Eye", shape="sphere", loc=(0.05, 0.15, 1.73), rot_deg=(0, 0, 0), scale=(0.02, 0.02, 0.02), material=eye_material, smooth=True)
add_part("Right Eye", shape="sphere", loc=(-0.05, 0.15, 1.73), rot_deg=(0, 0, 0), scale=(0.02, 0.02, 0.02), material=eye_material, smooth=True)

# Create nose
add_part("Nose", shape="cone", loc=(0, 0.18, 1.75), rot_deg=(0, 0, 0), scale=(0.01, 0.03, 0.01), material=body_material, smooth=True)

# Create eyebrows
add_part("Left Eyebrow", shape="curve", loc=(0.05, 0.2, 1.73), rot_deg=(0, 0, 0), scale=(0.01, 0.02, 0.01), material=body_material, smooth=True)
add_part("Right Eyebrow", shape="curve", loc=(-0.05, 0.2, 1.73), rot_deg=(0, 0, 0), scale=(0.01, 0.02, 0.01), material=body_material, smooth=True)

# Create mouth
add_part("Mouth", shape="curve", loc=(0, 0.1, 1.68), rot_deg=(0, 0, 0), scale=(0.02, 0.01, 0.01), material=body_material, smooth=True)

# Create fingers
sculpt_limb("Left Finger 1", start=(0, -0.5, 1.46), end=(0, -0.6, 1.46), r_start=0.02, r_mid=0.025, r_end=0.02, steps=4, material=body_material)
sculpt_limb("Left Finger 2", start=(0, -0.6, 1.46), end=(0, -0.7, 1.46), r_start=0.02, r_mid=0.025, r_end=0.02, steps=4, material=body_material)
sculpt_limb("Left Finger 3", start=(0, -0.7, 1.46), end=(0, -0.8, 1.46), r_start=0.02, r_mid=0.025, r_end=0.02, steps=4, material=body_material)
sculpt_limb("Right Finger 1", start=(0, -0.5, 1.46), end=(0, -0.6, 1.46), r_start=0.02, r_mid=0.025, r_end=0.02, steps=4, material=body_material)
sculpt_limb("Right Finger 2", start=(0, -0.6, 1.46), end=(0, -0.7, 1.46), r_start=0.02, r_mid=0.025, r_end=0.02, steps=4, material=body_material)
sculpt_limb("Right Finger 3", start=(0, -0.7, 1.46), end=(0, -0.8, 1.46), r_start=0.02, r_mid=0.025, r_end=0.02, steps=4, material=body_material)

# Create light
add_part("Light", shape="sphere", loc=(0, 2, 2), rot_deg=(0, 0, 0), scale=(0.1, 0.1, 0.1), material=light_material, smooth=True)

# Animate the robot
animate_rotation(create_pivot("Head Pivot", loc=(0, 0, 1.62)), {10: (0, 0, 0), 20: (0, 10, 0), 30: (0, 0, 0)})
animate_location(create_pivot("Arm Pivot", loc=(0, 0, 1.46)), {10: (0, 0, 0), 20: (0, -0.5, 0), 30: (0, 0, 0)})

# --- Automated Multi-View Studio Framing, Metrics Export & Render ---
import json
import bpy
import mathutils

scene = bpy.context.scene

try:
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
except Exception:
    pass

meshes = [o for o in scene.objects if o.type == 'MESH' and o.name != 'StudioPedestal']
if not meshes:
    meshes = [o for o in scene.objects if o.type == 'MESH']

if scene.camera is None:
    cam_data = bpy.data.cameras.new('AutoStudioCam')
    cam_data.lens = 50.0
    cam_obj = bpy.data.objects.new('AutoStudioCam', cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

cam_obj = scene.camera
center = mathutils.Vector((0.0, 0.0, 0.9))
dims = mathutils.Vector((1.0, 1.0, 1.8))
total_verts = 0

if meshes:
    min_v = mathutils.Vector((1e9, 1e9, 1e9))
    max_v = mathutils.Vector((-1e9, -1e9, -1e9))
    for m in meshes:
        if m.data:
            total_verts += len(m.data.vertices)
        for corner in m.bound_box:
            w_corner = m.matrix_world @ mathutils.Vector(corner)
            min_v.x = min(min_v.x, w_corner.x)
            min_v.y = min(min_v.y, w_corner.y)
            min_v.z = min(min_v.z, w_corner.z)
            max_v.x = max(max_v.x, w_corner.x)
            max_v.y = max(max_v.y, w_corner.y)
            max_v.z = max(max_v.z, w_corner.z)
    center = (min_v + max_v) * 0.5
    dims = max_v - min_v

size = max(dims.length, 1.6)
animated_objs = sum(1 for o in scene.objects if o.animation_data and o.animation_data.action)
metrics = {
    "mesh_count": len(meshes),
    "total_vertices": total_verts,
    "materials_count": len(bpy.data.materials),
    "animated_objects": animated_objs,
    "width_x": round(dims.x, 3),
    "depth_y": round(dims.y, 3),
    "height_z": round(dims.z, 3),
    "center_z": round(center.z, 3),
}
with open('C:\\Users\\pc\\Desktop\\blender_ai_studio\\workspace\\outputs\\scene_metrics.json', 'w', encoding='utf-8') as mf:
    json.dump(metrics, mf, indent=2)

if not any(o.type == 'LIGHT' for o in scene.objects):
    light_data = bpy.data.lights.new('AutoKeyLight', type='AREA')
    light_data.energy = 800
    light_data.size = 3.0
    light_obj = bpy.data.objects.new('AutoKeyLight', light_data)
    light_obj.location = (3.0, -3.2, 4.0)
    scene.collection.objects.link(light_obj)

bpy.ops.wm.save_as_mainfile(filepath='C:\\Users\\pc\\Desktop\\blender_ai_studio\\workspace\\outputs\\result.blend')
try:
    bpy.ops.export_scene.gltf(filepath='C:\\Users\\pc\\Desktop\\blender_ai_studio\\workspace\\outputs\\result.glb', export_format='GLB')
except Exception as _exp_err:
    print("GLB export warning:", _exp_err)

try:
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 16
    if hasattr(scene.cycles, 'use_denoising'):
        scene.cycles.use_denoising = False
    scene.render.resolution_x = 512
    scene.render.resolution_y = 512
    scene.render.image_settings.file_format = 'PNG'
    scene.frame_set(min(30, scene.frame_end))

    # 1) Front View
    cam_obj.location = center + mathutils.Vector((0.0, -size * 1.45, size * 0.08))
    cam_obj.rotation_euler = (center - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = 'C:\\Users\\pc\\Desktop\\blender_ai_studio\\workspace\\outputs\\preview_front.png'
    bpy.ops.render.render(write_still=True)

    # 2) 3/4 Perspective View
    cam_obj.location = center + mathutils.Vector((size * 0.72, -size * 1.28, size * 0.28))
    cam_obj.rotation_euler = (center - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()
    scene.render.filepath = 'C:\\Users\\pc\\Desktop\\blender_ai_studio\\workspace\\outputs\\preview_angle.png'
    bpy.ops.render.render(write_still=True)
except Exception as _ren_err:
    print("Preview render warning:", _ren_err)
