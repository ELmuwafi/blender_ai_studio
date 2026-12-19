import ast
import os
import re
import json
import time
import httpx
from bs4 import BeautifulSoup
from urllib.parse import quote_plus
from youtube_transcript_api import YouTubeTranscriptApi

from llama_index.core import (
    VectorStoreIndex,
    Document,
    StorageContext,
    Settings,
    load_index_from_storage,
)
from langchain_core.prompts import ChatPromptTemplate


STUDIO_TOOLKIT_API = """
AVAILABLE FUNCTIONS (imported via `from studio_toolkit import *`):
- clear_scene()
- setup_studio(bg_color=(0.04, 0.045, 0.065), add_pedestal=True)
- make_material(name, color=(r,g,b,1), metallic=0.0, roughness=0.45, subsurface=0.0, coat=0.0, emission=None, emission_strength=0.0, bump_strength=0.04)
- create_pivot(name, loc=(x, y, z), parent=None) -> returns single Blender Object
- sculpt_limb(name, start=(x1,y1,z1), end=(x2,y2,z2), r_start=0.08, r_mid=0.095, r_end=0.06, steps=8, material=None, parent=None)
  * BEST for continuous connected arms, forearms, thighs, calves, neck, tails (ZERO floating gaps!)
- create_organic_part(name, blobs, material=None, resolution=0.03, smooth_iters=5, parent=None)
  * Each blob dict: {"loc": (x,y,z), "scale": (sx,sy,sz), "rot": (rx,ry,rz), "type": "ELLIPSOID"|"BALL"}
- add_part(name, shape="sphere"|"cube"|"cylinder"|"cone"|"torus"|"plane", loc=(x,y,z), rot_deg=(rx,ry,rz), scale=(sx,sy,sz), material=None, smooth=True, bevel=0.0, subdiv=0, parent=None)
- animate_rotation(obj, {frame_int: (rx_deg, ry_deg, rz_deg), ...})
- animate_location(obj, {frame_int: (x, y, z), ...})

PROPORTION & CONNECTION RULES (CRITICAL FOR HIGH VISUAL SCORES):
1. Characters stand on Z=0 facing -Y (front camera looks from -Y toward +Y). Total height ~1.82m:
   - Feet/Boots: Z=0.0 to 0.12 | Calves: Z=0.12 to 0.50 | Thighs: Z=0.50 to 0.94
   - Pelvis/Shorts: Z=0.88 to 1.08 | Abs/Waist: Z=1.08 to 1.28 | Chest/Lats: Z=1.28 to 1.52
   - Neck: Z=1.52 to 1.62 | Head: Z=1.62 to 1.84 (eyes at Y=-0.105, Z=1.73, X=+-0.04)
   - Shoulders at X=+-0.26, Z=1.46 -> Upper arms to elbows -> Forearms to wrists -> Fists.
2. ALWAYS connect every limb endpoint to the exact joint coordinate (use `sculpt_limb` so joints overlap cleanly with ZERO gaps).
3. ALWAYS mirror left/right symmetrically (+X and -X).
4. NEVER pass a list to `parent=`. NEVER use `bpy.ops.armature` or `edit_bones` or `POSE` mode.
5. Keep all comments in short English and keep total script length concise (75 to 145 lines).
"""


def _normalize_arabic(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[أإآ]", "ا", text)
    text = re.sub(r"ة", "ه", text)
    text = re.sub(r"ى", "ي", text)
    text = re.sub(r"[\u064b-\u0652]", "", text)
    text = re.sub(r"[^\w\s\u0600-\u06FF]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def _tokenize(text: str) -> set[str]:
    stop_words = {
        "اريد", "اصنع", "اعمل", "صمم", "لي", "في", "من", "علي", "على", "مع", "و", "ثم",
        "the", "and", "for", "with", "blender", "python", "bpy", "script", "error",
    }
    words = _normalize_arabic(text).split()
    return {w for w in words if len(w) > 1 and w not in stop_words}


class KnowledgeMemoryManager:
    """ذاكرة دائمة تحفظ المهارات وحلول الأخطاء والدروس الفنية وأفضل التصاميم الذهبية حسب الدرجة"""

    def __init__(self, base_dir: str = "./knowledge_base"):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)
        self.memory_file = os.path.join(self.base_dir, "memory_store.json")
        self.data = self._load()

    def _load(self) -> dict:
        if os.path.exists(self.memory_file):
            try:
                with open(self.memory_file, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    if isinstance(loaded, dict):
                        loaded.setdefault("skills", [])
                        loaded.setdefault("error_fixes", [])
                        loaded.setdefault("successful_scripts", [])
                        loaded.setdefault("art_lessons", [])
                        return loaded
            except Exception:
                pass
        return {"skills": [], "error_fixes": [], "successful_scripts": [], "art_lessons": []}

    def _save(self):
        with open(self.memory_file, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=2)

    def get_stats(self) -> dict:
        scripts = self.data.get("successful_scripts", [])
        best_score = max([float(s.get("score", 0.0)) for s in scripts], default=0.0)
        return {
            "skills": len(self.data.get("skills", [])),
            "error_fixes": len(self.data.get("error_fixes", [])),
            "scripts": len(scripts),
            "art_lessons": len(self.data.get("art_lessons", [])),
            "best_score": best_score,
        }

    def _similarity(self, query_tokens: set[str], target_tokens: set[str]) -> float:
        if not query_tokens or not target_tokens:
            return 0.0
        inter = query_tokens.intersection(target_tokens)
        return len(inter) / max(len(query_tokens), 1)

    def recall_skill(self, topic: str, threshold: float = 0.5) -> str | None:
        q_norm = _normalize_arabic(topic)
        q_tokens = _tokenize(topic)
        best_score = 0.0
        best_content = None
        for item in self.data["skills"]:
            if item.get("topic_norm") == q_norm:
                return item.get("content", "")
            score = self._similarity(q_tokens, set(item.get("tokens", [])))
            if score > best_score:
                best_score = score
                best_content = item.get("content", "")
        return best_content if best_score >= threshold and best_content else None

    def save_skill(self, topic: str, content: str, source: str = "web"):
        q_norm = _normalize_arabic(topic)
        for item in self.data["skills"]:
            if item.get("topic_norm") == q_norm:
                item["content"] = content[:4000]
                item["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
                self._save()
                return
        self.data["skills"].append({
            "topic": topic,
            "topic_norm": q_norm,
            "tokens": list(_tokenize(topic)),
            "source": source,
            "content": content[:4000],
            "updated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        })
        self._save()

    def recall_error_fix(self, error_sig: str) -> str | None:
        e_norm = _normalize_arabic(error_sig)
        e_tokens = _tokenize(error_sig)
        for item in self.data["error_fixes"]:
            if item.get("error_norm") == e_norm:
                return item.get("solution", "")
            if self._similarity(e_tokens, set(item.get("tokens", []))) >= 0.65:
                return item.get("solution", "")
        return None

    def save_error_fix(self, error_sig: str, solution: str):
        e_norm = _normalize_arabic(error_sig)
        for item in self.data["error_fixes"]:
            if item.get("error_norm") == e_norm:
                return
        self.data["error_fixes"].append({
            "error": error_sig[:200],
            "error_norm": e_norm,
            "tokens": list(_tokenize(error_sig)),
            "solution": solution[:2500],
            "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        })
        self._save()

    def save_art_lesson(self, topic: str, lesson: str):
        """حفظ درس فني مكتسب من التدريب الذاتي لتطبيقه في كل المشاريع القادمة"""
        clean = lesson.strip()
        if not clean or len(clean) < 12:
            return
        for item in self.data["art_lessons"]:
            if item.get("lesson", "").lower() == clean.lower():
                return
        self.data["art_lessons"].append({
            "topic": topic,
            "tokens": list(_tokenize(topic)),
            "lesson": clean[:400],
            "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        })
        # الاحتفاظ بأحدث وأقوى 40 درساً فنياً
        self.data["art_lessons"] = self.data["art_lessons"][-40:]
        self._save()

    def recall_art_lessons(self, prompt_ar: str, limit: int = 6) -> list[str]:
        q_tokens = _tokenize(prompt_ar)
        scored = []
        for item in self.data.get("art_lessons", []):
            sim = self._similarity(q_tokens, set(item.get("tokens", [])))
            scored.append((sim, item.get("lesson", "")))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [txt for _, txt in scored[:limit] if txt]

    def recall_similar_script(self, prompt_ar: str, threshold: float = 0.45) -> str | None:
        q_tokens = _tokenize(prompt_ar)
        best_rank = 0.0
        best_item = None
        for item in self.data["successful_scripts"]:
            sim = self._similarity(q_tokens, set(item.get("tokens", [])))
            if sim >= threshold:
                score_bonus = float(item.get("score", 5.0)) / 10.0
                rank = sim * 0.6 + score_bonus * 0.4
                if rank > best_rank:
                    best_rank = rank
                    best_item = item
        if best_item:
            return (
                f"Golden Blueprint (Score {best_item.get('score', 0)}/10) for '{best_item['prompt']}':\n"
                f"{best_item['code'][:2600]}"
            )
        return None

    def save_successful_script(self, prompt_ar: str, code: str, score: float = 6.0):
        """لا يستبدل التصميم الذهبي القديم إلا إذا حقق التصميم الجديد درجة أعلى أو مساوية"""
        p_norm = _normalize_arabic(prompt_ar)
        for item in self.data["successful_scripts"]:
            if item.get("prompt_norm") == p_norm:
                if float(score) >= float(item.get("score", 0.0)):
                    item["code"] = code
                    item["score"] = round(float(score), 2)
                    item["saved_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
                    self._save()
                return
        self.data["successful_scripts"].append({
            "prompt": prompt_ar,
            "prompt_norm": p_norm,
            "tokens": list(_tokenize(prompt_ar)),
            "code": code,
            "score": round(float(score), 2),
            "saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        })
        self._save()


class SelfLearningBlenderAgent:
    def __init__(
        self,
        provider: str = "ollama",
        api_key: str = "",
        model_name: str = "",
        storage_dir: str = "./knowledge_base",
    ):
        self.provider = provider.lower().strip()
        self.api_key = api_key.strip()
        self.model_name = model_name.strip()
        self.memory = KnowledgeMemoryManager(base_dir=storage_dir)
        self.vector_dir = os.path.join(storage_dir, "vector_" + self.provider)
        os.makedirs(self.vector_dir, exist_ok=True)

        self.use_vector_index = True
        self.llm = self._init_llm_and_llamaindex(self.model_name)
        self.index = self._load_or_create_index() if self.use_vector_index else None

    def _check_ollama_ready(self, chosen_model: str):
        try:
            resp = httpx.get("http://127.0.0.1:11434/api/tags", timeout=3.0)
            resp.raise_for_status()
            models_data = resp.json().get("models", [])
            installed_models = [m.get("name", "") for m in models_data]
        except Exception as e:
            raise ConnectionError(
                "تعذر الاتصال بخادم Ollama المحلي (المنفذ 11434 مغلق).\n"
                f"شغّل Ollama وتأكد من تحميل النموذج: ollama pull {chosen_model}"
            ) from e

        if installed_models and not any(
            m == chosen_model or m.startswith(f"{chosen_model}:") for m in installed_models
        ):
            available_str = "، ".join(installed_models)
            raise ValueError(
                f"النموذج '{chosen_model}' غير محمّل في Ollama.\n"
                f"نفّذ: ollama pull {chosen_model} أو اختر من المثبتة: {available_str}"
            )
        elif not installed_models:
            raise ValueError(f"لا يوجد أي نموذج محمّل في Ollama. نفّذ: ollama pull {chosen_model}")

    def _init_llm_and_llamaindex(self, model_name: str):
        if self.provider == "openai":
            key = self.api_key or os.environ.get("OPENAI_API_KEY", "")
            if not key:
                raise ValueError("مفتاح OpenAI API غير موجود!")
            os.environ["OPENAI_API_KEY"] = key
            from langchain_openai import ChatOpenAI

            chosen_model = model_name or "gpt-4o"
            self.model_name = chosen_model
            return ChatOpenAI(model=chosen_model, temperature=0.2, api_key=key)

        elif self.provider == "gemini":
            key = self.api_key or os.environ.get("GOOGLE_API_KEY", "")
            if not key:
                raise ValueError("مفتاح Google Gemini API غير موجود!")
            os.environ["GOOGLE_API_KEY"] = key
            try:
                from langchain_google_genai import ChatGoogleGenerativeAI
            except ImportError as e:
                raise ImportError("ثبّت المكتبة أولاً: pip install langchain-google-genai") from e

            chosen_model = model_name or "gemini-2.5-flash"
            self.model_name = chosen_model
            try:
                from llama_index.llms.google_genai import GoogleGenAI
                from llama_index.embeddings.google_genai import GoogleGenAIEmbedding

                Settings.llm = GoogleGenAI(model=chosen_model, api_key=key)
                Settings.embed_model = GoogleGenAIEmbedding(model_name="text-embedding-004", api_key=key)
            except ImportError:
                self.use_vector_index = False

            return ChatGoogleGenerativeAI(model=chosen_model, temperature=0.2, google_api_key=key)

        elif self.provider == "ollama":
            try:
                from langchain_ollama import ChatOllama
            except ImportError as e:
                raise ImportError("ثبّت المكتبة أولاً: pip install langchain-ollama") from e

            chosen_model = model_name or "qwen2.5-coder:7b"
            self.model_name = chosen_model
            self._check_ollama_ready(chosen_model)

            try:
                from llama_index.llms.ollama import Ollama
                from llama_index.embeddings.ollama import OllamaEmbedding

                Settings.llm = Ollama(model=chosen_model, request_timeout=180.0)
                Settings.embed_model = OllamaEmbedding(model_name=chosen_model)
            except ImportError:
                self.use_vector_index = False

            return ChatOllama(model=chosen_model, temperature=0.18, num_ctx=8192, num_predict=4096)

        else:
            raise ValueError(f"مزود الذكاء الاصطناعي غير مدعوم: {self.provider}")

    def _load_or_create_index(self) -> VectorStoreIndex | None:
        try:
            if os.path.exists(os.path.join(self.vector_dir, "docstore.json")):
                storage_context = StorageContext.from_defaults(persist_dir=self.vector_dir)
                return load_index_from_storage(storage_context)
            initial_doc = Document(text=STUDIO_TOOLKIT_API)
            index = VectorStoreIndex.from_documents([initial_doc])
            index.storage_context.persist(persist_dir=self.vector_dir)
            return index
        except Exception:
            self.use_vector_index = False
            return None

    def _index_vector_text(self, text: str):
        if self.use_vector_index and self.index is not None:
            try:
                self.index.insert(Document(text=text[:3500]))
                self.index.storage_context.persist(persist_dir=self.vector_dir)
            except Exception:
                pass

    def remember_successful_script(self, prompt_ar: str, code: str, score: float = 6.5, fixed_error: str = ""):
        self.memory.save_successful_script(prompt_ar, code, score=score)
        if fixed_error:
            err_sig = self._extract_error_signature(fixed_error)
            self.memory.save_error_fix(err_sig, f"Solved cleanly:\n{code[:1500]}")
        self._index_vector_text(f"Proven Script (Score {score}/10) for {prompt_ar}:\n{code[:2500]}")

    def _extract_error_signature(self, raw_error: str) -> str:
        py_errors = (
            "TypeError:", "AttributeError:", "NameError:", "ValueError:",
            "KeyError:", "IndexError:", "RuntimeError:", "SyntaxError:",
            "ImportError:", "ModuleNotFoundError:",
        )
        lines = [ln.strip() for ln in raw_error.splitlines() if ln.strip()]
        for ln in reversed(lines):
            if ln.startswith("Error: script failed"):
                continue
            if any(err in ln for err in py_errors):
                return ln[:140]
        return "blender 4 python bpy error"

    def learn_new_skill(self, topic: str, is_error: bool = False, log_callback=None) -> str:
        clean_topic = self._extract_error_signature(topic) if is_error else topic.strip()

        if is_error:
            cached_fix = self.memory.recall_error_fix(clean_topic)
            if cached_fix:
                if log_callback:
                    log_callback(f" استرجاع حل الخطأ من الذاكرة الدائمة (بدون بحث جديد): {clean_topic[:70]}")
                return cached_fix
        else:
            cached_skill = self.memory.recall_skill(clean_topic)
            if cached_skill:
                if log_callback:
                    log_callback(" استرجاع المعرفة المحفوظة مسبقاً من الذاكرة الدائمة (لا حاجة للبحث مجدداً)!")
                return cached_skill

        if log_callback:
            log_callback(f" جاري البحث والتعلم من الإنترنت لمرة واحدة: {clean_topic[:80]}...")

        learned_texts = []
        search_query = f"blender 3d modeling proportions sculpting {clean_topic[:85]}" if not is_error else f"blender 4 python {clean_topic[:90]}"
        search_url = f"https://html.duckduckgo.com/html/?q={quote_plus(search_query)}"

        try:
            headers = {"User-Agent": "Mozilla/5.0"}
            with httpx.Client(timeout=10.0, follow_redirects=True) as client:
                resp = client.get(search_url, headers=headers)
                soup = BeautifulSoup(resp.text, "html.parser")
                links = [a["href"] for a in soup.select(".result__a")[:3]]

                for link in links:
                    try:
                        if "youtube.com/watch?v=" in link:
                            vid = link.split("v=")[1].split("&")[0]
                            transcript = YouTubeTranscriptApi.get_transcript(vid, languages=["ar", "en"])
                            yt_text = " ".join([t["text"] for t in transcript])[:1800]
                            if yt_text:
                                learned_texts.append(f"YouTube Tutorial ({vid}):\n{yt_text}")
                            continue
                        page = client.get(link, headers=headers)
                        page_soup = BeautifulSoup(page.text, "html.parser")
                        code_blocks = [c.get_text() for c in page_soup.find_all(["code", "pre"])[:3]]
                        paragraphs = [p.get_text() for p in page_soup.find_all("p")[:5]]
                        content = "\n".join(paragraphs + code_blocks)
                        if len(content) > 120:
                            learned_texts.append(f"Source: {link}\n{content[:1500]}")
                    except Exception:
                        continue
        except Exception as e:
            if log_callback:
                log_callback(f" تنبيه أثناء البحث في الويب: {e}")

        combined = "\n\n---\n\n".join(learned_texts) if learned_texts else f"Use studio_toolkit anatomical proportions for: {clean_topic}"

        if is_error:
            self.memory.save_error_fix(clean_topic, combined)
        else:
            self.memory.save_skill(clean_topic, combined, source="web+youtube")
        self._index_vector_text(f"Topic: {clean_topic}\n{combined}")

        if log_callback:
            log_callback("💾 تم حفظ المعرفة الجديدة في الذاكرة الدائمة!")
        return combined

    def _extract_clean_python(self, raw_text: str) -> str:
        text = raw_text.strip()
        match = re.search(r"```(?:python|py)?\s*\n(.*?)```", text, re.DOTALL | re.IGNORECASE)
        if match:
            code = match.group(1).strip()
        else:
            code = re.sub(r"^```(?:python|py)?\s*\n?", "", text, flags=re.IGNORECASE)
            code = re.sub(r"\n?```\s*$", "", code)
            lines = code.splitlines()
            start_idx = 0
            for i, ln in enumerate(lines):
                if ln.strip().startswith(("import ", "from ", "#")):
                    start_idx = i
                    break
            code = "\n".join(lines[start_idx:]).strip()

        cleaned_lines = [ln for ln in code.splitlines() if not ln.strip().startswith("```")]
        return "\n".join(cleaned_lines).strip()

    def _sanitize_common_bpy_bugs(self, code: str) -> str:
        code = code.replace("'BLENDER_EEVEE'", "'BLENDER_EEVEE_NEXT'")
        code = code.replace('"BLENDER_EEVEE"', '"BLENDER_EEVEE_NEXT"')
        code = re.sub(r"^.*use_auto_smooth.*$", "# removed deprecated use_auto_smooth", code, flags=re.MULTILINE)
        return code

    def _validate_python_syntax(self, code: str) -> tuple[bool, str]:
        try:
            ast.parse(code)
            return True, ""
        except SyntaxError as e:
            return False, f"SyntaxError at line {e.lineno}: {e.msg}"

    def generate_blender_script(
        self,
        user_prompt_ar: str,
        blender_version: str = "4.4",
        quality_mode: str = "high",
        mesh_path: str = "",
        previous_code: str = "",
        previous_error: str = "",
        visual_critique: str = "",
        log_callback=None,
    ) -> str:
        """توليد أو ترقية سكربت بلندر بالاعتماد على الذاكرة + الدروس الفنية + نقد الناقد البصري"""
        memory_chunks = []

        art_lessons = self.memory.recall_art_lessons(user_prompt_ar, limit=5)
        if art_lessons:
            memory_chunks.append("Mastered Artistic Lessons:\n- " + "\n- ".join(art_lessons))

        proven_script = self.memory.recall_similar_script(user_prompt_ar)
        if proven_script and not previous_code:
            if log_callback:
                log_callback("⚡ تم استرجاع أفضل تصميم ذهبي سابق من الذاكرة للبناء عليه!")
            memory_chunks.append(proven_script)
        elif not previous_error and not visual_critique:
            skill_text = self.learn_new_skill(user_prompt_ar, is_error=False, log_callback=log_callback)
            memory_chunks.append(skill_text[:1000])

        clean_error_msg = ""
        if previous_error:
            clean_error_msg = self._extract_error_signature(previous_error)
            if "SyntaxError" not in clean_error_msg:
                err_knowledge = self.learn_new_skill(previous_error, is_error=True, log_callback=log_callback)
                memory_chunks.append(f"Fix Reference:\n{err_knowledge[:600]}")

        context_text = "\n\n".join(memory_chunks)[:2400]

        prompt = ChatPromptTemplate.from_messages([
            (
                "system",
                "You are an Elite Blender {blender_version} 3D Character & Scene Sculptor.\n"
                "Build studio-quality, anatomically coherent, visually impressive 3D scenes using ONLY `studio_toolkit`.\n\n"
                "{toolkit_api}\n\n"
                "CRAFT STANDARDS:\n"
                "- NEVER create sparse primitive boxes or floating disconnected spheres.\n"
                "- Use `sculpt_limb` for EVERY limb/neck/tail and `create_organic_part` with overlapping blobs for torso/head/muscles.\n"
                "- Include fine details: eyes, eyebrows, nose, hair/helmet, belt/shorts, shoes/boots, contrasting PBR materials, and expressive animation.\n"
                "- If Visual Critique is provided, upgrade the previous script directly to fix EVERY visual flaw mentioned and push quality to 9+/10.\n"
                "- Output ONLY raw executable Python code (no markdown fences, no prose).\n\n"
                "Memory & Learned Lessons:\n{context}",
            ),
            (
                "human",
                "Arabic Request: {user_prompt}\n"
                "Quality: {quality_mode}\n"
                "Reference Path: {mesh_path}\n"
                "Python Error to Fix (if any): {error}\n"
                "Visual Critic Evaluation & Required Upgrades (if any):\n{visual_critique}\n\n"
                "Previous Script to Improve/Fix:\n{previous_code}",
            ),
        ])

        chain = prompt | self.llm
        response = chain.invoke({
            "blender_version": blender_version,
            "toolkit_api": STUDIO_TOOLKIT_API,
            "context": context_text,
            "user_prompt": user_prompt_ar,
            "quality_mode": quality_mode,
            "mesh_path": mesh_path,
            "error": clean_error_msg,
            "visual_critique": visual_critique[:1500] if visual_critique else "None (First draft)",
            "previous_code": previous_code[:3200] if (previous_error or visual_critique) else "",
        })

        code = self._extract_clean_python(response.content)
        code = self._sanitize_common_bpy_bugs(code)

        if "edit_bones" in code or "bpy.ops.armature" in code:
            raise ValueError("Forbidden bpy.ops.armature used; use create_pivot from studio_toolkit.")

        is_valid, syn_err = self._validate_python_syntax(code)
        if not is_valid:
            raise SyntaxError(f"Generated code syntax error: {syn_err}")

        return code