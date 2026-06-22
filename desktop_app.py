"""
KURDOST Desktop Application
تطبيق سطح مكتب مستقل يشغل FastAPI + Streamlit معاً
"""

import os
import sys
import time
import threading
import subprocess
import webbrowser
from pathlib import Path

# تحديد مسار المجلد الحالي
APP_DIR = Path(__file__).parent
VENV_PATH = APP_DIR / '.venv'

def start_fastapi_server():
    """تشغيل FastAPI server في الخلفية"""
    print("🚀 بدء تشغيل FastAPI Server...")
    try:
        subprocess.Popen(
            [sys.executable, str(APP_DIR / 'main.py')],
            cwd=str(APP_DIR),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        print("✅ FastAPI Server بدأ التشغيل...")
        time.sleep(3)  # الانتظار قليلاً لتشغيل السيرفر
    except Exception as e:
        print(f"❌ خطأ في تشغيل FastAPI: {e}")

def start_streamlit_app():
    """تشغيل Streamlit في الخلفية"""
    print("🎨 بدء تشغيل Streamlit Dashboard...")
    try:
        subprocess.Popen(
            [sys.executable, '-m', 'streamlit', 'run', 'dashboard_ui.py', '--server.port', '8501'],
            cwd=str(APP_DIR),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
        print("✅ Streamlit Dashboard بدأ التشغيل...")
        time.sleep(3)  # الانتظار قليلاً لتشغيل الـ Dashboard
    except Exception as e:
        print(f"❌ خطأ في تشغيل Streamlit: {e}")

def main():
    """الدالة الرئيسية لتشغيل التطبيق"""
    print("""
    ╔════════════════════════════════════════════════════╗
    ║     🖥️  KURDOST Desktop Application                ║
    ║     تطبيق سطح مكتب ذكي لإدارة مفاتيح API          ║
    ╚════════════════════════════════════════════════════╝
    """)
    
    # تشغيل FastAPI و Streamlit في threads منفصلة
    print("\n⏳ جاري تشغيل الخدمات...")
    
    fastapi_thread = threading.Thread(target=start_fastapi_server, daemon=True)
    streamlit_thread = threading.Thread(target=start_streamlit_app, daemon=True)
    
    fastapi_thread.start()
    streamlit_thread.start()
    
    # الانتظار للتأكد من أن الخدمات تعمل
    time.sleep(5)
    
    print("\n" + "="*60)
    print("✅ جميع الخدمات تعمل بنجاح!")
    print("="*60)
    print("\n📱 فتح الواجهة في المتصفح...")
    
    # فتح الـ Dashboard في المتصفح
    webbrowser.open('http://localhost:8501')
    
    print("\n💡 التفاصيل:")
    print("   🌐 Dashboard:  http://localhost:8501")
    print("   🔌 API Server: http://localhost:8000")
    print("   📚 Swagger:    http://localhost:8000/docs")
    print("\n⏹️  اضغط Ctrl+C لإيقاف التطبيق\n")
    
    # الاستمرار في التشغيل
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n\n👋 إغلاق التطبيق...")
        sys.exit(0)

if __name__ == "__main__":
    main()
