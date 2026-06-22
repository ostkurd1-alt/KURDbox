"""
KURDOST Desktop Application Launcher
تطبيق سطح مكتب محترف للتحكم في KURDOST
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

class KurdostDesktopApp:
    def __init__(self, root):
        self.root = root
        self.root.title("🖥️ KURDOST - تطبيق سطح المكتب")
        self.root.geometry("600x500")
        self.root.resizable(False, False)
        
        # تعيين الألوان
        self.root.configure(bg="#f0f0f0")
        
        # المسارات
        self.app_dir = Path(__file__).parent
        
        # الحالة
        self.fastapi_running = False
        self.streamlit_running = False
        self.processes = []
        
        # بناء الواجهة
        self.setup_ui()
        
        # إعداد إغلاق التطبيق
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def setup_ui(self):
        """إنشاء واجهة المستخدم"""
        
        # العنوان الرئيسي
        title_frame = tk.Frame(self.root, bg="#667eea")
        title_frame.pack(fill=tk.X, padx=0, pady=0)
        
        title_label = tk.Label(
            title_frame,
            text="🚀 KURDOST API Orchestrator",
            font=("Arial", 20, "bold"),
            bg="#667eea",
            fg="white",
            pady=15
        )
        title_label.pack()
        
        subtitle_label = tk.Label(
            title_frame,
            text="تطبيق سطح مكتب ذكي لإدارة مفاتيح API",
            font=("Arial", 11),
            bg="#667eea",
            fg="#ddd"
        )
        subtitle_label.pack(pady=(0, 10))
        
        # محتوى رئيسي
        main_frame = tk.Frame(self.root, bg="#f0f0f0")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # حالة الخدمات
        status_frame = tk.LabelFrame(
            main_frame,
            text="📊 حالة الخدمات",
            font=("Arial", 12, "bold"),
            bg="#f0f0f0",
            fg="#333"
        )
        status_frame.pack(fill=tk.X, pady=(0, 15))
        
        # حالة FastAPI
        fastapi_frame = tk.Frame(status_frame, bg="#f0f0f0")
        fastapi_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(
            fastapi_frame,
            text="🔌 FastAPI Server:",
            font=("Arial", 11),
            bg="#f0f0f0"
        ).pack(side=tk.LEFT)
        
        self.fastapi_status = tk.Label(
            fastapi_frame,
            text="⭕ متوقف",
            font=("Arial", 11, "bold"),
            bg="#f0f0f0",
            fg="#ff6b6b"
        )
        self.fastapi_status.pack(side=tk.LEFT, padx=(10, 0))
        
        # حالة Streamlit
        streamlit_frame = tk.Frame(status_frame, bg="#f0f0f0")
        streamlit_frame.pack(fill=tk.X, padx=10, pady=10)
        
        tk.Label(
            streamlit_frame,
            text="🎨 Streamlit Dashboard:",
            font=("Arial", 11),
            bg="#f0f0f0"
        ).pack(side=tk.LEFT)
        
        self.streamlit_status = tk.Label(
            streamlit_frame,
            text="⭕ متوقف",
            font=("Arial", 11, "bold"),
            bg="#f0f0f0",
            fg="#ff6b6b"
        )
        self.streamlit_status.pack(side=tk.LEFT, padx=(10, 0))
        
        # أزرار التحكم
        buttons_frame = tk.LabelFrame(
            main_frame,
            text="⚙️ التحكم",
            font=("Arial", 12, "bold"),
            bg="#f0f0f0",
            fg="#333"
        )
        buttons_frame.pack(fill=tk.X, pady=(0, 15))
        
        button_style = {
            "font": ("Arial", 11, "bold"),
            "height": 2,
            "relief": tk.RAISED,
            "cursor": "hand2"
        }
        
        self.start_btn = tk.Button(
            buttons_frame,
            text="▶️ تشغيل جميع الخدمات",
            command=self.start_services,
            bg="#51cf66",
            fg="white",
            **button_style
        )
        self.start_btn.pack(fill=tk.X, padx=10, pady=10)
        
        self.stop_btn = tk.Button(
            buttons_frame,
            text="⏹️ إيقاف جميع الخدمات",
            command=self.stop_services,
            bg="#ff6b6b",
            fg="white",
            state=tk.DISABLED,
            **button_style
        )
        self.stop_btn.pack(fill=tk.X, padx=10, pady=10)
        
        self.open_dashboard_btn = tk.Button(
            buttons_frame,
            text="🌐 فتح الـ Dashboard",
            command=self.open_dashboard,
            bg="#4c6ef5",
            fg="white",
            state=tk.DISABLED,
            **button_style
        )
        self.open_dashboard_btn.pack(fill=tk.X, padx=10, pady=10)
        
        # معلومات
        info_frame = tk.LabelFrame(
            main_frame,
            text="ℹ️ معلومات",
            font=("Arial", 12, "bold"),
            bg="#f0f0f0",
            fg="#333"
        )
        info_frame.pack(fill=tk.BOTH, expand=True)
        
        info_text = tk.Text(
            info_frame,
            height=8,
            font=("Arial", 10),
            bg="#fff",
            fg="#333",
            relief=tk.FLAT,
            state=tk.DISABLED
        )
        info_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # إضافة المعلومات
        info_text.config(state=tk.NORMAL)
        info_text.insert(tk.END, """📌 المعلومات:

🔌 FastAPI Server: http://localhost:8000
   - Swagger Docs: http://localhost:8000/docs
   - Health: http://localhost:8000/api/v1/health

🎨 Streamlit Dashboard: http://localhost:8501
   - الواجهة الرسومية الجميلة للتحكم

📝 الملفات:
   - Database: kurdost.db
   - Logs: في Terminal
""")
        info_text.config(state=tk.DISABLED)
    
    def start_services(self):
        """تشغيل جميع الخدمات"""
        self.status_log("🚀 بدء تشغيل الخدمات...")
        
        # تشغيل في thread منفصلة
        thread = threading.Thread(target=self._start_services_thread, daemon=True)
        thread.start()
    
    def _start_services_thread(self):
        """تشغيل الخدمات في thread منفصلة"""
        try:
            # تشغيل FastAPI
            self.status_log("🔧 تشغيل FastAPI Server...")
            fastapi_process = subprocess.Popen(
                [sys.executable, "main.py"],
                cwd=str(self.app_dir),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            self.processes.append(fastapi_process)
            self.fastapi_running = True
            time.sleep(2)
            
            # تحديث الحالة
            self.root.after(0, self._update_fastapi_status_running)
            self.status_log("✅ FastAPI Server يعمل على http://localhost:8000")
            
            # تشغيل Streamlit
            self.status_log("🎨 تشغيل Streamlit Dashboard...")
            streamlit_process = subprocess.Popen(
                [sys.executable, "-m", "streamlit", "run", "dashboard_ui.py", "--server.port", "8501"],
                cwd=str(self.app_dir),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
            self.processes.append(streamlit_process)
            self.streamlit_running = True
            time.sleep(2)
            
            # تحديث الحالة
            self.root.after(0, self._update_streamlit_status_running)
            self.status_log("✅ Streamlit Dashboard يعمل على http://localhost:8501")
            
            # تحديث أزرار التحكم
            self.root.after(0, self._update_buttons)
            
            self.status_log("\n✨ جميع الخدمات تعمل بنجاح!")
            self.status_log("📲 يمكنك الآن فتح الـ Dashboard")
            
        except Exception as e:
            self.status_log(f"❌ خطأ: {str(e)}")
    
    def stop_services(self):
        """إيقاف جميع الخدمات"""
        self.status_log("⏹️ إيقاف جميع الخدمات...")
        
        for process in self.processes:
            try:
                process.terminate()
                process.wait(timeout=5)
            except:
                process.kill()
        
        self.processes.clear()
        self.fastapi_running = False
        self.streamlit_running = False
        
        self._update_fastapi_status_stopped()
        self._update_streamlit_status_stopped()
        self._update_buttons()
        
        self.status_log("✅ تم إيقاف جميع الخدمات")
    
    def open_dashboard(self):
        """فتح الـ Dashboard في المتصفح"""
        webbrowser.open("http://localhost:8501")
        self.status_log("🌐 فتح Dashboard في المتصفح...")
    
    def _update_fastapi_status_running(self):
        self.fastapi_status.config(text="🟢 يعمل", fg="#51cf66")
    
    def _update_fastapi_status_stopped(self):
        self.fastapi_status.config(text="⭕ متوقف", fg="#ff6b6b")
    
    def _update_streamlit_status_running(self):
        self.streamlit_status.config(text="🟢 يعمل", fg="#51cf66")
    
    def _update_streamlit_status_stopped(self):
        self.streamlit_status.config(text="⭕ متوقف", fg="#ff6b6b")
    
    def _update_buttons(self):
        if self.fastapi_running and self.streamlit_running:
            self.start_btn.config(state=tk.DISABLED)
            self.stop_btn.config(state=tk.NORMAL)
            self.open_dashboard_btn.config(state=tk.NORMAL)
        else:
            self.start_btn.config(state=tk.NORMAL)
            self.stop_btn.config(state=tk.DISABLED)
            self.open_dashboard_btn.config(state=tk.DISABLED)
    
    def status_log(self, message):
        """طباعة رسالة في السجل"""
        print(message)
    
    def on_closing(self):
        """عند إغلاق النافذة"""
        if self.fastapi_running or self.streamlit_running:
            if messagebox.askyesno("تأكيد", "هل تريد إيقاف جميع الخدمات قبل الإغلاق؟"):
                self.stop_services()
        self.root.destroy()


def main():
    root = tk.Tk()
    app = KurdostDesktopApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
