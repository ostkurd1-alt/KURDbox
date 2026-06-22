# 🖥️ KURDOST Desktop Application

تطبيق سطح مكتب احترافي لتشغيل وإدارة KURDOST API Orchestrator

## 🚀 البدء السريع

### الخيار 1️⃣: استخدام BAT Script (الأسهل)
```
1. انقر نقراً مزدوجاً على KURDOST.bat
2. انتظر قليلاً لتحميل الخدمات
3. انقر "تشغيل جميع الخدمات" 
4. انقر "فتح الـ Dashboard"
```

### الخيار 2️⃣: تشغيل مباشر من PowerShell
```powershell
python desktop_launcher.py
```

### الخيار 3️⃣: إنشاء Shortcut على سطح المكتب
```powershell
.\create_shortcut.ps1
```
ثم انقر على KURDOST.lnk على سطح المكتب

---

## 📊 ماذا يفعل التطبيق؟

✅ **تشغيل FastAPI Server** على http://localhost:8000
✅ **تشغيل Streamlit Dashboard** على http://localhost:8501  
✅ **إدارة الخدمات** من واجهة رسومية سهلة
✅ **عرض حالة الخدمات** في الوقت الفعلي
✅ **فتح Dashboard** في المتصفح بضغطة زر واحدة

---

## 🎨 مميزات الواجهة

📌 **حالة الخدمات**: عرض حي لحالة FastAPI و Streamlit  
⚙️ **أزرار التحكم**: تشغيل، إيقاف، وفتح Dashboard  
📱 **واجهة احترافية**: مصممة بعناية وسهلة الاستخدام  
🌐 **روابط سريعة**: للوصول للخدمات والتوثيق

---

## 🔧 المتطلبات

```
✅ Python 3.8+
✅ جميع المكتبات (مثبتة بالفعل من requirements.txt)
✅ Windows 10/11 أو Linux/Mac
```

---

## 📝 الملفات المهمة

```
KURDOST.bat              ← ابدأ من هنا! (Windows)
desktop_launcher.py      ← ملف التطبيق الرئيسي
dashboard_ui.py         ← واجهة Streamlit
main.py                 ← خادم FastAPI
kurdost.db              ← قاعدة البيانات
```

---

## 🐛 استكشاف الأخطاء

### المشكلة: "Failed to establish connection"
**الحل**: انتظر 5-10 ثواني حتى تبدأ الخدمات

### المشكلة: "Python not found"
**الحل**: تأكد من تثبيت Python وأضفه لـ PATH

### المشكلة: Dashboard لا يفتح
**الحل**: جرب فتح http://localhost:8501 يدوياً في المتصفح

---

## 📚 روابط مفيدة

🌐 **API Swagger**: http://localhost:8000/docs  
🎨 **Dashboard**: http://localhost:8501  
📖 **Documentation**: راجع DOCUMENTATION.md  
🔍 **Status**: http://localhost:8000/api/v1/health  

---

## 🎉 تم! 

الآن يمكنك الاستمتاع بـ KURDOST كتطبيق سطح مكتب احترافي! 

**شكراً لاستخدامك KURDOST** 🚀
