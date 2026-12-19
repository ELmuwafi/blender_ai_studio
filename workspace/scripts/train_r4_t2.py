import sys
if 'C:\\Users\\pc\\Desktop\\blender_ai_studio\\blender_bridge' not in sys.path:
    sys.path.insert(0, 'C:\\Users\\pc\\Desktop\\blender_ai_studio\\blender_bridge')

from studio_toolkit import *

clear_scene()
setup_studio(bg_color=(0.04, 0.045, 0.065), add_pedestal=True)

# Materials
blue_material = make_material("Blue Material", color=(0.0, 0.0, 1.0, 1), metallic=0.0, roughness=0.45)
skin_material = make_material("Skin Material", color=(1.0, 0.8, 0.6, 1), metallic=0.0, roughness=0.3)
shirt_material = make_material("Shirt Material", color=(0.2, 0.2, 0.7, 1), metallic=0.0, roughness=0.2)
shorts_material = make_material("Shorts Material", color=(0.1, 0.1, 0.1, 1), metallic=0.0, roughness=0.5)
shoe_material = make_material("Shoe Material", color=(0.8, 0.8, 0.8, 1), metallic=0.0, roughness=0.1)

# Body
create_organic_part("Torso", [{"loc": (0, 0, 1.1), "scale": (0.5, 0.3, 0.5), "rot": (0, 0, 0), "type": "ELLIPSOID"}], material=skin_material, resolution=0.03, smooth_iters=5)
create_organic_part("Head", [{"loc": (0, 0, 1.73), "scale": (0.2, 0.2, 0.2), "rot": (0, 0, 0), "type": "ELLIPSOID"}], material=skin_material, resolution=0.03, smooth_iters=5)
create_organic_part("Chest", [{"loc": (0, 0, 1.3), "scale": (0.6, 0.2, 0.4), "rot": (0, 0, 0), "type": "ELLIPSOID"}], material=skin_material, resolution=0.03, smooth_iters=5)
create_organic_part("Abs", [{"loc": (0, 0, 1.15), "scale": (0.4, 0.1, 0.2), "rot": (0, 0, 0), "type": "ELLIPSOID"}], material=skin_material, resolution=0.03, smooth_iters=5)

# Legs
sculpt_limb("Thigh", start=(0.26, 0, 0.5), end=(0.26, 0, 0.94), r_start=0.08, r_mid=0.095, r_end=0.06, steps=8, material=skin_material)
sculpt_limb("Calf", start=(0.26, 0, 0.94), end=(0.26, 0, 0.50), r_start=0.06, r_mid=0.075, r_end=0.05, steps=8, material=skin_material)
sculpt_limb("Thigh", start=(-0.26, 0, 0.5), end=(-0.26, 0, 0.94), r_start=0.08, r_mid=0.095, r_end=0.06, steps=8, material=skin_material)
sculpt_limb("Calf", start=(-0.26, 0, 0.94), end=(-0.26, 0, 0.50), r_start=0.06, r_mid=0.075, r_end=0.05, steps=8, material=skin_material)

# Arms
sculpt_limb("Upper Arm", start=(0.26, 0, 1.46), end=(0.26, 0, 1.52), r_start=0.08, r_mid=0.095, r_end=0.06, steps=8, material=skin_material)
sculpt_limb("Forearm", start=(0.26, 0, 1.52), end=(0.26, 0, 1.62), r_start=0.06, r_mid=0.075, r_end=0.05, steps=8, material=skin_material)
sculpt_limb("Upper Arm", start=(-0.26, 0, 1.46), end=(-0.26, 0, 1.52), r_start=0.08, r_mid=0.095, r_end=0.06, steps=8, material=skin_material)
sculpt_limb("Forearm", start=(-0.26, 0, 1.52), end=(-0.26, 0, 1.62), r_start=0.06, r_mid=0.075, r_end=0.05, steps=8, material=skin_material)

# Shoes
create_part("Left Shoe", shape="cube", loc=(0.26, -0.1, 0.1), rot_deg=(0, 0, 0), scale=(0.05, 0.05, 0.05), material=shoe_material, smooth=True, bevel=0.0, subdiv=0)
create_part("Right Shoe", shape="cube", loc=(-0.26, -0.1, 0.1), rot_deg=(0, 0, 0), scale=(0.05, 0.05, 0.05), material=shoe_material, smooth=True, bevel=0.0, subdiv=0)

# Shorts
create_part("Shorts", shape="cube", loc=(0, -0.2, 0.88), rot_deg=(0, 0, 0), scale=(0.5, 0.1, 0.2), material=shorts_material, smooth=True, bevel=0.0, subdiv=0)

# Shirt
create_part("Shirt", shape="cube", loc=(0, 0, 1.2), rot_deg=(0, 0, 0), scale=(0.5, 0.2, 0.1), material=shirt_material, smooth=True, bevel=0.0, subdiv=0)

# Eyes
create_part("Left Eye", shape="sphere", loc=(0.04, -0.105, 1.73), scale=(0.02, 0.02, 0.02), material=skin_material, smooth=True, bevel=0.0, subdiv=0)
create_part("Right Eye", shape="sphere", loc=(-0.04, -0.105, 1.73), scale=(0.02, 0.02, 0.02), material=skin_material, smooth=True, bevel=0.0, subdiv=0)

# Eyebrows
create_part("Left Eyebrow", shape="cube", loc=(0.04, -0.08, 1.73), rot_deg=(0, 0, 0), scale=(0.02, 0.01, 0.02), material=skin_material, smooth=True, bevel=0.0, subdiv=0)
create_part("Right Eyebrow", shape="cube", loc=(-0.04, -0.08, 1.73), rot_deg=(0, 0, 0), scale=(0.02, 0.01, 0.02), material=skin_material, smooth=True, bevel=0.0, subdiv=0)

# Nose
create_part("Nose", shape="cube", loc=(0, -0.12, 1.73), rot_deg=(0, 0, 0), scale=(0.01, 0.01, 0.01), material=skin_material, smooth=True, bevel=0.0, subdiv=0)

# Hair
create_organic_part("Hair", [{"loc": (0.04, -0.15, 1.73), "scale": (0.01, 0.01, 0.01), "rot": (0, 0, 0), "type": "BALL"}, {"loc": (-0.04, -0.15, 1.73), "scale": (0.01, 0.01, 0.01), "rot": (0, 0, 0), "type": "BALL"}], material=skin_material, resolution=0.03, smooth_iters=5)

# Expression
create_part("Mouth", shape="cube", loc=(0, -0.14, 1.73), rot_deg=(0, 0, 0), scale=(0.02, 0.01, 0.01), material=skin_material, smooth=True, bevel=0.0, subdiv=0)

# Animation
animate_rotation(create_pivot("Head", loc=(0, 0, 1.73)), {1: (0, 0, 0), 10: (0, 10, 0), 20: (0, 0, 0)})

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
