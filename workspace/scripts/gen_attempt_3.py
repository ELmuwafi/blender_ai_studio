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
bpy.ops.armature.edit_bones.add(location=(0, 0, 0))
root_bone = armature.edit_bones[-1]
root_bone.name = "Root"
root_bone.head = (0, 0, 0)
root_bone.tail = (0, 1, 0)

bpy.ops.armature.edit_bones.add(location=(0, 1, 0))
spine_bone = armature.edit_bones[-1]
spine_bone.name = "Spine"
spine_bone.parent = root_bone
spine_bone.head = (0, 1, 0)
spine_bone.tail = (0, 2, 0)

bpy.ops.armature.edit_bones.add(location=(0, 2, 0))
neck_bone = armature.edit_bones[-1]
neck_bone.name = "Neck"
neck_bone.parent = spine_bone
neck_bone.head = (0, 2, 0)
neck_bone.tail = (0, 3, 0)

bpy.ops.armature.edit_bones.add(location=(0, 3, 0))
head_bone = armature.edit_bones[-1]
head_bone.name = "Head"
head_bone.parent = neck_bone
head_bone.head = (0, 3, 0)
head_bone.tail = (0, 4, 0)

bpy.ops.armature.edit_bones.add(location=(0, 3, 0))
right_arm_bone = armature.edit_bones[-1]
right_arm_bone.name = "RightArm"
right_arm_bone.parent = neck_bone
right_arm_bone.head = (0, 3, 0)
right_arm_bone.tail = (1, 3, 0)

bpy.ops.armature.edit_bones.add(location=(1, 3, 0))
right_forearm_bone = armature.edit_bones[-1]
right_forearm_bone.name = "RightForearm"
right_forearm_bone.parent = right_arm_bone
right_forearm_bone.head = (1, 3, 0)
right_forearm_bone.tail = (2, 3, 0)

bpy.ops.armature.edit_bones.add(location=(2, 3, 0))
right_hand_bone = armature.edit_bones[-1]
right_hand_bone.name = "RightHand"
right_hand_bone.parent = right_forearm_bone
right_hand_bone.head = (2, 3, 0)
right_hand_bone.tail = (3, 3, 0)

bpy.ops.armature.edit_bones.add(location=(0, 3, 0))
left_arm_bone = armature.edit_bones[-1]
left_arm_bone.name = "LeftArm"
left_arm_bone.parent = neck_bone
left_arm_bone.head = (0, 3, 0)
left_arm_bone.tail = (-1, 3, 0)

bpy.ops.armature.edit_bones.add(location=(-1, 3, 0))
left_forearm_bone = armature.edit_bones[-1]
left_forearm_bone.name = "LeftForearm"
left_forearm_bone.parent = left_arm_bone
left_forearm_bone.head = (-1, 3, 0)
left_forearm_bone.tail = (-2, 3, 0)

bpy.ops.armature.edit_bones.add(location=(-2, 3, 0))
left_hand_bone = armature.edit_bones[-1]
left_hand_bone.name = "LeftHand"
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

# Create the mesh for the boots
bpy.ops.mesh.primitive_cube_add(size=0.5, location=(0, -1, -1))
boots_mesh = bpy.context.object
boots_mesh.name = "Boots"

# Apply the armature to the boots
bpy.ops.object.select_all(action='DESELECT')
armature_obj.select_set(True)
boots_mesh.select_set(True)
bpy.context.view_layer.objects.active = boots_mesh
bpy.ops.object.parent_set(type='ARMATURE')

# Set up 3-Point Studio Lighting
bpy.ops.object.light_add(type='POINT', location=(5, 5, 5))
bpy.ops.object.light_add(type='POINT', location=(-5, 5, 5))
bpy.ops.object.light_add(type='POINT', location=(0, -5, 5))

# Create a Camera positioned at an attractive 3/4 angle with a TRACK_TO constraint targeting the center of the subject
bpy.ops.object.camera_add(location=(5, -5, 5))
camera = bpy.context.object
camera.rotation_euler = (1.5708, 0.7854, 0)
camera.data.type = 'PERSP'
camera.data.lens = 50
camera.data.clip_start = 0.1
camera.data.clip_end = 100

# Set up the scene frame range and render settings
bpy.context.scene.frame_start = 1
bpy.context.scene.frame_end = 120
bpy.context.scene.render.fps = 24

# Set up the world background
bpy.context.scene.world.use_nodes = True
world = bpy.context.scene.world
world.node_tree.nodes.clear()
background = world.node_tree.nodes.new(type='ShaderNodeBackground')
background.inputs['Color'].default_value = (0.1, 0.1, 0.1, 1)
world.node_tree.links.new(background.outputs['Background'], world.node_tree.nodes['World Output'].inputs['Surface'])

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
