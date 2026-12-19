import glob
import os
import re
import shutil
import subprocess


def find_blender_executable(preferred_path: str = "blender") -> str | None:
    cleaned = preferred_path.strip().strip('"').strip("'")
    if cleaned and os.path.isfile(cleaned):
        return cleaned

    in_path = shutil.which(cleaned or "blender")
    if in_path:
        return in_path

    search_patterns = [
        r"C:\Program Files\Blender Foundation\Blender *\blender.exe",
        r"C:\Program Files (x86)\Blender Foundation\Blender *\blender.exe",
        r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Programs\Blender Foundation\Blender *\blender.exe"),
    ]
    found = []
    for pattern in search_patterns:
        found.extend(glob.glob(pattern))

    if found:
        found.sort(reverse=True)
        return found[0]
    return None


class BlenderExecutor:
    def __init__(self, blender_executable: str = "blender"):
        resolved = find_blender_executable(blender_executable)
        if not resolved:
            raise FileNotFoundError("لم يتم العثور على ملف تشغيل برنامج Blender (blender.exe)!")
        self.blender_executable = resolved
        self.version = self.detect_version()

    def detect_version(self) -> str:
        try:
            res = subprocess.run(
                [self.blender_executable, "--version"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                timeout=10,
            )
            match = re.search(r"Blender\s+(\d+\.\d+)", res.stdout)
            if match:
                return match.group(1)
        except Exception:
            pass
        return "4.4"

    def run_script(self, script_path: str, log_callback=None) -> tuple[bool, str]:
        abs_script = os.path.abspath(script_path)
        if log_callback:
            log_callback(f" جاري تشغيل Blender {self.version} لتنفيذ المشهد وتصوير الزاويتين...")

        cmd = [
            self.blender_executable,
            "--background",
            "--python-exit-code",
            "1",
            "--python",
            abs_script,
        ]
        process = subprocess.run(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        combined_output = process.stdout + "\n" + process.stderr
        if (
            "Traceback (most recent call last):" in combined_output
            or "SyntaxError:" in combined_output
            or process.returncode != 0
        ):
            return False, combined_output
        return True, combined_output

    def open_in_gui(self, blend_file_path: str):
        abs_blend = os.path.abspath(blend_file_path)
        if os.path.isfile(abs_blend):
            subprocess.Popen([self.blender_executable, abs_blend])