"""
محرك نحت الوجوه التشريحي داخل Blender 4.4 باستخدام NumPy Vectorized Sculpting.
ينحت الرأس بدقة عالية:
- الجمجمة والجبهة وحاجز الحواجب
- محاجر العيون والجفن العلوي والسفلي ومقلتا العين (قزحية + بؤبؤ + قرنية)
- الأنف (الجسر + الأرنبة + الأجنحة + فتحات الأنف + النثرة)
- الوجنتان وتجويف الخدين والخطوط الأنفية الشفوية
- الشفة العليا (مع قوس كيوبيد) + خط الشفتين + الشفة السفلى
- خط الفك + الذقن + شق الذقن
- الأذنان بتفاصيلهما (Helix, Concha, Antihelix, Lobe, Tragus)
- الرقبة التشريحية والشعر العلوي
"""

import json
import math
import os


# الجينوم القياسي للوجه (36 معامل نحت تشريحي بحدود آمنة تماماً)
FACE_GENOME_BOUNDS = {
    # الرأس والجمجمة والفك
    "head_width": (0.82, 1.20, 1.00),
    "head_height": (0.88, 1.16, 1.00),
    "head_depth": (0.86, 1.15, 1.00),
    "forehead_width": (0.80, 1.20, 1.00),
    "brow_ridge": (0.40, 1.80, 1.00),
    "cheekbone_prominence": (0.40, 1.85, 1.00),
    "cheek_fullness": (0.50, 1.65, 1.00),
    "jaw_width": (0.72, 1.32, 1.00),
    "jaw_angle": (0.40, 1.75, 1.00),
    "chin_height": (0.60, 1.50, 1.00),
    "chin_width": (0.65, 1.45, 1.00),
    "chin_protrusion": (0.45, 1.75, 1.00),
    "chin_cleft": (0.00, 1.20, 0.15),
    # العيون والحواجب
    "eye_spacing": (0.82, 1.20, 1.00),
    "eye_vertical": (-0.06, 0.06, 0.00),
    "eye_size": (0.78, 1.26, 1.00),
    "eye_socket_depth": (0.60, 1.55, 1.00),
    "eyelid_fullness": (0.55, 1.55, 1.00),
    "brow_arch": (0.40, 1.70, 1.00),
    # الأنف
    "nose_length": (0.78, 1.26, 1.00),
    "nose_bridge_width": (0.60, 1.55, 1.00),
    "nose_bridge_hump": (-0.60, 1.20, 0.10),
    "nose_tip_protrusion": (0.65, 1.55, 1.00),
    "nose_tip_upturn": (-0.60, 0.80, 0.05),
    "nostril_width": (0.68, 1.45, 1.00),
    "nostril_depth": (0.60, 1.65, 1.00),
    # الفم والشفاه
    "mouth_width": (0.76, 1.30, 1.00),
    "mouth_vertical": (-0.06, 0.06, 0.00),
    "upper_lip_fullness": (0.55, 1.70, 1.00),
    "lower_lip_fullness": (0.55, 1.75, 1.00),
    "cupids_bow": (0.40, 1.70, 1.00),
    "mouth_smile": (-0.50, 0.70, 0.05),
    # الأذنان
    "ear_size": (0.72, 1.35, 1.00),
    "ear_protrusion": (0.50, 1.65, 1.00),
    "ear_vertical": (-0.05, 0.05, 0.00),
    "ear_lobe_fullness": (0.60, 1.50, 1.00),
    # عمق التضاريس السطحية والألوان والخامات
    "relief_strength": (0.00, 0.014, 0.006),
    "texture_blend": (0.00, 1.00, 0.85),
    "skin_r": (0.15, 0.95, 0.76),
    "skin_g": (0.10, 0.85, 0.57),
    "skin_b": (0.08, 0.78, 0.46),
    "lip_r": (0.20, 0.90, 0.62),
    "lip_g": (0.10, 0.65, 0.34),
    "lip_b": (0.10, 0.65, 0.33),
    "brow_r": (0.02, 0.60, 0.14),
    "brow_g": (0.02, 0.50, 0.10),
    "brow_b": (0.02, 0.45, 0.08),
    "hair_r": (0.02, 0.75, 0.12),
    "hair_g": (0.02, 0.65, 0.09),
    "hair_b": (0.02, 0.60, 0.07),
    "hair_volume": (0.00, 1.40, 0.65),
    "light_energy": (0.55, 1.65, 1.00),
    "camera_zoom": (0.85, 1.18, 1.00),
}

# ربط كل منطقة تشريحية بمعاملات النحت المسؤولة عنها (للتطوير الذاتي الموجّه)
ZONE_TO_PARAMS = {
    "forehead_brows": ["forehead_width", "head_height", "brow_ridge", "brow_arch", "brow_r", "brow_g", "brow_b", "hair_volume", "hair_r", "hair_g", "hair_b"],
    "eyes": ["eye_spacing", "eye_vertical", "eye_size", "eye_socket_depth", "eyelid_fullness", "brow_ridge"],
    "nose": ["nose_length", "nose_bridge_width", "nose_bridge_hump", "nose_tip_protrusion", "nose_tip_upturn", "nostril_width", "nostril_depth", "relief_strength"],
    "cheeks_ears": ["head_width", "cheekbone_prominence", "cheek_fullness", "ear_size", "ear_protrusion", "ear_vertical", "ear_lobe_fullness", "skin_r", "skin_g", "skin_b"],
    "mouth_lips": ["mouth_width", "mouth_vertical", "upper_lip_fullness", "lower_lip_fullness", "cupids_bow", "mouth_smile", "lip_r", "lip_g", "lip_b"],
    "jaw_chin": ["jaw_width", "jaw_angle", "chin_height", "chin_width", "chin_protrusion", "chin_cleft", "head_height"],
}


def get_default_genome(hints: dict | None = None) -> dict:
    genome = {k: v[2] for k, v in FACE_GENOME_BOUNDS.items()}
    if hints:
        for k, val in hints.items():
            if k in FACE_GENOME_BOUNDS:
                lo, hi, _ = FACE_GENOME_BOUNDS[k]
                genome[k] = round(float(max(lo, min(hi, val))), 4)
    return genome


BLENDER_FACE_SCULPT_TEMPLATE = r'''
import json
import math
import os
import bpy
import mathutils
import numpy as np

CONFIG_PATH = __CONFIG_PATH__
with open(CONFIG_PATH, "r", encoding="utf-8") as _cf:
    CFG = json.load(_cf)

P = CFG["genome"]
SCULPT_MODE = CFG.get("sculpt_mode", "realistic")  # "realistic" or "clay"
REF_IMG_PATH = CFG.get("ref_image_path", "")
DEPTH_IMG_PATH = CFG.get("depth_image_path", "")
OUT_BLEND = CFG["out_blend"]
OUT_GLB = CFG["out_glb"]
OUT_FRONT = CFG["out_front"]
OUT_ANGLE = CFG["out_angle"]
RENDER_SIZE = int(CFG.get("render_size", 384))
RENDER_SAMPLES = int(CFG.get("render_samples", 12))


def gauss(x, s):
    """دالة غاوس آمنة تعمل مع الأرقام الفردية ومصفوفات NumPy معاً"""
    return np.exp(-0.5 * ((x / np.maximum(s, 1e-5)) ** 2))


def gauss2(dx, dz, sx, sz):
    """دالة غاوس ثنائية الأبعاد آمنة مع مصفوفات NumPy"""
    return np.exp(-0.5 * ((dx / np.maximum(sx, 1e-5)) ** 2 + (dz / np.maximum(sz, 1e-5)) ** 2))


def set_smooth(obj):
    if obj and obj.type == "MESH" and obj.data and len(obj.data.polygons) > 0:
        obj.data.polygons.foreach_set("use_smooth", [True] * len(obj.data.polygons))
        obj.data.update()


def make_pbr_mat(name, color, roughness=0.45, metallic=0.0, sss=0.0, coat=0.0, bump_strength=0.03, bump_scale=120.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Subsurface Weight" in bsdf.inputs and sss > 0:
        bsdf.inputs["Subsurface Weight"].default_value = sss
    if "Coat Weight" in bsdf.inputs and coat > 0:
        bsdf.inputs["Coat Weight"].default_value = coat
    if bump_strength > 0:
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 8.0
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.002
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_face_material():
    if SCULPT_MODE == "clay":
        return make_pbr_mat(
            "ZBrushClayMat",
            color=(0.64, 0.47, 0.40),
            roughness=0.42,
            sss=0.12,
            bump_strength=0.015,
            bump_scale=180.0,
        )

    skin_col = (P["skin_r"], P["skin_g"], P["skin_b"])
    mat = bpy.data.materials.new(name="RealisticSkinMat")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.46
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.22

    # مسام البشرة الدقيقة
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 260.0
    noise.inputs["Detail"].default_value = 10.0
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.025
    bump.inputs["Distance"].default_value = 0.0012
    links.new(noise.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    blend_val = float(P.get("texture_blend", 0.85))
    if REF_IMG_PATH and os.path.exists(REF_IMG_PATH) and blend_val > 0.05:
        tex = nodes.new("ShaderNodeTexImage")
        img = bpy.data.images.load(REF_IMG_PATH, check_existing=True)
        tex.image = img
        tex.extension = "EXTEND"

        uv_node = nodes.new("ShaderNodeUVMap")
        links.new(uv_node.outputs["UV"], tex.inputs["Vector"])

        geom = nodes.new("ShaderNodeNewGeometry")
        sep = nodes.new("ShaderNodeSeparateXYZ")
        links.new(geom.outputs["Normal"], sep.inputs["Vector"])

        # مزج سلس بين الصورة على الواجهة الأمامية ولون البشرة على الجانبين والخلف
        neg_y = nodes.new("ShaderNodeMath")
        neg_y.operation = "MULTIPLY"
        neg_y.inputs[1].default_value = -1.0
        links.new(sep.outputs["Y"], neg_y.inputs[0])

        map_r = nodes.new("ShaderNodeMapRange")
        map_r.inputs["From Min"].default_value = 0.12
        map_r.inputs["From Max"].default_value = 0.58
        map_r.inputs["To Min"].default_value = 0.0
        map_r.inputs["To Max"].default_value = blend_val
        links.new(neg_y.outputs["Value"], map_r.inputs["Value"])

        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[6].default_value = (skin_col[0], skin_col[1], skin_col[2], 1.0)
        links.new(map_r.outputs["Result"], mix.inputs[0])
        links.new(tex.outputs["Color"], mix.inputs[7])
        links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = (skin_col[0], skin_col[1], skin_col[2], 1.0)

    return mat


def load_depth_array():
    if not DEPTH_IMG_PATH or not os.path.exists(DEPTH_IMG_PATH):
        return None
    try:
        b_img = bpy.data.images.load(DEPTH_IMG_PATH, check_existing=True)
        w, h = b_img.size[0], b_img.size[1]
        px = np.array(b_img.pixels[:], dtype=np.float32).reshape((h, w, 4))
        return px[:, :, 0]
    except Exception:
        return None


def build_sculpted_head(face_mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=112, ring_count=84, radius=1.0, location=(0, 0, 0))
    head = bpy.context.active_object
    head.name = "SculptedHead"
    mesh = head.data

    n_verts = len(mesh.vertices)
    co = np.empty(n_verts * 3, dtype=np.float64)
    mesh.vertices.foreach_get("co", co)
    pts = co.reshape((n_verts, 3))

    ux = pts[:, 0].copy()
    uy = pts[:, 1].copy()
    uz = pts[:, 2].copy()
    ax = np.abs(ux)

    # أبعاد الرأس الأساسية بالمتر
    head_w = 0.077 * P["head_width"]
    head_d = 0.098 * P["head_depth"]
    head_h = 0.118 * P["head_height"]

    x = ux * head_w
    y = uy * head_d
    z = uz * head_h

    # قناع الواجهة الأمامية (يمنع تشوه مؤخرة الجمجمة)
    fmask = np.clip((-uy - 0.12) / 0.45, 0.0, 1.0)

    # 1) تشكيل الجمجمة والجبهة (عرض الجبهة وامتلاء القحف الخلفي)
    forehead_zone = np.clip((uz - 0.22) / 0.55, 0.0, 1.0) * fmask
    x *= 1.0 + (P["forehead_width"] - 1.0) * 0.18 * forehead_zone
    cranium_back = np.clip((uz + 0.15) / 0.85, 0.0, 1.0) * np.clip((uy + 0.1) / 0.8, 0.0, 1.0)
    y += 0.014 * cranium_back
    z += 0.008 * np.clip(uz - 0.35, 0.0, 1.0)

    # 2) استدقاق الفك السفلي والذقن (Mandible & Chin Taper)
    lower_t = np.clip((0.08 - uz) / 1.08, 0.0, 1.0)
    jaw_taper = 1.0 - (0.48 - 0.16 * (P["jaw_width"] - 1.0)) * (lower_t ** 1.45)
    x *= np.clip(jaw_taper, 0.40, 1.25)

    # زاوية الفك الجانبية (Gonial Angle)
    jaw_corner = gauss2(ax - 0.62, uz + 0.44, 0.20, 0.20) * np.clip((-uy + 0.35) / 0.7, 0.0, 1.0)
    x += np.sign(ux) * 0.0085 * P["jaw_angle"] * jaw_corner

    # 3) حاجز الحواجب (Brow Ridge) وتجويف ما بين الحاجبين (Glabella)
    brow_z = 0.26 + P["eye_vertical"] + 0.03 * (P["brow_arch"] - 1.0) * gauss(ax - 0.30, 0.14)
    brow_m = gauss2(ax - 0.27, uz - brow_z, 0.24, 0.075) * fmask
    y -= 0.0065 * P["brow_ridge"] * brow_m
    glabella = gauss2(ax, uz - (0.21 + P["eye_vertical"]), 0.08, 0.065) * fmask
    y += 0.0032 * glabella

    # 4) محاجر العيون والجفن العلوي والسفلي (Eye Sockets & Eyelids)
    eye_x = 0.295 * P["eye_spacing"]
    eye_z = 0.085 + P["eye_vertical"]
    eye_sx = 0.118 * P["eye_size"]
    eye_sz = 0.078 * P["eye_size"]

    # تجويف المحجر العظمي
    socket_m = gauss2(ax - eye_x, uz - eye_z, eye_sx * 1.38, eye_sz * 1.48) * fmask
    y += 0.0115 * P["eye_socket_depth"] * socket_m

    # فتحة العين العميقة لاحتضان مقلة العين دون تداخل
    eye_open = gauss2(ax - eye_x, uz - eye_z, eye_sx * 0.82, eye_sz * 0.52) * fmask
    y += 0.0110 * eye_open

    # الجفن العلوي المقوّس
    upper_lid_z = eye_z + 0.048 * P["eye_size"]
    upper_lid = gauss2(ax - eye_x, uz - upper_lid_z, eye_sx * 0.96, 0.026) * fmask
    y -= 0.0062 * P["eyelid_fullness"] * upper_lid

    # الجفن السفلي
    lower_lid_z = eye_z - 0.044 * P["eye_size"]
    lower_lid = gauss2(ax - eye_x, uz - lower_lid_z, eye_sx * 0.90, 0.024) * fmask
    y -= 0.0042 * P["eyelid_fullness"] * lower_lid

    # 5) نحت الأنف الكامل (الجسر + الأرنبة + الأجنحة + الفتحتان + النثرة)
    nose_top_z = 0.16 + P["eye_vertical"] * 0.6
    nose_len = 0.34 * P["nose_length"]
    nose_tip_z = nose_top_z - nose_len
    bridge_w = 0.072 * P["nose_bridge_width"]

    # جسر الأنف المتدرج
    t_nose = np.clip((nose_top_z - uz) / max(nose_len, 0.12), 0.0, 1.0)
    in_nose_z = (uz <= nose_top_z + 0.05) & (uz >= nose_tip_z - 0.06)
    nose_profile = np.where(
        in_nose_z,
        np.sin(np.clip(t_nose, 0.0, 1.0) * math.pi * 0.62) + 0.25 * P["nose_bridge_hump"] * gauss(t_nose - 0.42, 0.20),
        0.0,
    )
    bridge_m = gauss(ax, bridge_w * (0.85 + 0.25 * t_nose)) * nose_profile * fmask
    y -= 0.020 * P["nose_tip_protrusion"] * bridge_m

    # أرنبة الأنف (Nasal Tip)
    tip_m = gauss2(ax, uz - nose_tip_z, 0.078 * P["nostril_width"], 0.064) * fmask
    y -= 0.0155 * P["nose_tip_protrusion"] * tip_m
    z += 0.0055 * P["nose_tip_upturn"] * tip_m

    # أجنحة الأنف الجانبية (Nasal Alae)
    ala_x = 0.112 * P["nostril_width"]
    ala_z = nose_tip_z - 0.020
    ala_m = gauss2(ax - ala_x, uz - ala_z, 0.052 * P["nostril_width"], 0.044) * fmask
    y -= 0.0095 * ala_m
    x += np.sign(ux) * 0.0045 * P["nostril_width"] * ala_m

    # فتحتا الأنف المحفورتان بعمق (Nostrils)
    nostril_x = 0.064 * P["nostril_width"]
    nostril_z = nose_tip_z - 0.052
    nostril_m = gauss2(ax - nostril_x, uz - nostril_z, 0.032 * P["nostril_width"], 0.024) * fmask
    y += 0.0105 * P["nostril_depth"] * nostril_m
    z += 0.0035 * nostril_m

    # النثرة (Philtrum) تحت الأنف
    philtrum_z = nose_tip_z - 0.105
    philtrum_m = gauss2(ax, uz - philtrum_z, 0.034, 0.045) * fmask
    y += 0.0028 * philtrum_m

    # 6) الوجنتان وتجويف الخدين (Cheekbones & Cheek Hollows)
    cheek_m = gauss2(ax - 0.48, uz + 0.08, 0.20, 0.15) * fmask
    y -= 0.0075 * P["cheekbone_prominence"] * cheek_m
    x += np.sign(ux) * 0.0055 * P["cheekbone_prominence"] * cheek_m

    cheek_lower = gauss2(ax - 0.44, uz + 0.34, 0.18, 0.16) * fmask
    y -= 0.0045 * (P["cheek_fullness"] - 1.0) * cheek_lower
    x += np.sign(ux) * 0.0040 * (P["cheek_fullness"] - 1.0) * cheek_lower

    # 7) الفم والشفاه (Upper Lip + Cupid's Bow + Lip Seam + Lower Lip)
    mouth_z = -0.415 + P["mouth_vertical"]
    mouth_w = 0.225 * P["mouth_width"]
    smile_curve = 0.028 * P["mouth_smile"] * ((ax / max(mouth_w, 0.1)) ** 2) * gauss(ax, mouth_w * 1.1)

    # الشفة العليا مع قوس كيوبيد
    cupid_dip = 1.0 - 0.30 * P["cupids_bow"] * gauss(ax, 0.032)
    upper_lip_z = mouth_z + 0.038 + smile_curve - 0.012 * P["cupids_bow"] * gauss(ax, 0.032)
    upper_lip = gauss(ax, mouth_w) * gauss(uz - upper_lip_z, 0.030) * cupid_dip * fmask
    y -= 0.0105 * P["upper_lip_fullness"] * upper_lip

    # خط إطباق الشفتين
    lip_seam = gauss(ax, mouth_w * 1.06) * gauss(uz - (mouth_z + smile_curve), 0.014) * fmask
    y += 0.0085 * lip_seam

    # الشفة السفلى
    lower_lip_z = mouth_z - 0.044 + smile_curve * 0.7
    lower_lip = gauss(ax, mouth_w * 0.88) * gauss(uz - lower_lip_z, 0.034) * fmask
    y -= 0.0110 * P["lower_lip_fullness"] * lower_lip

    # تجويف ما تحت الشفة السفلى لإبراز الذقن (Mentolabial Sulcus)
    sulcus_z = mouth_z - 0.135
    sulcus = gauss2(ax, uz - sulcus_z, 0.18, 0.052) * fmask
    y += 0.0068 * sulcus

    # 8) نحت الذقن البارز وشق الذقن (Sculpted Chin & Chin Cleft)
    chin_z = -0.76
    chin_m = gauss2(ax, uz - chin_z, 0.21 * P["chin_width"], 0.15) * fmask
    y -= 0.0135 * P["chin_protrusion"] * chin_m
    z -= 0.0120 * (P["chin_height"] - 1.0) * chin_m
    if P["chin_cleft"] > 0.02:
        cleft = gauss2(ax, uz - chin_z, 0.028, 0.075) * fmask
        y += 0.0045 * P["chin_cleft"] * cleft

    # 9) إزاحة التضاريس السطحية الموجهة من الصورة المرجعية (Photo Depth Relief)
    relief_amp = float(P.get("relief_strength", 0.006))
    depth_arr = load_depth_array()
    if depth_arr is not None and relief_amp > 0.0005:
        dh, dw = depth_arr.shape
        u_px = np.clip((x / (head_w * 2.55) + 0.5) * (dw - 1), 0, dw - 1).astype(np.int32)
        v_px = np.clip((z / (head_h * 2.55) + 0.5) * (dh - 1), 0, dh - 1).astype(np.int32)
        d_val = (depth_arr[v_px, u_px] - 0.5) * 2.0
        y -= relief_amp * d_val * (fmask ** 1.5)

    # تطبيق الإحداثيات المنحوتة
    pts[:, 0] = x
    pts[:, 1] = y
    pts[:, 2] = z
    mesh.vertices.foreach_set("co", pts.ravel())
    mesh.update()

    # إنشاء خريطة UV أمامية مطابقة تماماً للصورة المرجعية المحاذية (مُسرّعة عبر NumPy)
    uv_layer = mesh.uv_layers.new(name="FrontFaceUV")
    try:
        n_loops = len(mesh.loops)
        loop_v = np.empty(n_loops, dtype=np.int32)
        mesh.loops.foreach_get("vertex_index", loop_v)
        v_pts = pts[loop_v]
        u_coords = np.clip(0.5 + v_pts[:, 0] / (0.215 * P["camera_zoom"]), 0.01, 0.99)
        v_coords = np.clip(0.5 + (v_pts[:, 2] + 0.006) / (0.265 * P["camera_zoom"]), 0.01, 0.99)
        uv_flat = np.empty(n_loops * 2, dtype=np.float32)
        uv_flat[0::2] = u_coords
        uv_flat[1::2] = v_coords
        uv_layer.data.foreach_set("uv", uv_flat)
    except Exception:
        for poly in mesh.polygons:
            for loop_idx in poly.loop_indices:
                v_idx = mesh.loops[loop_idx].vertex_index
                vx, vy, vz = pts[v_idx]
                u_coord = 0.5 + vx / (0.215 * P["camera_zoom"])
                v_coord = 0.5 + (vz + 0.006) / (0.265 * P["camera_zoom"])
                uv_layer.data[loop_idx].uv = (float(np.clip(u_coord, 0.01, 0.99)), float(np.clip(v_coord, 0.01, 0.99)))

    sub = head.modifiers.new(name="Subsurf", type="SUBSURF")
    sub.levels = 1
    sub.render_levels = 1
    set_smooth(head)
    head.data.materials.append(face_mat)

    return head, {
        "head_w": head_w,
        "head_d": head_d,
        "head_h": head_h,
        "eye_x_norm": eye_x,
        "eye_z_norm": eye_z,
        "brow_z_norm": brow_z,
    }


def build_eyes_and_brows(geom_info):
    head_w = geom_info["head_w"]
    head_d = geom_info["head_d"]
    head_h = geom_info["head_h"]
    ex_n = geom_info["eye_x_norm"]
    ez_n = geom_info["eye_z_norm"]
    ey_n = -math.sqrt(max(1.0 - ex_n * ex_n - ez_n * ez_n, 0.1))

    eye_r = 0.0124 * P["eye_size"]
    sclera_mat = make_pbr_mat("ScleraMat", (0.92, 0.91, 0.90), roughness=0.05, coat=1.0, bump_strength=0.0)
    iris_mat = make_pbr_mat("IrisMat", (0.16, 0.11, 0.08), roughness=0.08, coat=1.0, bump_strength=0.02)
    pupil_mat = make_pbr_mat("PupilMat", (0.01, 0.01, 0.01), roughness=0.02, coat=1.0, bump_strength=0.0)
    brow_col = (0.58, 0.42, 0.36) if SCULPT_MODE == "clay" else (P["brow_r"], P["brow_g"], P["brow_b"])
    brow_mat = make_pbr_mat("BrowMat", brow_col, roughness=0.68, bump_strength=0.06, bump_scale=220.0)

    for side in (-1.0, 1.0):
        ex = side * ex_n * head_w
        ey = ey_n * head_d + 0.0145
        ez = ez_n * head_h

        # مقلة العين
        bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=18, radius=eye_r, location=(ex, ey, ez))
        ball = bpy.context.active_object
        ball.name = f"Eyeball_{'R' if side > 0 else 'L'}"
        set_smooth(ball)
        ball.data.materials.append(sclera_mat)

        # القزحية
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=eye_r * 0.48, location=(ex, ey - eye_r * 0.68, ez))
        iris = bpy.context.active_object
        iris.scale = (1.0, 0.35, 1.0)
        set_smooth(iris)
        iris.data.materials.append(iris_mat)

        # البؤبؤ
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=10, radius=eye_r * 0.24, location=(ex, ey - eye_r * 0.88, ez))
        pupil = bpy.context.active_object
        pupil.scale = (1.0, 0.30, 1.0)
        set_smooth(pupil)
        pupil.data.materials.append(pupil_mat)

        # الحاجب المنحوت المقوّس
        if SCULPT_MODE == "clay" or float(P.get("texture_blend", 0.85)) < 0.7:
            bz_base = (0.255 + P["eye_vertical"]) * head_h
            bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=1.0, location=(ex * 1.02, ey - 0.011, bz_base))
            brow = bpy.context.active_object
            brow.scale = (0.020 * P["eye_size"], 0.0045, 0.0042)
            brow.rotation_euler = (0.0, math.radians(side * -7.0 * P["brow_arch"]), math.radians(side * 12.0))
            set_smooth(brow)
            brow.data.materials.append(brow_mat)


def build_sculpted_ears(geom_info, ear_mat):
    """نحت أذنين تشريحيتين بتفاصيلهما الكاملة: Helix, Concha, Antihelix, Lobe, Tragus"""
    head_w = geom_info["head_w"]
    head_h = geom_info["head_h"]
    e_size = P["ear_size"]
    e_prot = P["ear_protrusion"]
    e_vert = P["ear_vertical"] * head_h
    lobe_f = P["ear_lobe_fullness"]

    for side in (-1.0, 1.0):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=44, ring_count=32, radius=1.0, location=(0, 0, 0))
        ear = bpy.context.active_object
        ear.name = f"SculptedEar_{'R' if side > 0 else 'L'}"
        mesh = ear.data

        n_v = len(mesh.vertices)
        co = np.empty(n_v * 3, dtype=np.float64)
        mesh.vertices.foreach_get("co", co)
        pts = co.reshape((n_v, 3))

        ux, uy, uz = pts[:, 0].copy(), pts[:, 1].copy(), pts[:, 2].copy()
        # شكل الأذن: طولها Z، عرضها الأمامي-الخلفي Y، سماكتها X
        ear_h = 0.031 * e_size
        ear_d = 0.017 * e_size
        ear_t = 0.0065 * e_size

        # تضييق الجزء السفلي قليلاً لتشكيل شحمة الأذن
        lower_taper = 1.0 - 0.28 * np.clip(-uz, 0.0, 1.0) * (1.25 - 0.25 * lobe_f)
        # قوس علوي عريض للأذن
        y_shaped = uy * ear_d * lower_taper + 0.003 * np.sin(uz * 2.2)
        z_shaped = uz * ear_h
        x_shaped = ux * ear_t

        # نحت حافة الأذن الخارجية (Helix Rim)
        outer_r = np.sqrt((uy - 0.08) ** 2 + (uz * 0.92) ** 2)
        helix = gauss(outer_r - 0.78, 0.16) * (uy > -0.45).astype(np.float64)
        x_shaped += side * 0.0042 * e_size * helix

        # نحت التجويف الداخلي العميق (Concha Bowl)
        concha = gauss2(uy + 0.10, uz + 0.05, 0.42, 0.45) * ((side * ux) > 0.0).astype(np.float64)
        x_shaped -= side * 0.0052 * e_size * concha

        # نحت الشحمة السفلية (Earlobe)
        lobe = gauss2(uy + 0.08, uz + 0.76, 0.40, 0.28)
        x_shaped += side * 0.0022 * lobe_f * lobe
        z_shaped -= 0.0035 * lobe_f * lobe

        # نحت الزنمة الأمامية (Tragus)
        tragus = gauss2(uy + 0.68, uz + 0.12, 0.22, 0.24)
        x_shaped += side * 0.0032 * tragus

        pts[:, 0] = x_shaped
        pts[:, 1] = y_shaped
        pts[:, 2] = z_shaped
        mesh.vertices.foreach_set("co", pts.ravel())
        mesh.update()

        # تثبيت الأذن في موقعها التشريحي الدقيق على جانبي الرأس
        ear.location = (
            side * (head_w * 0.94 + 0.004 * e_prot),
            0.006,
            -0.006 + e_vert,
        )
        ear.rotation_euler = (
            math.radians(-6.0),
            math.radians(side * -10.0),
            math.radians(side * (-24.0 * e_prot)),
        )

        sub = ear.modifiers.new("EarSubsurf", type="SUBSURF")
        sub.levels = 1
        sub.render_levels = 1
        set_smooth(ear)
        ear.data.materials.append(ear_mat)


def build_neck_and_hair(geom_info, skin_mat):
    head_w = geom_info["head_w"]
    head_h = geom_info["head_h"]

    # الرقبة التشريحية
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=head_w * 0.64, depth=0.14, location=(0.0, 0.015, -head_h * 1.12))
    neck = bpy.context.active_object
    neck.name = "AnatomicalNeck"
    neck.scale = (1.0, 1.06, 1.0)
    set_smooth(neck)
    neck.data.materials.append(skin_mat)

    # حجم الشعر العلوي (إذا كان مفعلاً)
    hv = float(P.get("hair_volume", 0.65))
    if hv > 0.08:
        hair_col = (0.55, 0.40, 0.34) if SCULPT_MODE == "clay" else (P["hair_r"], P["hair_g"], P["hair_b"])
        hair_mat = make_pbr_mat("HairMat", hair_col, roughness=0.62, bump_strength=0.07, bump_scale=160.0)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=32, radius=1.0, location=(0.0, 0.012, head_h * 0.14))
        hair = bpy.context.active_object
        hair.name = "SculptedHairCap"
        mesh = hair.data
        n_v = len(mesh.vertices)
        co = np.empty(n_v * 3, dtype=np.float64)
        mesh.vertices.foreach_get("co", co)
        pts = co.reshape((n_v, 3))
        ux, uy, uz = pts[:, 0].copy(), pts[:, 1].copy(), pts[:, 2].copy()

        # تغطية القحف العلوي والجوانب دون حجب الوجه
        x = ux * head_w * (1.03 + 0.07 * hv)
        y = uy * geom_info["head_d"] * (1.02 + 0.06 * hv)
        z = uz * head_h * (0.96 + 0.08 * hv)
        # رفع خط الشعر فوق الجبهة
        front_cut = np.clip((-uy - 0.15) / 0.5, 0.0, 1.0) * np.clip((0.46 - uz) / 0.65, 0.0, 1.0)
        y += 0.055 * front_cut
        z += 0.025 * front_cut

        pts[:, 0], pts[:, 1], pts[:, 2] = x, y, z
        mesh.vertices.foreach_set("co", pts.ravel())
        mesh.update()
        set_smooth(hair)
        hair.data.materials.append(hair_mat)


def setup_studio_and_render():
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = RENDER_SAMPLES
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1
    if hasattr(scene.cycles, "use_denoising"):
        scene.cycles.use_denoising = False

    world = bpy.data.worlds.new("FaceStudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.08, 0.09, 0.11, 1.0)
    bg.inputs["Strength"].default_value = 0.75 * P["light_energy"]

    e_mult = float(P["light_energy"])
    lights = [
        ("KeyLight", 42 * e_mult, (1.0, 0.96, 0.92), (0.38, -0.58, 0.32), (62, 0, 32), 0.45),
        ("FillLight", 24 * e_mult, (0.85, 0.91, 1.0), (-0.45, -0.52, 0.12), (76, 0, -40), 0.55),
        ("RimLight", 35 * e_mult, (0.96, 0.92, 1.0), (0.0, 0.45, 0.35), (-55, 0, 180), 0.40),
    ]
    for name, energy, col, loc, rot, size in lights:
        ld = bpy.data.lights.new(name, type="AREA")
        ld.energy = energy
        ld.color = col
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = tuple(math.radians(a) for a in rot)
        scene.collection.objects.link(lo)

    cam_data = bpy.data.cameras.new("PortraitCam")
    cam_data.lens = 85.0 * P["camera_zoom"]
    cam = bpy.data.objects.new("PortraitCam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    scene.render.resolution_x = RENDER_SIZE
    scene.render.resolution_y = RENDER_SIZE
    scene.render.image_settings.file_format = "PNG"

    target = mathutils.Vector((0.0, 0.0, -0.006))

    # 1) لقطة أمامية مطابقة تماماً لصورة المرجع
    cam.location = mathutils.Vector((0.0, -0.68, -0.006))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = OUT_FRONT
    bpy.ops.render.render(write_still=True)

    # 2) لقطة بزاوية 3/4 لإثبات عمق الأنف والأذنين والذقن
    cam.location = mathutils.Vector((0.36, -0.58, 0.045))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = OUT_ANGLE
    bpy.ops.render.render(write_still=True)

    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    try:
        bpy.ops.export_scene.gltf(filepath=OUT_GLB, export_format="GLB")
    except Exception:
        pass


# --- التنفيذ الرئيسي ---
bpy.ops.wm.read_factory_settings(use_empty=True)
face_material = make_face_material()
plain_skin = make_pbr_mat(
    "PlainSkinEarMat",
    color=(0.64, 0.47, 0.40) if SCULPT_MODE == "clay" else (P["skin_r"], P["skin_g"], P["skin_b"]),
    roughness=0.45,
    sss=0.20,
    bump_strength=0.02,
    bump_scale=200.0,
)
geom_info = build_sculpted_head(face_material)[1]
build_eyes_and_brows(geom_info)
build_sculpted_ears(geom_info, plain_skin)
build_neck_and_hair(geom_info, plain_skin)
setup_studio_and_render()
'''


def write_face_sculpt_script(config_dict: dict, config_path: str, script_path: str):
    """كتابة ملف إعدادات جينوم الوجه وسكربت بلندر الجاهز للتنفيذ"""
    with open(config_path, "w", encoding="utf-8") as cf:
        json.dump(config_dict, cf, ensure_ascii=False, indent=2)
    script_code = BLENDER_FACE_SCULPT_TEMPLATE.replace("__CONFIG_PATH__", repr(os.path.abspath(config_path)))
    with open(script_path, "w", encoding="utf-8") as sf:
        sf.write(script_code)