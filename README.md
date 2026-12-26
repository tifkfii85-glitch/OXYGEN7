# مشهد 2.5D: شخصية مرسومة داخل شارع 3D
## الملفات
- r.py: رسم الشخصية (الدالة hero)
- bg.py: الشارع 3D في Blender
- c.py: تركيب الشخصية على الخلفية وإخراج الفيديو
## التشغيل (Python 3.13 وFFmpeg)
    pip install -r requirements.txt
    python bg.py 100 32 bg.png
    python c.py
## على GitHub
من تبويب Actions اختار render ثم Run workflow، ونزّل الملف الناتج video.
