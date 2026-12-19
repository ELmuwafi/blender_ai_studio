import os
import time
import random
import httpx
import cv2
import numpy as np

from vision_3d.mesh_pipeline import Vision3DPipeline


class FaceReferenceFetcher:
    """يجلب صور وجوه حقيقية من الإنترنت، يكتشف الوجه ويحاذيه، ويستخلص النسب الأولية للنحت"""

    AR_TO_EN_HINTS = {
        "رجل": "man portrait front face",
        "شاب": "young man portrait face",
        "امرأة": "woman portrait front face",
        "امراة": "woman portrait front face",
        "فتاة": "young woman portrait face",
        "عجوز": "elderly person portrait face",
        "طفل": "child portrait face",
        "عربي": "arab portrait face",
        "ملتحي": "bearded man portrait face",
        "وجه": "human face portrait headshot",
    }

    def __init__(self, output_dir: str = "./workspace/face_refs"):
        self.output_dir = os.path.abspath(output_dir)
        os.makedirs(self.output_dir, exist_ok=True)
        self.vision = Vision3DPipeline()

        # فحص سلامة تثبيت مكتبة OpenCV قبل الاستخدام
        if not hasattr(cv2, "imread") or not hasattr(cv2, "cvtColor"):
            raise RuntimeError(
                "تثبيت مكتبة OpenCV (cv2) تالف أو متعارض في بيئة بايثون!\n"
                "لإصلاحه فوراً، نفّذ الأمرين التاليين في الطرفية (Terminal):\n"
                "pip uninstall -y opencv-python opencv-python-headless opencv-contrib-python opencv-contrib-python-headless\n"
                "pip install opencv-python --no-cache-dir"
            )

        self.face_cascade = self._safe_load_cascade("haarcascade_frontalface_default.xml")
        self.eye_cascade = self._safe_load_cascade("haarcascade_eye.xml")

    @staticmethod
    def _safe_load_cascade(xml_name: str):
        """تحميل مصنف Haar بأمان مع التغاضي عن غياب CascadeClassifier أو ملفات XML"""
        try:
            if hasattr(cv2, "CascadeClassifier") and hasattr(cv2, "data"):
                xml_path = os.path.join(cv2.data.haarcascades, xml_name)
                if os.path.exists(xml_path):
                    clf = cv2.CascadeClassifier(xml_path)
                    if not clf.empty():
                        return clf
        except Exception:
            pass
        return None

    def _detect_face_box(self, img: np.ndarray) -> tuple[int, int, int, int] | None:
        """اكتشاف مربع الوجه عبر Haar Cascade أو عبر بديل تحليل البشرة (YCrCb) تلقائياً"""
        h, w = img.shape[:2]
        min_dim = max(60, int(min(h, w) * 0.18))

        if self.face_cascade is not None:
            try:
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                faces = self.face_cascade.detectMultiScale(gray, 1.1, 4, minSize=(min_dim, min_dim))
                if len(faces) > 0:
                    fx, fy, fw, fh = max(faces, key=lambda r: r[2] * r[3])
                    return int(fx), int(fy), int(fw), int(fh)
            except Exception:
                pass

        # بديل ذكي لا يعتمد على CascadeClassifier: تحديد منطقة الوجه من لون البشرة في الثلثين العلويين
        try:
            ycrcb = cv2.cvtColor(img, cv2.COLOR_BGR2YCrCb)
            skin_mask = cv2.inRange(ycrcb, np.array([0, 133, 77]), np.array([255, 173, 127]))
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))
            skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_OPEN, kernel)
            skin_mask = cv2.morphologyEx(skin_mask, cv2.MORPH_CLOSE, kernel)
            contours, _ = cv2.findContours(skin_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            if contours:
                largest = max(contours, key=cv2.contourArea)
                if cv2.contourArea(largest) > (h * w * 0.04):
                    fx, fy, fw, fh = cv2.boundingRect(largest)
                    # اقتصار الارتفاع على الرأس إذا شمل الكشف الرقبة والصدر
                    fh = min(fh, int(fw * 1.35))
                    return int(fx), int(fy), int(fw), int(fh)
        except Exception:
            pass

        return None

    def _translate_query(self, query_ar: str) -> str:
        q = query_ar.strip()
        if not q:
            return "studio headshot portrait face"
        if all(ord(c) < 128 for c in q):
            return q
        en_parts = []
        for ar_key, en_val in self.AR_TO_EN_HINTS.items():
            if ar_key in q:
                en_parts.append(en_val)
        return " ".join(en_parts) if en_parts else "human face studio portrait headshot"

    def _download_from_thispersondoesnotexist(self, save_path: str) -> bool:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Cache-Control": "no-cache",
        }
        try:
            with httpx.Client(timeout=15.0, follow_redirects=True) as client:
                resp = client.get(
                    f"https://thispersondoesnotexist.com/?t={int(time.time() * 1000)}",
                    headers=headers,
                )
                if resp.status_code == 200 and len(resp.content) > 15000:
                    with open(save_path, "wb") as f:
                        f.write(resp.content)
                    return True
        except Exception:
            pass
        return False

    def _download_from_wikimedia(self, query_en: str, save_path: str) -> bool:
        headers = {"User-Agent": "BlenderAIFaceStudio/1.0 (Educational 3D Sculpting Project)"}
        api_url = "https://commons.wikimedia.org/w/api.php"
        params = {
            "action": "query",
            "generator": "search",
            "gsrsearch": f"filetype:bitmap {query_en}",
            "gsrnamespace": 6,
            "gsrlimit": 12,
            "prop": "imageinfo",
            "iiprop": "url|mime|size",
            "iiurlwidth": 640,
            "format": "json",
        }
        try:
            with httpx.Client(timeout=15.0, follow_redirects=True) as client:
                resp = client.get(api_url, params=params, headers=headers)
                data = resp.json()
                pages = list(data.get("query", {}).get("pages", {}).values())
                random.shuffle(pages)
                for page in pages:
                    info_list = page.get("imageinfo", [])
                    if not info_list:
                        continue
                    info = info_list[0]
                    mime = info.get("mime", "")
                    if mime not in ("image/jpeg", "image/png"):
                        continue
                    img_url = info.get("thumburl") or info.get("url")
                    if not img_url:
                        continue
                    img_resp = client.get(img_url, headers=headers)
                    if img_resp.status_code == 200 and len(img_resp.content) > 12000:
                        arr = np.frombuffer(img_resp.content, dtype=np.uint8)
                        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
                        if img is None:
                            continue
                        if self._detect_face_box(img) is not None:
                            cv2.imwrite(save_path, img)
                            return True
        except Exception:
            pass
        return False

    def fetch_internet_face(self, query_ar: str = "", log_callback=None) -> str:
        """جلب صورة وجه أمامي واضح من الإنترنت"""
        ts = int(time.time())
        raw_path = os.path.join(self.output_dir, f"internet_raw_{ts}.jpg")
        q_en = self._translate_query(query_ar)

        if query_ar.strip() and "عشوائي" not in query_ar:
            if log_callback:
                log_callback(f"🌐 جاري البحث في الإنترنت (Wikimedia) عن صورة وجه: {query_ar} ...")
            if self._download_from_wikimedia(q_en, raw_path):
                if log_callback:
                    log_callback("✅ تم جلب صورة وجه أمامي واضحة من الإنترنت!")
                return raw_path

        if log_callback:
            log_callback("🌐 جاري جلب صورة وجه بشري واقعي عالي الدقة من الإنترنت...")
        if self._download_from_thispersondoesnotexist(raw_path):
            if log_callback:
                log_callback("✅ تم جلب صورة وجه بشري واقعي مثالية للتقليد والنحت!")
            return raw_path

        if self._download_from_wikimedia("studio headshot portrait", raw_path):
            return raw_path

        raise ConnectionError("تعذر جلب صورة من الإنترنت. تحقق من الاتصال أو اختر صورة وجه من جهازك.")

    def prepare_reference_package(self, raw_image_path: str, log_callback=None) -> dict:
        """
        تحضير حزمة المرجع الكاملة:
        1) قص ومحاذاة الرأس والوجه على مقاس 512x512
        2) عزل الخلفية
        3) استخراج خريطة العمق السطحي (Depth Relief)
        4) قياس النسب الأولية ولون البشرة والعينين والشفاه لتهيئة جينات النحت
        """
        img = cv2.imread(raw_image_path)
        if img is None:
            raise FileNotFoundError(f"تعذر فتح الصورة المرجعية: {raw_image_path}")

        h, w = img.shape[:2]
        face_box = self._detect_face_box(img)

        if face_box is not None:
            fx, fy, fw, fh = face_box
            cx = fx + fw * 0.5
            cy = fy + fh * 0.46
            crop_size = int(max(fw, fh) * 1.72)
        else:
            cx, cy = w * 0.5, h * 0.46
            crop_size = int(min(w, h) * 0.92)

        x1 = int(cx - crop_size * 0.5)
        y1 = int(cy - crop_size * 0.5)
        x2 = x1 + crop_size
        y2 = y1 + crop_size

        pad_l = max(0, -x1)
        pad_t = max(0, -y1)
        pad_r = max(0, x2 - w)
        pad_b = max(0, y2 - h)

        padded = cv2.copyMakeBorder(img, pad_t, pad_b, pad_l, pad_r, cv2.BORDER_REPLICATE)
        crop = padded[y1 + pad_t : y2 + pad_t, x1 + pad_l : x2 + pad_l]
        aligned_512 = cv2.resize(crop, (512, 512), interpolation=cv2.INTER_AREA)

        aligned_path = os.path.join(self.output_dir, "ref_aligned.png")
        nobg_path = os.path.join(self.output_dir, "ref_nobg.png")
        depth_path = os.path.join(self.output_dir, "ref_depth.png")
        cv2.imwrite(aligned_path, aligned_512)

        if log_callback:
            log_callback("✂️ جاري عزل الخلفية وتحليل ملامح الوجه والألوان والنسب...")

        try:
            self.vision.remove_background(aligned_path, nobg_path)
            rgba = cv2.imread(nobg_path, cv2.IMREAD_UNCHANGED)
            if rgba is not None and rgba.ndim == 3 and rgba.shape[2] == 4:
                alpha = rgba[:, :, 3:4].astype(np.float32) / 255.0
                bg_col = np.full_like(aligned_512, (28, 25, 22), dtype=np.float32)
                composited = (rgba[:, :, :3].astype(np.float32) * alpha + bg_col * (1.0 - alpha)).astype(np.uint8)
                cv2.imwrite(aligned_path, composited)
                aligned_512 = composited
        except Exception:
            pass

        # استخراج خريطة العمق/التضاريس الملساء لتوجيه النحت الدقيق
        gray_512 = cv2.cvtColor(aligned_512, cv2.COLOR_BGR2GRAY).astype(np.float32) / 255.0
        smooth_luma = cv2.bilateralFilter(gray_512, 15, 0.15, 25)
        yy, xx = np.mgrid[0:512, 0:512]
        radial = np.exp(-0.5 * (((xx - 256.0) / 135.0) ** 2 + ((yy - 256.0) / 165.0) ** 2))
        depth_map = np.clip(0.55 * smooth_luma + 0.45 * radial, 0.0, 1.0)
        depth_map = cv2.GaussianBlur(depth_map, (15, 15), 0)
        cv2.imwrite(depth_path, (depth_map * 255).astype(np.uint8))

        # استخلاص لون البشرة والشفاه والعينين الأولي
        rgb = cv2.cvtColor(aligned_512, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
        cheek_l = rgb[250:295, 170:215]
        cheek_r = rgb[250:295, 297:342]
        forehead = rgb[150:190, 220:292]
        skin_rgb = np.median(np.vstack([cheek_l.reshape(-1, 3), cheek_r.reshape(-1, 3), forehead.reshape(-1, 3)]), axis=0)

        lip_patch = rgb[325:355, 225:287].reshape(-1, 3)
        lip_rgb = np.median(lip_patch, axis=0)

        brow_patch = rgb[195:218, 190:235].reshape(-1, 3)
        brow_rgb = np.percentile(brow_patch, 25, axis=0)

        hair_patch = rgb[45:105, 190:322].reshape(-1, 3)
        hair_rgb = np.median(hair_patch, axis=0)

        # استنتاج نسبة عرض الوجه الأولية من منطقة القناع
        mask_gray = cv2.cvtColor(aligned_512, cv2.COLOR_BGR2GRAY)
        fg = mask_gray > 38
        cols = np.where(fg.any(axis=0))[0]
        rows = np.where(fg.any(axis=1))[0]
        est_width_ratio = 1.0
        if len(cols) > 40 and len(rows) > 40:
            fg_w = cols[-1] - cols[0]
            fg_h = rows[-1] - rows[0]
            est_width_ratio = float(np.clip((fg_w / max(fg_h, 1.0)) / 0.78, 0.85, 1.18))

        initial_hints = {
            "head_width": round(est_width_ratio, 3),
            "skin_r": round(float(np.clip(skin_rgb[0], 0.15, 0.95)), 3),
            "skin_g": round(float(np.clip(skin_rgb[1], 0.10, 0.85)), 3),
            "skin_b": round(float(np.clip(skin_rgb[2], 0.08, 0.78)), 3),
            "lip_r": round(float(np.clip(lip_rgb[0], 0.25, 0.90)), 3),
            "lip_g": round(float(np.clip(lip_rgb[1], 0.12, 0.65)), 3),
            "lip_b": round(float(np.clip(lip_rgb[2], 0.12, 0.65)), 3),
            "brow_r": round(float(np.clip(brow_rgb[0], 0.03, 0.55)), 3),
            "brow_g": round(float(np.clip(brow_rgb[1], 0.02, 0.45)), 3),
            "brow_b": round(float(np.clip(brow_rgb[2], 0.02, 0.40)), 3),
            "hair_r": round(float(np.clip(hair_rgb[0], 0.03, 0.70)), 3),
            "hair_g": round(float(np.clip(hair_rgb[1], 0.02, 0.60)), 3),
            "hair_b": round(float(np.clip(hair_rgb[2], 0.02, 0.55)), 3),
        }

        return {
            "raw_path": raw_image_path,
            "aligned_path": aligned_path,
            "nobg_path": nobg_path if os.path.exists(nobg_path) else aligned_path,
            "depth_path": depth_path,
            "initial_hints": initial_hints,
        }
        