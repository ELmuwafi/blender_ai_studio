import sys
if 'C:\\Users\\pc\\Desktop\\blender_ai_studio\\blender_bridge' not in sys.path:
    sys.path.insert(0, 'C:\\Users\\pc\\Desktop\\blender_ai_studio\\blender_bridge')

from studio_toolkit import *

# Clear the scene
clear_scene()

# Setup studio with a black background and a pedestal
setup_studio(bg_color=(0.0, 0.0, 0.0), add_pedestal=True)

# Create materials
red_material = make_material("Red", color=(1.0, 0.0, 0.0, 1.0))
black_material = make_material("Black", color=(0.0, 0.0, 0.0, 1.0))
white_material = make_material("White", color=(1.0, 1.0, 1.0, 1.0))
metallic_black_material = make_material("Metallic Black", color=(0.0, 0.0, 0.0, 1.0), metallic=1.0)
emissive_white_material = make_material("Emissive White", color=(1.0, 1.0, 1.0, 1.0), emission=(1.0, 1.0, 1.0), emission_strength=10.0)

# Create the car body
car_body = create_organic_part("Car Body", [
    {"loc": (0, 0, 0), "scale": (2, 1, 0.5), "rot": (0, 0, 0), "type": "ELLIPSOID"},
    {"loc": (0, 0, 0.5), "scale": (2, 0.5, 0.5), "rot": (0, 0, 0), "type": "ELLIPSOID"}
], material=red_material, resolution=0.03, smooth_iters=5)

# Create the car wheels
wheel_material = make_material("Wheel Material", color=(0.5, 0.5, 0.5, 1.0), roughness=0.2)
wheel1 = create_organic_part("Wheel 1", [
    {"loc": (-1, -0.5, -0.25), "scale": (0.5, 0.5, 0.5), "rot": (0, 0, 0), "type": "ELLIPSOID"}
], material=wheel_material, resolution=0.03, smooth_iters=5)
wheel2 = create_organic_part("Wheel 2", [
    {"loc": (1, -0.5, -0.25), "scale": (0.5, 0.5, 0.5), "rot": (0, 0, 0), "type": "ELLIPSOID"}
], material=wheel_material, resolution=0.03, smooth_iters=5)

# Create the car frame
frame_material = make_material("Frame Material", color=(0.0, 0.0, 0.0, 1.0), metallic=1.0)
frame = create_organic_part("Frame", [
    {"loc": (-1, 0.5, 0.25), "scale": (0.1, 1, 0.5), "rot": (0, 0, 0), "type": "ELLIPSOID"},
    {"loc": (1, 0.5, 0.25), "scale": (0.1, 1, 0.5), "rot": (0, 0, 0), "type": "ELLIPSOID"},
    {"loc": (0, 1, 0.25), "scale": (2, 0.1, 0.5), "rot": (0, 0, 0), "type": "ELLIPSOID"}
], material=frame_material, resolution=0.03, smooth_iters=5)

# Create the headlights
headlight_material = make_material("Headlight Material", color=(1.0, 1.0, 1.0, 1.0), emission=(1.0, 1.0, 1.0), emission_strength=10.0)
headlight1 = create_organic_part("Headlight 1", [
    {"loc": (-1.5, 0.75, 0.25), "scale": (0.2, 0.2, 0.2), "rot": (0, 0, 0), "type": "ELLIPSOID"}
], material=headlight_material, resolution=0.03, smooth_iters=5)
headlight2 = create_organic_part("Headlight 2", [
    {"loc": (1.5, 0.75, 0.25), "scale": (0.2, 0.2, 0.2), "rot": (0, 0, 0), "type": "ELLIPSOID"}
], material=headlight_material, resolution=0.03, smooth_iters=5)

# Animate the headlights to move forward
animate_rotation(headlight1, {1: (0, 0, 0), 10: (0, 0, 10)})
animate_rotation(headlight2, {1: (0, 0, 0), 10: (0, 0, 10)})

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
