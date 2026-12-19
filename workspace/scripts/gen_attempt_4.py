import bpy

# Clear the scene
bpy.ops.wm.read_factory_settings(use_empty=True)

# Create a new empty object for the rig
armature = bpy.data.armatures.new("Armature")
armature_obj = bpy.data.objects.new("Armature", armature)
bpy.context.collection.objects.link(armature_obj)
bpy.context.view_layer.objects.active = armature_obj
bpy.ops.object.mode_set(mode='EDIT')

# Create the bone structure
bpy.ops.armature.edit_bones.add(name="Root")
root_bone = armature.edit_bones["Root"]
root_bone.head = (0, 0, 0)
root_bone.tail = (0, 1, 0)

bpy.ops.armature.edit_bones.add(name="Spine")
spine_bone = armature.edit_bones["Spine"]
spine_bone.parent = root_bone
spine_bone.head = (0, 1, 0)
spine_bone.tail = (0, 2, 0)

bpy.ops.armature.edit_bones.add(name="Neck")
neck_bone = armature.edit_bones["Neck"]
neck_bone.parent = spine_bone
neck_bone.head = (0, 2, 0)
neck_bone.tail = (0, 3, 0)

bpy.ops.armature.edit_bones.add(name="Head")
head_bone = armature.edit_bones["Head"]
head_bone.parent = neck_bone
head_bone.head = (0, 3, 0)
head_bone.tail = (0, 4, 0)

bpy.ops.armature.edit_bones.add(name="RightArm")
right_arm_bone = armature.edit_bones["RightArm"]
right_arm_bone.parent = neck_bone
right_arm_bone.head = (0, 3, 0)
right_arm_bone.tail = (1, 3, 0)

bpy.ops.armature.edit_bones.add(name="RightForearm")
right_forearm_bone = armature.edit_bones["RightForearm"]
right_forearm_bone.parent = right_arm_bone
right_forearm_bone.head = (1, 3, 0)
right_forearm_bone.tail = (2, 3, 0)

bpy.ops.armature.edit_bones.add(name="RightHand")
right_hand_bone = armature.edit_bones["RightHand"]
right_hand_bone.parent = right_forearm_bone
right_hand_bone.head = (2, 3, 0)
right_hand_bone.tail = (3, 3, 0)

bpy.ops.armature.edit_bones.add(name="LeftArm")
left_arm_bone = armature.edit_bones["LeftArm"]
left_arm_bone.parent = neck_bone
left_arm_bone.head = (0, 3, 0)
left_arm_bone.tail = (-1, 3, 0)

bpy.ops.armature.edit_bones.add(name="LeftForearm")
left_forearm_bone = armature.edit_bones["LeftForearm"]
left_forearm_bone.parent = left_arm_bone
left_forearm_bone.head = (-1, 3, 0)
left_forearm_bone.tail = (-2, 3, 0)

bpy.ops.armature.edit_bones.add(name="LeftHand")
left_hand_bone = armature.edit_bones["LeftHand"]
left_hand_bone.parent = left_forearm_bone
left_hand_bone.head = (-2, 3, 0)
left_hand_bone.tail = (-3, 3, 0)

bpy.ops.object.mode_set(mode='OBJECT')

# Create the mesh for the character
bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0))
character_mesh = bpy.context.object
character_mesh.name = "Character"

# Apply the armature to the character
bpy.ops.object.select_all(action='DESELECT')
armature_obj.select_set(True)
character_mesh.select_set(True)
bpy.context.view_layer.objects.active = character_mesh
bpy.ops.object.parent_set(type='ARMATURE')

# Create materials
material1 = bpy.data.materials.new(name="Material1")
material1.use_nodes = True
nodes = material1.node_tree.nodes
links = material1.node_tree.links
bsdf = nodes.get('Principled BSDF')
bsdf.inputs['Base Color'].default_value = (0.8, 0.2, 0.2, 1)
material1.node_tree.nodes.remove(material1.node_tree.nodes.get('Principled BSDF'))
material1.node_tree.nodes.new(type='ShaderNodeBsdfPrincipled')
material1.node_tree.links.new(material1.node_tree.nodes['Principled BSDF'].outputs['BSDF'], material1.node_tree.nodes['Material Output'].inputs['Surface'])

material2 = bpy.data.materials.new(name="Material2")
material2.use_nodes = True
nodes = material2.node_tree.nodes
links = material2.node_tree.links
bsdf = nodes.get('Principled BSDF')
bsdf.inputs['Base Color'].default_value = (0.2, 0.8, 0.2, 1)
material2.node_tree.nodes.remove(material2.node_tree.nodes.get('Principled BSDF'))
material2.node_tree.nodes.new(type='ShaderNodeBsdfPrincipled')
material2.node_tree.links.new(material2.node_tree.nodes['Principled BSDF'].outputs['BSDF'], material2.node_tree.nodes['Material Output'].inputs['Surface'])

material3 = bpy.data.materials.new(name="Material3")
material3.use_nodes = True
nodes = material3.node_tree.nodes
links = material3.node_tree.links
bsdf = nodes.get('Principled BSDF')
bsdf.inputs['Base Color'].default_value = (0.2, 0.2, 0.8, 1)
material3.node_tree.nodes.remove(material3.node_tree.nodes.get('Principled BSDF'))
material3.node_tree.nodes.new(type='ShaderNodeBsdfPrincipled')
material3.node_tree.links.new(material3.node_tree.nodes['Principled BSDF'].outputs['BSDF'], material3.node_tree.nodes['Material Output'].inputs['Surface'])

material4 = bpy.data.materials.new(name="Material4")
material4.use_nodes = True
nodes = material4.node_tree.nodes
links = material4.node_tree.links
bsdf = nodes.get('Principled BSDF')
bsdf.inputs['Base Color'].default_value = (0.8, 0.8, 0.2, 1)
material4.node_tree.nodes.remove(material4.node_tree.nodes.get('Principled BSDF'))
material4.node_tree.nodes.new(type='ShaderNodeBsdfPrincipled')
material4.node_tree.links.new(material4.node_tree.nodes['Principled BSDF'].outputs['BSDF'], material4.node_tree.nodes['Material Output'].inputs['Surface'])

# Assign materials to the character
character_mesh.data.materials.append(material1)
character_mesh.data.materials.append(material2)
character_mesh.data.materials.append(material3)
character_mesh.data.materials.append(material4)

# Set up 3-Point Studio Lighting
bpy.ops.object.light_add(type='POINT', location=(10, 10, 10))
bpy.ops.object.light_add(type='POINT', location=(-10, 10, 10))
bpy.ops.object.light_add(type='POINT', location=(0, -10, 10))

# Create a Camera positioned at an attractive 3/4 angle with a TRACK_TO constraint targeting the center of the subject
bpy.ops.object.camera_add(location=(10, -10, 10))
camera = bpy.context.object
camera.rotation_euler = (1.5708, 0, 0)
camera_constraint = camera.constraints.new(type='TRACK_TO')
camera_constraint.target = bpy.data.objects['Armature']
camera_constraint.track_axis = 'TRACK_NEGATIVE_Z'
camera_constraint.up_axis = 'UP_Y'

# Set scene frame range and FPS
bpy.context.scene.frame_start = 1
bpy.context.scene.frame_end = 120
bpy.context.scene.render.fps = 24

# Animate the character
root_bone.keyframe_insert(data_path='rotation_euler', frame=1)
root_bone.rotation_euler = (0, 0, 0)
root_bone.keyframe_insert(data_path='rotation_euler', frame=60)
root_bone.rotation_euler = (0, 1.5708, 0)
root_bone.keyframe_insert(data_path='rotation_euler', frame=120)
root_bone.rotation_euler = (0, 0, 0)

# --- Automated Studio Framing, Save, Export & Preview Render ---
import bpy
import mathutils

scene = bpy.context.scene

# التأكد من أننا في وضع OBJECT قبل التصدير والريندر
try:
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        bpy.ops.object.mode_set(mode='OBJECT')
except Exception:
    pass

# التأكد من وجود كاميرا مضبوطة على مركز المجسمات
meshes = [o for o in scene.objects if o.type == 'MESH']
if scene.camera is None:
    cam_data = bpy.data.cameras.new('AutoStudioCam')
    cam_obj = bpy.data.objects.new('AutoStudioCam', cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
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
        size = max((max_v - min_v).length, 2.0)
        cam_obj.location = center + mathutils.Vector((size * 1.15, -size * 1.45, size * 0.65))
        direction = center - cam_obj.location
        cam_obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    else:
        cam_obj.location = (5.0, -6.0, 3.5)
        cam_obj.rotation_euler = (1.1, 0.0, 0.65)

# التأكد من وجود إضاءة في المشهد
if not any(o.type == 'LIGHT' for o in scene.objects):
    light_data = bpy.data.lights.new('AutoKeyLight', type='AREA')
    light_data.energy = 600
    light_data.size = 4.0
    light_obj = bpy.data.objects.new('AutoKeyLight', light_data)
    light_obj.location = (4.0, -4.0, 6.0)
    scene.collection.objects.link(light_obj)

# حفظ ملف Blender وتصدير GLB
bpy.ops.wm.save_as_mainfile(filepath=r'C:\Users\pc\Desktop\blender_ai_studio\workspace\outputs\result.blend')
try:
    bpy.ops.export_scene.gltf(filepath=r'C:\Users\pc\Desktop\blender_ai_studio\workspace\outputs\result.glb', export_format='GLB')
except Exception as _exp_err:
    print("GLB export warning:", _exp_err)

# ريندر صورة معاينة سريعة باستخدام Cycles CPU (مستقر 100% في الخلفية)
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
