import os
from PyQt5.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QTextEdit,
    QPushButton,
    QFileDialog,
    QLineEdit,
    QComboBox,
    QSpinBox,
    QDoubleSpinBox,
    QProgressBar,
    QGroupBox,
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QPixmap

from agents.self_trainer import FaceSelfTrainingEngine, FaceMemoryManager
from vision_3d.face_reference_fetcher import FaceReferenceFetcher
from blender_bridge.blender_executor import BlenderExecutor, find_blender_executable


class FaceTrainingWorker(QThread):
    log_signal = pyqtSignal(str)
    preview_signal = pyqtSignal(str, float, int, str)
    finished_signal = pyqtSignal(bool, str, str, str)

    def __init__(
        self,
        blender_path: str,
        face_query: str,
        local_image_path: str,
        sculpt_mode: str,
        target_score_1000: float,
        max_attempts: int,
    ):
        super().__init__()
        self.blender_path = blender_path
        self.face_query = face_query
        self.local_image_path = local_image_path
        self.sculpt_mode = sculpt_mode
        self.target_score_1000 = target_score_1000
        self.max_attempts = max_attempts
        self.engine = None

    def stop_training(self):
        if self.engine is not None:
            self.engine.request_stop()

    def run(self):
        try:
            executor = BlenderExecutor(blender_executable=self.blender_path)
            self.log_signal.emit(f" تم اكتشاف Blender الإصدار {executor.version}")

            fetcher = FaceReferenceFetcher()
            if self.local_image_path and os.path.isfile(self.local_image_path):
                raw_img = self.local_image_path
                self.log_signal.emit(f" استخدام صورة الوجه المحلية: {os.path.basename(raw_img)}")
            else:
                raw_img = fetcher.fetch_internet_face(self.face_query, log_callback=self.log_signal.emit)

            ref_pkg = fetcher.prepare_reference_package(raw_img, log_callback=self.log_signal.emit)
            self.engine = FaceSelfTrainingEngine(executor=executor)

            result = self.engine.train_face(
                ref_pkg=ref_pkg,
                label=self.face_query or "وجه من الإنترنت",
                sculpt_mode=self.sculpt_mode,
                target_score_1000=self.target_score_1000,
                max_attempts=self.max_attempts,
                log_callback=self.log_signal.emit,
                preview_callback=lambda img, sc, att, zn: self.preview_signal.emit(img, sc, att, zn),
            )

            if result["success"]:
                self.finished_signal.emit(
                    True,
                    f" انتهى التدريب بعد {result['attempts']} محاولة! أعلى تطابق تم الوصول إليه: {result['best_score_1000']:.1f} / 1000\n"
                    f" ملف Blender المنحوت: {result['blend_path']}\n"
                    f" ملف GLB للتصدير: {result['glb_path']}",
                    result["blend_path"],
                    result["preview_path"],
                )
            else:
                self.finished_signal.emit(False, " لم تكتمل عملية النحت بنجاح.", "", "")
        except Exception as e:
            self.finished_signal.emit(False, f" خطأ: {str(e)}", "", "")


class BlenderAIStudioWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("استوديو نحت الوجوه بالذكاء الاصطناعي — التدريب الذاتي حتى 999/1000")
        self.resize(1240, 860)
        self.setLayoutDirection(Qt.RightToLeft)
        self.local_face_image = ""
        self.last_blend_path = ""
        self.worker = None
        self._setup_ui()
        self._refresh_memory_badge()

    def _setup_ui(self):
        self.setStyleSheet("""
            QMainWindow, QWidget { background-color: #181820; color: #f2f2f7; font-family: 'Segoe UI', Tahoma; }
            QGroupBox { border: 1px solid #353545; border-radius: 8px; margin-top: 10px; padding: 10px; font-weight: bold; }
            QTextEdit, QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {
                background-color: #252532; border: 1px solid #44445a; border-radius: 6px; padding: 6px; color: #ffffff;
            }
            QPushButton { background-color: #e87d0d; color: white; border: none; border-radius: 6px; padding: 10px 16px; font-weight: bold; }
            QPushButton:hover { background-color: #ff9422; }
            QPushButton#stopBtn { background-color: #c93434; }
            QPushButton#stopBtn:hover { background-color: #e04343; }
            QPushButton#secondaryBtn { background-color: #3a3a4d; }
            QPushButton#secondaryBtn:hover { background-color: #4f4f66; }
            QPushButton#openBlenderBtn { background-color: #278a52; }
            QPushButton#openBlenderBtn:hover { background-color: #32a866; }
        """)

        central = QWidget()
        layout = QVBoxLayout(central)

        self.memory_badge = QLabel()
        self.memory_badge.setStyleSheet(
            "background-color: #222230; border: 1px solid #444466; border-radius: 6px; padding: 8px; color: #8ee6ff; font-weight: bold;"
        )
        layout.addWidget(self.memory_badge)

        cfg_group = QGroupBox("إعدادات محرك Blender ومعايير التدريب الذاتي على نحت الوجه")
        cfg_v = QVBoxLayout(cfg_group)

        row1 = QHBoxLayout()
        detected_blender = find_blender_executable() or "blender"
        self.blender_path_input = QLineEdit(detected_blender)
        browse_blender_btn = QPushButton("تحديد Blender")
        browse_blender_btn.setObjectName("secondaryBtn")
        browse_blender_btn.clicked.connect(self._select_blender_exe)

        self.sculpt_mode_combo = QComboBox()
        self.sculpt_mode_combo.addItem("نحت تشريحي + خامة واقعية (أعلى تطابق مع الصورة)", "realistic")
        self.sculpt_mode_combo.addItem("نحت طيني خالص (ZBrush Clay - لفحص الأنف والأذنين والذقن)", "clay")

        row1.addWidget(QLabel("مسار Blender:"))
        row1.addWidget(self.blender_path_input, 2)
        row1.addWidget(browse_blender_btn)
        row1.addWidget(QLabel("أسلوب النحت:"))
        row1.addWidget(self.sculpt_mode_combo, 2)
        cfg_v.addLayout(row1)

        row2 = QHBoxLayout()
        self.query_input = QLineEdit()
        self.query_input.setPlaceholderText("اتركه فارغاً لجلب وجه واقعي تلقائياً، أو اكتب: وجه رجل / وجه شاب / وجه امرأة...")

        select_img_btn = QPushButton(" أو اختر صورة وجه من جهازي")
        select_img_btn.setObjectName("secondaryBtn")
        select_img_btn.clicked.connect(self._select_local_face)

        clear_img_btn = QPushButton(" استخدام الإنترنت")
        clear_img_btn.setObjectName("secondaryBtn")
        clear_img_btn.clicked.connect(self._use_internet_mode)

        self.target_spin = QDoubleSpinBox()
        self.target_spin.setRange(500.0, 1000.0)
        self.target_spin.setDecimals(1)
        self.target_spin.setSingleStep(5.0)
        self.target_spin.setValue(999.0)

        self.attempts_spin = QSpinBox()
        self.attempts_spin.setRange(0, 50000)
        self.attempts_spin.setValue(0)
        self.attempts_spin.setSpecialValueText("بلا حدود (∞)")

        row2.addWidget(QLabel("بحث صورة الوجه:"))
        row2.addWidget(self.query_input, 2)
        row2.addWidget(select_img_btn)
        row2.addWidget(clear_img_btn)
        row2.addWidget(QLabel("الهدف (/1000):"))
        row2.addWidget(self.target_spin)
        row2.addWidget(QLabel("المحاولات:"))
        row2.addWidget(self.attempts_spin)
        cfg_v.addLayout(row2)
        layout.addWidget(cfg_group)

        btn_row = QHBoxLayout()
        self.start_btn = QPushButton(" ابدأ جلب الوجه من الإنترنت والتدريب الذاتي على نحته")
        self.start_btn.setFont(QFont("Segoe UI", 10, QFont.Bold))
        self.start_btn.clicked.connect(self._start_training)

        self.stop_btn = QPushButton(" إيقاف التدريب وحفظ أفضل نحت")
        self.stop_btn.setObjectName("stopBtn")
        self.stop_btn.setEnabled(False)
        self.stop_btn.clicked.connect(self._stop_training)

        self.open_blender_btn = QPushButton(" فتح أفضل وجه منحوت في Blender")
        self.open_blender_btn.setObjectName("openBlenderBtn")
        self.open_blender_btn.setEnabled(False)
        self.open_blender_btn.clicked.connect(self._open_in_blender)

        btn_row.addWidget(self.start_btn, 2)
        btn_row.addWidget(self.stop_btn, 1)
        btn_row.addWidget(self.open_blender_btn, 1)
        layout.addLayout(btn_row)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.hide()
        layout.addWidget(self.progress)

        preview_group = QGroupBox("المقارنة الحية الرباعية: [صورة الإنترنت] | [نحت بلندر الأمامي] | [زاوية 3/4 للعمق] | [خريطة الفروق]")
        preview_layout = QVBoxLayout(preview_group)

        self.score_banner = QLabel(" التطابق الحالي: لم يبدأ التدريب بعد | الهدف: 999.0 / 1000")
        self.score_banner.setStyleSheet("color: #ffd166; font-size: 15px; font-weight: bold;")
        preview_layout.addWidget(self.score_banner)

        self.preview_label = QLabel("ستظهر هنا المقارنة الحية للوجه المنحوت مع صورة الإنترنت وتتحدث تلقائياً مع كل محاولة")
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setMinimumHeight(300)
        self.preview_label.setStyleSheet("background-color: #111116; border-radius: 6px; color: #888;")
        preview_layout.addWidget(self.preview_label)
        layout.addWidget(preview_group, 2)

        log_group = QGroupBox("سجل محاولات النحت والتطور الذاتي")
        log_layout = QVBoxLayout(log_group)
        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)
        self.log_box.setMaximumHeight(190)
        log_layout.addWidget(self.log_box)
        layout.addWidget(log_group, 1)

        self.setCentralWidget(central)

    def _refresh_memory_badge(self):
        stats = FaceMemoryManager().get_stats()
        self.memory_badge.setText(
            f" ذاكرة نحت الوجوه الدائمة:  "
            f" الوجوه المتقنة: {stats['faces_count']}  |  "
            f" إجمالي محاولات التدريب: {stats['total_attempts']}  |  "
            f" أعلى تطابق محفوظ: {stats['best_score_1000']} / 1000"
        )

    def _select_blender_exe(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "اختر ملف تشغيل Blender", r"C:\Program Files\Blender Foundation", "Executable (*.exe);;All Files (*)"
        )
        if path:
            self.blender_path_input.setText(path)

    def _select_local_face(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "اختر صورة وجه أمامية واضحة", "", "Images (*.png *.jpg *.jpeg *.webp)"
        )
        if path:
            self.local_face_image = path
            self.query_input.setText(f"[صورة محلية] {os.path.basename(path)}")

    def _use_internet_mode(self):
        self.local_face_image = ""
        self.query_input.clear()

    def _start_training(self):
        self.start_btn.setEnabled(False)
        self.stop_btn.setEnabled(True)
        self.open_blender_btn.setEnabled(False)
        self.progress.show()
        self.log_box.clear()
        self.log_box.append(" جاري تشغيل استوديو نحت الوجوه والتدريب الذاتي...")

        query_txt = "" if self.local_face_image else self.query_input.text().strip()
        self.worker = FaceTrainingWorker(
            blender_path=self.blender_path_input.text().strip(),
            face_query=query_txt,
            local_image_path=self.local_face_image,
            sculpt_mode=self.sculpt_mode_combo.currentData(),
            target_score_1000=self.target_spin.value(),
            max_attempts=self.attempts_spin.value(),
        )
        self.worker.log_signal.connect(self.log_box.append)
        self.worker.preview_signal.connect(self._update_live_preview)
        self.worker.finished_signal.connect(self._on_finished)
        self.worker.start()

    def _stop_training(self):
        if self.worker is not None:
            self.log_box.append(" تم طلب الإيقاف... جاري إنهاء المحاولة الحالية وإخراج أفضل نحت عالي الدقة...")
            self.stop_btn.setEnabled(False)
            self.worker.stop_training()

    def _update_live_preview(self, comp_path: str, best_score: float, attempt: int, weakest_zone_ar: str):
        self.score_banner.setText(
            f" محاولة #{attempt}  |  أفضل تطابق: {best_score:.1f} / 1000  |  "
            f"الهدف: {self.target_spin.value():.1f} / 1000  |  المنطقة قيد النحت: {weakest_zone_ar}"
        )
        if comp_path and os.path.exists(comp_path):
            pixmap = QPixmap(comp_path).scaled(
                self.preview_label.width(),
                self.preview_label.height(),
                Qt.KeepAspectRatio,
                Qt.SmoothTransformation,
            )
            self.preview_label.setPixmap(pixmap)
        self._refresh_memory_badge()

    def _on_finished(self, success: bool, message: str, blend_path: str, preview_path: str):
        self.log_box.append("\n" + message)
        self.progress.hide()
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self._refresh_memory_badge()

        if success and blend_path:
            self.last_blend_path = blend_path
            self.open_blender_btn.setEnabled(True)
            if preview_path and os.path.exists(preview_path):
                pixmap = QPixmap(preview_path).scaled(
                    self.preview_label.width(),
                    self.preview_label.height(),
                    Qt.KeepAspectRatio,
                    Qt.SmoothTransformation,
                )
                self.preview_label.setPixmap(pixmap)

    def _open_in_blender(self):
        if self.last_blend_path:
            executor = BlenderExecutor(self.blender_path_input.text().strip())
            executor.open_in_gui(self.last_blend_path)