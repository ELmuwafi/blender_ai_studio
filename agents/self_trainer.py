import copy
import json
import os
import random
import time
import cv2
import numpy as np

from blender_bridge.blender_executor import BlenderExecutor
from blender_bridge.face_sculptor import (
    FACE_GENOME_BOUNDS,
    ZONE_TO_PARAMS,
    get_default_genome,
    write_face_sculpt_script,
)


ZONE_AR_NAMES = {
    "forehead_brows": "الجبهة والحواجب",
    "eyes": "العيون والجفون",
    "nose": "الأنف والفتحتان",
    "cheeks_ears": "الخدود والأذنان",
    "mouth_lips": "الفم والشفاه",
    "jaw_chin": "الفك والذقن",
}


class FaceMemoryManager:
    """ذاكرة دائمة تحفظ جينات الوجوه المتقنة وأعلى درجات التطابق لتسريع أي وجه مستقبلي"""

    def __init__(self, base_dir: str = "./knowledge_base"):
        self.base_dir = os.path.abspath(base_dir)
        os.makedirs(self.base_dir, exist_ok=True)
        self.file_path = os.path.join(self.base_dir, "face_memory.json")
        self.data = self._load()

    def _load(self) -> dict:
        if os.path.exists(self.file_path):
            try:
                with open(self.file_path, "r", encoding="utf-8") as f:
                    d = json.load(f)
                    if isinstance(d, dict):
                        d.setdefault("mastered_faces", [])
                        d.setdefault("total_attempts", 0)
                        return d
            except Exception:
                pass
        return {"mastered_faces": [], "total_attempts": 0}

    def _save(self):
        with open(self.file_path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def get_stats(self) -> dict:
        faces = self.data.get("mastered_faces", [])
        best = max([float(x.get("score_1000", 0.0)) for x in faces], default=0.0)
        return {
            "faces_count": len(faces),
            "total_attempts": int(self.data.get("total_attempts", 0)),
            "best_score_1000": round(best, 1),
        }

    def increment_attempts(self):
        self.data["total_attempts"] = int(self.data.get("total_attempts", 0)) + 1

    def recall_closest_genome(self, hints: dict) -> dict | None:
        faces = self.data.get("mastered_faces", [])
        if not faces:
            return None
        best_face = max(faces, key=lambda x: float(x.get("score_1000", 0.0)))
        if float(best_face.get("score_1000", 0.0)) < 700:
            return None
        merged = copy.deepcopy(best_face["genome"])
        for k, v in hints.items():
            if k in merged:
                merged[k] = v
        return merged

    def save_mastered_face(self, label: str, genome: dict, score_1000: float, ref_path: str):
        self.data["mastered_faces"].append({
            "label": label or "Internet Face",
            "score_1000": round(float(score_1000), 2),
            "ref_path": ref_path,
            "genome": genome,
            "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        })
        self.data["mastered_faces"] = sorted(
            self.data["mastered_faces"], key=lambda x: float(x["score_1000"]), reverse=True
        )[:30]
        self._save()


class FaceSimilarityEvaluator:
    """
    مقيم بصري وهندسي دقيق يقارن بين صورة الوجه الحقيقية من الإنترنت وريندر بلندر
    ويمنح درجة حقيقية من 0 إلى 1000 + تحديد أضعف منطقة تشريحية + خريطة الفروق الحرارية
    """

    @staticmethod
    def _compute_ssim(gray1: np.ndarray, gray2: np.ndarray) -> float:
        g1 = gray1.astype(np.float64)
        g2 = gray2.astype(np.float64)
        c1 = (0.01 * 255) ** 2
        c2 = (0.03 * 255) ** 2
        mu1 = cv2.GaussianBlur(g1, (11, 11), 1.5)
        mu2 = cv2.GaussianBlur(g2, (11, 11), 1.5)
        mu1_sq = mu1 * mu1
        mu2_sq = mu2 * mu2
        mu1_mu2 = mu1 * mu2
        sigma1_sq = cv2.GaussianBlur(g1 * g1, (11, 11), 1.5) - mu1_sq
        sigma2_sq = cv2.GaussianBlur(g2 * g2, (11, 11), 1.5) - mu2_sq
        sigma12 = cv2.GaussianBlur(g1 * g2, (11, 11), 1.5) - mu1_mu2
        ssim_map = ((2 * mu1_mu2 + c1) * (2 * sigma12 + c2)) / (
            (mu1_sq + mu2_sq + c1) * (sigma1_sq + sigma2_sq + c2) + 1e-8
        )
        return float(np.clip(np.mean(ssim_map), 0.0, 1.0))

    @staticmethod
    def _foreground_mask(bgr: np.ndarray) -> np.ndarray:
        border = np.vstack([bgr[0, :, :], bgr[-1, :, :], bgr[:, 0, :], bgr[:, -1, :]])
        bg_med = np.median(border, axis=0)
        dist = np.linalg.norm(bgr.astype(np.float32) - bg_med.astype(np.float32), axis=2)
        mask = (dist > 22.0).astype(np.uint8)
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
        return mask

    def evaluate(
        self,
        ref_path: str,
        front_render_path: str,
        angle_render_path: str,
        comparison_out_path: str,
        sculpt_mode: str = "realistic",
    ) -> dict:
        ref = cv2.imread(ref_path)
        front = cv2.imread(front_render_path)
        angle = cv2.imread(angle_render_path) if os.path.exists(angle_render_path) else None

        if ref is None or front is None:
            return {"score_1000": 0.0, "weakest_zone": "nose", "zone_scores": {}, "comparison_path": ""}

        sz = 256
        ref_r = cv2.resize(ref, (sz, sz), interpolation=cv2.INTER_AREA)
        front_r = cv2.resize(front, (sz, sz), interpolation=cv2.INTER_AREA)

        # 1) تطابق محيط الرأس والفك والذقن والأذنين (Silhouette IoU)
        m_ref = self._foreground_mask(ref_r)
        m_ren = self._foreground_mask(front_r)
        inter = float(np.sum((m_ref > 0) & (m_ren > 0)))
        union = float(np.sum((m_ref > 0) | (m_ren > 0))) + 1e-5
        iou = inter / union

        # 2) التشابه البنيوي (SSIM) على منطقة الوجه المركزية
        g_ref = cv2.cvtColor(ref_r, cv2.COLOR_BGR2GRAY)
        g_ren = cv2.cvtColor(front_r, cv2.COLOR_BGR2GRAY)
        g_ref_eq = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(g_ref)
        g_ren_eq = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(g_ren)
        ssim_val = self._compute_ssim(g_ref_eq[32:232, 36:220], g_ren_eq[32:232, 36:220])

        # 3) تطابق حواف وظلال النحت (Sobel Gradient Correlation)
        gx1 = cv2.Sobel(g_ref_eq, cv2.CV_32F, 1, 0, ksize=3)
        gy1 = cv2.Sobel(g_ref_eq, cv2.CV_32F, 0, 1, ksize=3)
        mag1 = np.sqrt(gx1 * gx1 + gy1 * gy1)

        gx2 = cv2.Sobel(g_ren_eq, cv2.CV_32F, 1, 0, ksize=3)
        gy2 = cv2.Sobel(g_ren_eq, cv2.CV_32F, 0, 1, ksize=3)
        mag2 = np.sqrt(gx2 * gx2 + gy2 * gy2)

        v1 = mag1[38:228, 42:214].ravel()
        v2 = mag2[38:228, 42:214].ravel()
        edge_corr = float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-6))
        edge_corr = max(0.0, min(1.0, edge_corr))

        # 4) قياس التطابق في المناطق التشريحية الست لتحديد أضعف منطقة للنحت
        zones_roi = {
            "forehead_brows": (30, 100, 62, 194),
            "eyes": (88, 132, 60, 196),
            "nose": (106, 166, 98, 158),
            "cheeks_ears": (105, 185, 24, 232),
            "mouth_lips": (158, 200, 82, 174),
            "jaw_chin": (182, 240, 56, 200),
        }
        zone_scores = {}
        for z_name, (y1, y2, x1, x2) in zones_roi.items():
            z_ssim = self._compute_ssim(g_ref_eq[y1:y2, x1:x2], g_ren_eq[y1:y2, x1:x2])
            zm1 = mag1[y1:y2, x1:x2].ravel()
            zm2 = mag2[y1:y2, x1:x2].ravel()
            z_edge = float(np.dot(zm1, zm2) / (np.linalg.norm(zm1) * np.linalg.norm(zm2) + 1e-6))
            zone_scores[z_name] = round(0.55 * z_ssim + 0.45 * max(0.0, z_edge), 4)

        weakest_zone = min(zone_scores, key=zone_scores.get)
        avg_zone = float(np.mean(list(zone_scores.values())))

        # 5) تطابق ألوان البشرة والملامح (CIELAB)
        lab1 = cv2.cvtColor(ref_r, cv2.COLOR_BGR2LAB).astype(np.float32)
        lab2 = cv2.cvtColor(front_r, cv2.COLOR_BGR2LAB).astype(np.float32)
        center_mask = (m_ref > 0) | (m_ren > 0)
        if np.sum(center_mask) > 100:
            diff_lab = np.mean(np.abs(lab1[center_mask] - lab2[center_mask]))
            color_sim = float(np.clip(1.0 - diff_lab / 65.0, 0.0, 1.0))
        else:
            color_sim = 0.5

        if sculpt_mode == "clay":
            raw_0_1 = 0.30 * iou + 0.30 * ssim_val + 0.25 * edge_corr + 0.15 * avg_zone
        else:
            raw_0_1 = 0.22 * iou + 0.26 * ssim_val + 0.18 * edge_corr + 0.18 * avg_zone + 0.16 * color_sim

        score_1000 = round(float(np.clip(raw_0_1 * 1000.0, 0.0, 1000.0)), 1)

        # بناء لوحة المقارنة الرباعية الحية (المرجع | الأمامي | زاوية 3/4 | خريطة الفروق)
        diff_img = cv2.absdiff(g_ref_eq, g_ren_eq)
        heatmap = cv2.applyColorMap(cv2.normalize(diff_img, None, 0, 255, cv2.NORM_MINMAX), cv2.COLORMAP_INFERNO)
        angle_r = cv2.resize(angle, (sz, sz), interpolation=cv2.INTER_AREA) if angle is not None else front_r.copy()

        panels = [
            (ref_r.copy(), "INTERNET REF"),
            (front_r.copy(), f"SCULPT {score_1000:.1f}/1000"),
            (angle_r, "3/4 3D PROOF"),
            (heatmap, f"FIX: {weakest_zone.upper()}"),
        ]
        labeled = []
        for p_img, title in panels:
            cv2.rectangle(p_img, (0, 0), (sz, 26), (18, 18, 24), -1)
            cv2.putText(p_img, title, (8, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.50, (240, 240, 245), 1, cv2.LINE_AA)
            labeled.append(p_img)

        sep = np.full((sz, 3, 3), 55, dtype=np.uint8)
        combined = np.hstack([labeled[0], sep, labeled[1], sep, labeled[2], sep, labeled[3]])
        cv2.imwrite(comparison_out_path, combined)

        return {
            "score_1000": score_1000,
            "iou": round(iou * 1000, 1),
            "ssim": round(ssim_val * 1000, 1),
            "edge": round(edge_corr * 1000, 1),
            "color": round(color_sim * 1000, 1),
            "weakest_zone": weakest_zone,
            "zone_scores": zone_scores,
            "comparison_path": comparison_out_path,
        }


class FaceSelfTrainingEngine:
    """
    محرك التدريب الذاتي المستمر لنحت الوجوه:
    يحاول بلا حدود (أو حتى عدد يحدده المستخدم) لتقليد الصورة المرجعية
    ويركز في كل جولة على أضعف منطقة تشريحية حتى يصل إلى الهدف (999/1000) أو الإيقاف اليدوي
    """

    def __init__(self, executor: BlenderExecutor):
        self.executor = executor
        self.evaluator = FaceSimilarityEvaluator()
        self.memory = FaceMemoryManager()
        self.stop_requested = False

    def request_stop(self):
        self.stop_requested = True

    def _mutate_genome(self, base_genome: dict, weakest_zone: str, step_scale: float) -> tuple[dict, list[str]]:
        cand = copy.deepcopy(base_genome)
        if random.random() < 0.72 and weakest_zone in ZONE_TO_PARAMS:
            pool = ZONE_TO_PARAMS[weakest_zone]
        else:
            pool = list(FACE_GENOME_BOUNDS.keys())

        k_changes = random.randint(1, min(4, len(pool)))
        chosen = random.sample(pool, k_changes)
        for key in chosen:
            lo, hi, _ = FACE_GENOME_BOUNDS[key]
            span = hi - lo
            delta = random.gauss(0.0, span * step_scale)
            cand[key] = round(float(np.clip(cand[key] + delta, lo, hi)), 4)
        return cand, chosen

    def _run_blender_once(
        self,
        genome: dict,
        ref_pkg: dict,
        sculpt_mode: str,
        out_dir: str,
        render_size: int = 320,
        render_samples: int = 10,
    ) -> tuple[bool, str, dict]:
        cfg_path = os.path.join(out_dir, "current_face_config.json")
        script_path = os.path.join(out_dir, "run_face_sculpt.py")
        out_blend = os.path.join(out_dir, "current_face.blend")
        out_glb = os.path.join(out_dir, "current_face.glb")
        out_front = os.path.join(out_dir, "current_front.png")
        out_angle = os.path.join(out_dir, "current_angle.png")

        cfg = {
            "genome": genome,
            "sculpt_mode": sculpt_mode,
            "ref_image_path": ref_pkg["aligned_path"],
            "depth_image_path": ref_pkg["depth_path"],
            "out_blend": out_blend,
            "out_glb": out_glb,
            "out_front": out_front,
            "out_angle": out_angle,
            "render_size": render_size,
            "render_samples": render_samples,
        }
        write_face_sculpt_script(cfg, cfg_path, script_path)
        ok, output = self.executor.run_script(script_path, log_callback=None)
        return ok, output, {
            "blend": out_blend,
            "glb": out_glb,
            "front": out_front,
            "angle": out_angle,
        }

    def train_face(
        self,
        ref_pkg: dict,
        label: str = "وجه من الإنترنت",
        sculpt_mode: str = "realistic",
        target_score_1000: float = 999.0,
        max_attempts: int = 0,  # 0 = بلا حدود حتى الوصول للهدف أو الإيقاف اليدوي
        log_callback=None,
        preview_callback=None,
    ) -> dict:
        self.stop_requested = False
        out_dir = os.path.abspath("./workspace/face_outputs")
        os.makedirs(out_dir, exist_ok=True)

        best_blend = os.path.join(out_dir, "best_face.blend")
        best_glb = os.path.join(out_dir, "best_face.glb")
        best_preview = os.path.join(out_dir, "best_face_comparison.png")
        live_comp = os.path.join(out_dir, "live_comparison.png")

        recalled = self.memory.recall_closest_genome(ref_pkg["initial_hints"])
        if recalled:
            best_genome = recalled
            if log_callback:
                log_callback(" تم تحميل أقرب جينوم وجه متقن من الذاكرة الدائمة كنقطة انطلاق!")
        else:
            best_genome = get_default_genome(ref_pkg["initial_hints"])

        if sculpt_mode == "clay":
            best_genome["texture_blend"] = 0.0

        best_score = -1.0
        weakest_zone = "nose"
        stagnant_count = 0
        consecutive_errors = 0
        attempt = 0

        if log_callback:
            limit_txt = "بلا حدود (حتى الوصول للهدف أو الإيقاف)" if max_attempts <= 0 else str(max_attempts)
            log_callback(
                f" بدء التدريب الذاتي على نحت الوجه | الهدف: {target_score_1000}/1000 | المحاولات: {limit_txt}"
            )

        while not self.stop_requested:
            attempt += 1
            if max_attempts > 0 and attempt > max_attempts:
                break

            self.memory.increment_attempts()

            if attempt == 1:
                candidate = copy.deepcopy(best_genome)
                mutated_keys = ["initial_sculpt"]
            else:
                base_step = 0.11 if best_score < 760 else (0.065 if best_score < 860 else 0.032)
                if stagnant_count >= 10:
                    base_step = min(0.15, base_step * 1.8)
                candidate, mutated_keys = self._mutate_genome(best_genome, weakest_zone, base_step)

            ok, bl_out, files = self._run_blender_once(
                genome=candidate,
                ref_pkg=ref_pkg,
                sculpt_mode=sculpt_mode,
                out_dir=out_dir,
                render_size=320,
                render_samples=10,
            )
            if not ok:
                consecutive_errors += 1
                tb_idx = bl_out.rfind("Traceback (most recent call last):")
                err_snippet = bl_out[tb_idx:] if tb_idx != -1 else bl_out[-450:]
                if log_callback:
                    log_callback(f" خطأ Blender في المحاولة #{attempt}:\n{err_snippet}")
                if consecutive_errors >= 3:
                    if log_callback:
                        log_callback(" تم إيقاف التكرار تلقائياً بعد 3 أخطاء متتالية في سكربت Blender لفحص السبب أعلاه.")
                    break
                continue

            consecutive_errors = 0

            report = self.evaluator.evaluate(
                ref_path=ref_pkg["aligned_path"],
                front_render_path=files["front"],
                angle_render_path=files["angle"],
                comparison_out_path=live_comp,
                sculpt_mode=sculpt_mode,
            )
            score = report["score_1000"]
            zone_ar = ZONE_AR_NAMES.get(report["weakest_zone"], report["weakest_zone"])

            improved = score > best_score
            if improved:
                gain = score - max(best_score, 0.0)
                best_score = score
                best_genome = candidate
                weakest_zone = report["weakest_zone"]
                stagnant_count = 0

                for src, dst in ((files["blend"], best_blend), (files["glb"], best_glb), (live_comp, best_preview)):
                    if os.path.exists(src):
                        with open(src, "rb") as sf, open(dst, "wb") as df:
                            df.write(sf.read())

                if log_callback:
                    log_callback(
                        f" محاولة #{attempt}: تحسّن جديد! التطابق = {best_score:.1f} / 1000 (+{gain:.1f}) | "
                        f"محيط:{report['iou']:.0f} بنية:{report['ssim']:.0f} حواف:{report['edge']:.0f} | "
                        f"التركيز القادم: {zone_ar}"
                    )
                if preview_callback:
                    preview_callback(best_preview, best_score, attempt, zone_ar)
            else:
                stagnant_count += 1
                if attempt % 5 == 0 and log_callback:
                    log_callback(
                        f" محاولة #{attempt} ({score:.1f}/1000) — لا يزال الأفضل: {best_score:.1f}/1000 | "
                        f"جاري صقل: {ZONE_AR_NAMES.get(weakest_zone, weakest_zone)} ({', '.join(mutated_keys[:3])})"
                    )
                if preview_callback:
                    preview_callback(best_preview if os.path.exists(best_preview) else live_comp, best_score, attempt, zone_ar)

            if best_score >= target_score_1000:
                if log_callback:
                    log_callback(f" إنجاز! وصل النحت إلى الهدف المطلوب ({best_score:.1f} / 1000) في المحاولة #{attempt}!")
                break

        # ريندر نهائي عالي الدقة لأفضل وجه منحوت وحفظه في الذاكرة الدائمة
        if best_score > 0:
            if log_callback:
                log_callback(" جاري إخراج النسخة النهائية عالية الدقة (768x768) وحفظ الوجه في الذاكرة الدائمة...")
            ok_hd, _, hd_files = self._run_blender_once(
                genome=best_genome,
                ref_pkg=ref_pkg,
                sculpt_mode=sculpt_mode,
                out_dir=out_dir,
                render_size=768,
                render_samples=28,
            )
            if ok_hd:
                self.evaluator.evaluate(
                    ref_path=ref_pkg["aligned_path"],
                    front_render_path=hd_files["front"],
                    angle_render_path=hd_files["angle"],
                    comparison_out_path=best_preview,
                    sculpt_mode=sculpt_mode,
                )
                for src, dst in ((hd_files["blend"], best_blend), (hd_files["glb"], best_glb)):
                    if os.path.exists(src):
                        with open(src, "rb") as sf, open(dst, "wb") as df:
                            df.write(sf.read())

            self.memory.save_mastered_face(label, best_genome, best_score, ref_pkg["aligned_path"])

        return {
            "success": best_score > 0,
            "best_score_1000": best_score,
            "attempts": attempt,
            "blend_path": best_blend,
            "glb_path": best_glb,
            "preview_path": best_preview,
        }
