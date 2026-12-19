import sys
if r'C:\Users\pc\Desktop\blender_ai_studio\blender_bridge' not in sys.path:
    sys.path.insert(0, r'C:\Users\pc\Desktop\blender_ai_studio\blender_bridge')

import bpy
from studio_toolkit import *
clear_scene()
setup_studio()

# Create materials
skin_material = make_material("Skin", color=(0.76, 0.50, 0.36, 1.0), subsurface=0.35, roughness=0.42)
shirt_material = make_material("Shirt", color=(0.8, 0.8, 1.0, 1.0), metallic=0.1, roughness=0.3)
pants_material = make_material("Pants", color=(0.6, 0.6, 0.8, 1.0), metallic=0.1, roughness=0.3)
boots_material = make_material("Boots", color=(0.5, 0.5, 0.5, 1.0), metallic=0.2, roughness=0.3)

# Create torso
torso_blobs = [
    {"loc": (0, 0, 0.75), "scale": (0.3, 0.3, 0.3), "rot": (0, 0, 0), "type": "ELLIPSOID"},
    {"loc": (0, 0, 0.85), "scale": (0.25, 0.25, 0.25), "rot": (0, 0, 0), "type": "ELLIPSOID"}
]
create_organic_part("Torso", torso_blobs, material=skin_material, parent=None)

# Create abs
abs_blobs = [
    {"loc": (0, 0, 0.8), "scale": (0.1, 0.1, 0.1), "rot": (0, 0, 0), "type": "ELLIPSOID"},
    {"loc": (0, 0, 0.82), "scale": (0.1, 0.1, 0.1), "rot": (0, 0, 0), "type": "ELLIPSOID"},
    {"loc": (0, 0, 0.84), "scale": (0.1, 0.1, 0.1), "rot": (0, 0, 0), "type": "ELLIPSOID"},
    {"loc": (0, 0, 0.86), "scale": (0.1, 0.1, 0.1), "rot": (0, 0, 0), "type": "ELLIPSOID"},
    {"loc": (0, 0, 0.88), "scale": (0.1, 0.1, 0.1), "rot": (0, 0, 0), "type": "ELLIPSOID"},
    {"loc": (0, 0, 0.9), "scale": (0.1, 0.1, 0.1), "rot": (0, 0, 0), "type": "ELLIPSOID"}
]
create_organic_part("Abs", abs_blobs, material=skin_material, parent=None)

# Create head
head_blobs = [
    {"loc": (0, 0, 1.1), "scale": (0.15, 0.15, 0.15), "rot": (0, 0, 0), "type": "ELLIPSOID"},
    {"loc": (0, 0, 1.15), "scale": (0.1, 0.1, 0.1), "rot": (0, 0, 0), "type": "ELLIPSOID"}
]
create_organic_part("Head", head_blobs, material=skin_material, parent=None)

# Create neck
neck_blobs = [
    {"loc": (0, 0, 1.2), "scale": (0.05, 0.05, 0.05), "rot": (0, 0, 0), "type": "ELLIPSOID"}
]
create_organic_part("Neck", neck_blobs, material=skin_material, parent=None)

# Create shoulders
l_shoulder = create_pivot("L_Shoulder", loc=(0.15, 0, 0.75), parent=None)
r_shoulder = create_pivot("R_Shoulder", loc=(-0.15, 0, 0.75), parent=None)

# Create arms
l_arm_blobs = [
    {"loc": (0.25, 0, 0.75), "scale": (0.05, 0.1, 0.05), "rot": (0, 0, 0), "type": "ELLIPSOID"}
]
l_arm = create_organic_part("L_Arm", l_arm_blobs, material=skin_material, parent=l_shoulder)

r_arm_blobs = [
    {"loc": (-0.25, 0, 0.75), "scale": (0.05, 0.1, 0.05), "rot": (0, 0, 0), "type": "ELLIPSOID"}
]
r_arm = create_organic_part("R_Arm", r_arm_blobs, material=skin_material, parent=r_shoulder)

# Create hands
l_hand_blobs = [
    {"loc": (0.35, 0, 0.75), "scale": (0.05, 0.05, 0.05), "rot": (0, 0, 0), "type": "ELLIPSOID"}
]
l_hand = create_organic_part("L_Hand", l_hand_blobs, material=skin_material, parent=l_arm)

r_hand_blobs = [
    {"loc": (-0.35, 0, 0.75), "scale": (0.05, 0.05, 0.05), "rot": (0, 0, 0), "type": "ELLIPSOID"}
]
r_hand = create_organic_part("R_Hand", r_hand_blobs, material=skin_material, parent=r_arm)

# Create legs
l_leg_blobs = [
    {"loc": (0.15, 0, 0.3), "scale": (0.05, 0.1, 0.05), "rot": (0, 0, 0), "type": "ELLIPSOID"}
]
l_leg = create_organic_part("L_Leg", l_leg_blobs, material=skin_material, parent=None)

r_leg_blobs = [
    {"loc": (-0.15, 0, 0.3), "scale": (0.05, 0.1, 0.05), "rot": (0, 0, 0), "type": "ELLIPSOID"}
]
r_leg = create_organic_part("R_Leg", r_leg_blobs, material=skin_material, parent=None)

# Create feet
l_foot_blobs = [
    {"loc": (0.25, 0, 0.3), "scale": (0.05, 0.05, 0.05), "rot": (0, 0, 0), "type": "ELLIPSOID"}
]
l_foot = create_organic_part("L_Foot", l_foot_blobs, material=skin_material, parent=l_leg)

r_foot_blobs = [
    {"loc": (-0.25, 0, 0.3), "scale": (0.05, 0.05, 0.05), "rot": (0, 0, 0), "type": "ELLIPSOID"}
]
r_foot = create_organic_part("R_Foot", r_foot_blobs, material=skin_material, parent=r_leg)

# Create shirt
shirt_blobs = [
    {"loc": (0, 0, 0.5), "scale": (0.5, 0.3, 0.1), "rot": (0, 0, 0), "type": "ELLIPSOID"}
]
create_organic_part("Shirt", shirt_blobs, material=shirt_material, parent=None)

# Create pants
pants_blobs = [
    {"loc": (0, 0, 0.2), "scale": (0.5, 0.1, 0.3), "rot": (0, 0, 0), "type": "ELLIPSOID"}
]
create_organic_part("Pants", pants_blobs, material=pants_material, parent=None)

# Create boots
boots_blobs = [
    {"loc": (0, 0, 0.1), "scale": (0.2, 0.05, 0.1), "rot": (0, 0, 0), "type": "ELLIPSOID"}
]
create_organic_part("Boots", boots_blobs, material=boots_material, parent=l_foot)
create_organic_part("Boots", boots_blobs, material=boots_material, parent=r_foot)

# Animate arms and legs
arm_animation = {
    "L_Arm": {"rotation": (0, 0, 0.5)},
    "R_Arm": {"rotation": (0, 0, -0.5)},
    "L_Leg": {"rotation": (0, 0, 0.5)},
    "R_Leg": {"rotation": (0, 0, -0.5)}
}

for part, animation in arm_animation.items():
    create_animation(part, animation)

# Animate feet
foot_animation = {
    "L_Foot": {"rotation": (0, 0, 0.5)},
    "R_Foot": {"rotation": (0, 0, -0.5)}
}

for part, animation in foot_animation.items():
    create_animation(part, animation)

# --- Automated Studio Framing, Save, Export & Preview Render ---
import bpy
import mathutils

scene = bpy.context.scene

try:
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
except Exception:
    pass

# تأطير الكاميرا تلقائياً على المجسم (مع استثناء منصة الأرضية من حساب الحجم)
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
if meshes:
    min_v = mathutils.Vector((1e9, 1e9, 1e9))
    max_v = mathutils.Vector((-1e9, -1e9, -1e9))
    for m in meshes:
        for corner in m.bound_box:
            w_corner = m.matrix_world @ mathutils.Vector(corner)
            min_v.x = min(min_v.x, w_corner.x)
            min_v.y = min(min_v.y, w_corner.y)
            min_v.z = min(min_v.z, w_corner.z)
            max_v.x = max(max_v.x, w_corner.x)
            max_v.y = max(max_v.y, w_corner.y)
            max_v.z = max(max_v.z, w_corner.z)
    center = (min_v + max_v) * 0.5
    size = max((max_v - min_v).length, 1.8)
    cam_obj.location = center + mathutils.Vector((size * 0.55, -size * 1.45, size * 0.25))
    direction = center - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()

if not any(o.type == 'LIGHT' for o in scene.objects):
    light_data = bpy.data.lights.new('AutoKeyLight', type='AREA')
    light_data.energy = 650
    light_data.size = 3.0
    light_obj = bpy.data.objects.new('AutoKeyLight', light_data)
    light_obj.location = (3.5, -3.5, 4.5)
    scene.collection.objects.link(light_obj)

# حفظ ملف Blender وتصدير GLB
bpy.ops.wm.save_as_mainfile(filepath=r'C:\Users\pc\Desktop\blender_ai_studio\workspace\outputs\result.blend')
try:
    bpy.ops.export_scene.gltf(filepath=r'C:\Users\pc\Desktop\blender_ai_studio\workspace\outputs\result.glb', export_format='GLB')
except Exception as _exp_err:
    print("GLB export warning:", _exp_err)

# ريندر صورة معاينة باستخدام Cycles CPU
try:
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 24
    scene.render.resolution_x = 720
    scene.render.resolution_y = 480
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = r'C:\Users\pc\Desktop\blender_ai_studio\workspace\outputs\preview.png'
    scene.frame_set(min(30, scene.frame_end))
    bpy.ops.render.render(write_still=True)
except Exception as _ren_err:
    print("Preview render warning:", _ren_err)
