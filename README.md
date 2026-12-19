# blender_ai_studio
blender_ai_studio/
├── main.py                                # نقطة التشغيل الرئيسية
├── requirements.txt                       # المكتبات المطلوبة
├── knowledge_base/
│   └── face_memory.json                   # الذاكرة الدائمة للوجوه المتقنة وجينات النحت
├── workspace/
│   ├── face_refs/                         # الصور المجلوبة من الإنترنت بعد المحاذاة
│   ├── scripts/                           # سكربتات بلندر المولدة
│   └── face_outputs/                      # best_face.blend / best_face.glb / المعاينات
├── gui/
│   └── main_window.py                     # واجهة استوديو نحت الوجوه مع مقارنة حية رباعية
├── vision_3d/
│   ├── mesh_pipeline.py                   # عزل الخلفية ومعالجة الصور
│   └── face_reference_fetcher.py          # جلب صور الوجوه ومحاذاتها مع حماية OpenCV
├── blender_bridge/
│   ├── blender_executor.py                # تشغيل Blender واكتشاف مساره وإصداره
│   └── face_sculptor.py                   # [محدّث] إصلاح خطأ NumPy max في دالة gauss وتسريع الـ UV
└── agents/
    ├── self_learning_agent.py             # وكيل الذكاء الاصطناعي والذاكرة
    └── self_trainer.py                    # [محدّث] إضافة إيقاف وقائي عند تكرار أخطاء Blender
