@echo off
REM بناء تطبيق KURDOST Desktop
REM This script builds the KURDOST.exe file

echo.
echo ╔════════════════════════════════════════════════════╗
echo ║  KURDOST Desktop Application Builder               ║
echo ║  برنامج بناء تطبيق سطح المكتب                    ║
echo ╚════════════════════════════════════════════════════╝
echo.

REM التحقق من وجود PyInstaller
pip show pyinstaller >nul 2>&1
if %errorlevel% neq 0 (
    echo ⏳ تثبيت PyInstaller...
    pip install pyinstaller
)

echo.
echo 🔨 بدء بناء التطبيق...
echo.

REM حذف المجلدات القديمة
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist __pycache__ rmdir /s /q __pycache__

REM بناء التطبيق
pyinstaller kurdost.spec

echo.
if %errorlevel% equ 0 (
    echo ✅ تم بناء التطبيق بنجاح!
    echo.
    echo 📁 التطبيق موجود في: dist\KURDOST.exe
    echo.
    echo 🚀 جرب التطبيق: dist\KURDOST.exe
    echo.
) else (
    echo ❌ فشل بناء التطبيق
    pause
)
