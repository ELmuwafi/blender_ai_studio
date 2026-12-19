import os
import shutil
import subprocess

os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

try:
    import open3d as o3d
    HAS_OPEN3D = True
except (Exception, SystemExit) as _o3d_err:
    o3d = None
    HAS_OPEN3D = False
    print(f" تنبيه: تعذر تحميل Open3D ({_o3d_err}). سيتم الاعتماد على Trimesh كبديل تلقائي.")

import cv2
import numpy as np
import trimesh

try:
    from rembg import remove as rembg_remove
    HAS_REMBG = True
except (Exception, SystemExit) as _rembg_err:
    rembg_remove = None
    HAS_REMBG = False
    print(f" تنبيه: تعذر تحميل rembg ({_rembg_err}). سيتم استخدام OpenCV كبديل تلقائي.")


class Vision3DPipeline:
    def __init__(self, workspace_dir: str = "./workspace"):
        self.workspace_dir = workspace_dir
        os.makedirs(self.workspace_dir, exist_ok=True)

    def remove_background(self, input_image_path: str, output_image_path: str) -> str:
        img = cv2.imread(input_image_path, cv2.IMREAD_UNCHANGED)
        if img is None:
            raise FileNotFoundError(f"تعذر قراءة الصورة: {input_image_path}")

        if HAS_REMBG and rembg_remove is not None:
            rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            result_rgba = rembg_remove(rgb)
            bgra = cv2.cvtColor(result_rgba, cv2.COLOR_RGBA2BGRA)
            cv2.imwrite(output_image_path, bgra)
            return output_image_path

        bgr = img[:, :, :3] if img.ndim == 3 and img.shape[2] == 4 else img
        h, w = bgr.shape[:2]
        mask = np.zeros((h, w), np.uint8)
        bgd_model = np.zeros((1, 65), np.float64)
        fgd_model = np.zeros((1, 65), np.float64)
        rect = (int(w * 0.05), int(h * 0.05), int(w * 0.9), int(h * 0.9))
        cv2.grabCut(bgr, mask, rect, bgd_model, fgd_model, 5, cv2.GC_INIT_WITH_RECT)
        alpha = np.where((mask == 2) | (mask == 0), 0, 255).astype("uint8")
        bgra = cv2.merge([bgr[:, :, 0], bgr[:, :, 1], bgr[:, :, 2], alpha])
        cv2.imwrite(output_image_path, bgra)
        return output_image_path

    def reconstruct_from_images_colmap(self, image_folder: str, output_dir: str, log_callback=None) -> str:
        colmap_bin = shutil.which("colmap")
        if not colmap_bin:
            raise FileNotFoundError("أداة COLMAP غير مثبتة أو غير مضافة إلى متغير النظام PATH.")

        os.makedirs(output_dir, exist_ok=True)
        if log_callback:
            log_callback(" جاري تشغيل COLMAP لاستخراج النقاط ثلاثية الأبعاد من الصور...")

        cmd = [
            colmap_bin, "automatic_reconstructor",
            "--workspace_path", output_dir,
            "--image_path", image_folder,
            "--dense", "1",
        ]
        subprocess.run(cmd, check=True)
        ply_path = os.path.join(output_dir, "dense", "0", "meshed-poisson.ply")
        if not os.path.exists(ply_path):
            raise RuntimeError("لم يكتمل توليد المجسم من COLMAP.")
        return ply_path

    def clean_and_repair_mesh(self, raw_mesh_path: str, export_glb_path: str) -> str:
        target_path = raw_mesh_path
        if HAS_OPEN3D and o3d is not None:
            o3d_mesh = o3d.io.read_triangle_mesh(raw_mesh_path)
            o3d_mesh.remove_duplicated_vertices()
            o3d_mesh.remove_degenerate_triangles()
            o3d_mesh.compute_vertex_normals()
            target_path = raw_mesh_path + "_cleaned.obj"
            o3d.io.write_triangle_mesh(target_path, o3d_mesh)

        mesh = trimesh.load(target_path, force="mesh")
        mesh.merge_vertices()
        mesh.remove_degenerate_faces()
        mesh.remove_duplicate_faces()
        trimesh.repair.fill_holes(mesh)
        trimesh.repair.fix_normals(mesh)
        mesh.export(export_glb_path)
        return export_glb_path