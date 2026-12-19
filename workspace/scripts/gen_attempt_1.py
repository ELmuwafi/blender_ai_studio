import sys
if r'C:\Users\pc\Desktop\blender_ai_studio\blender_bridge' not in sys.path:
    sys.path.insert(0, r'C:\Users\pc\Desktop\blender_ai_studio\blender_bridge')

import bpy
from studio_toolkit import *

clear_scene()
setup_studio()

skin = make_material("Skin", color=(0.76, 0.50, 0.36, 1.0), roughness=0.42, subsurface=0.35)
shorts_mat = make_material("Shorts", color=(0.1, 0.25, 0.65, 1.0), roughness=0.65)

root = create_pivot("Root", (0, 0, 0.95))
r_shoulder = create_pivot("R_Shoulder", (0.27, 0, 1.44), parent=root)
l_shoulder = create_pivot("L_Shoulder", (-0.27, 0, 1.44), parent=root)
r_elbow = create_pivot("R_Elbow", (0.45, 0, 1.24), parent=r_shoulder)
l_elbow = create_pivot("L_Elbow", (-0.45, 0, 1.24), parent=l_shoulder)
r_hand = create_pivot("R_Hand", (0.55, 0, 1.0), parent=r_elbow)
l_hand = create_pivot("L_Hand", (-0.55, 0, 1.0), parent=l_elbow)

torso = create_organic_part("Torso", [
    {"loc": (0.11, -0.07, 1.38), "scale": (0.13, 0.10, 0.11), "rot": (0, 0, -10)},
    {"loc": (-0.11, -0.07, 1.38), "scale": (0.13, 0.10, 0.11), "rot": (0, 0, 10)},
    {"loc": (0.0, 0.02, 1.24), "scale": (0.19, 0.13, 0.22), "rot": (0, 0, 0)},
], material=skin, parent=root)

r_arm = create_organic_part("R_Arm", [
    {"loc": (0.30, 0.0, 1.42), "scale": (0.09, 0.09, 0.10), "rot": (0, 0, 0)},
    {"loc": (0.34, -0.02, 1.24), "scale": (0.07, 0.08, 0.14), "rot": (0, 10, 0)},
], material=skin, parent=r_shoulder)

l_arm = create_organic_part("L_Arm", [
    {"loc": (-0.30, 0.0, 1.42), "scale": (0.09, 0.09, 0.10), "rot": (0, 0, 0)},
    {"loc": (-0.34, -0.02, 1.24), "scale": (0.07, 0.08, 0.14), "rot": (0, -10, 0)},
], material=skin, parent=l_shoulder)

r_leg = create_organic_part("R_Leg", [
    {"loc": (0.15, -0.15, 0.85), "scale": (0.12, 0.15, 0.12), "rot": (0, 0, 0)},
    {"loc": (0.15, -0.35, 0.65), "scale": (0.10, 0.12, 0.10), "rot": (0, 0, 0)},
], material=skin, parent=root)

l_leg = create_organic_part("L_Leg", [
    {"loc": (-0.15, -0.15, 0.85), "scale": (0.12, 0.15, 0.12), "rot": (0, 0, 0)},
    {"loc": (-0.15, -0.35, 0.65), "scale": (0.10, 0.12, 0.10), "rot": (0, 0, 0)},
], material=skin, parent=root)

shorts = create_organic_part("Shorts", [
    {"loc": (0.15, -0.45, 0.75), "scale": (0.25, 0.15, 0.10), "rot": (0, 0, 0)},
    {"loc": (-0.15, -0.45, 0.75), "scale": (0.25, 0.15, 0.10), "rot": (0, 0, 0)},
    {"loc": (0.0, -0.65, 0.75), "scale": (0.35, 0.10, 0.10), "rot": (0, 0, 0)},
], material=shorts_mat, parent=root)

animate_rotation(r_shoulder, {1: (0, 0, 0), 40: (-70, 0, -20), 80: (-70, 0, -20), 120: (0, 0, 0)})
animate_rotation(l_shoulder, {1: (0, 0, 0), 40: (-70, 0, 20), 80: (-70, 0, 20), 120: (0, 0, 0)})
animate_rotation(r_elbow, {1: (0, 0, 0), 40: (-100, 0, 0), 80: (-100, 0, 0), 120: (0, 0, 0)})
animate_rotation(l_elbow, {1: (0, 0, 0), 40: (-100, 0, 0), 80: (-100, 0, 0), 120: (0, 0, 0)})

# --- Automated Studio Framing, Save, Export & Preview Render ---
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

bpy.ops.wm.save_as_mainfile(filepath=r'C:\Users\pc\Desktop\blender_ai_studio\workspace\outputs\result.blend')
try:
    bpy.ops.export_scene.gltf(filepath=r'C:\Users\pc\Desktop\blender_ai_studio\workspace\outputs\result.glb', export_format='GLB')
except Exception as _exp_err:
    print("GLB export warning:", _exp_err)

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
