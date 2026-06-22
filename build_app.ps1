#!/usr/bin/env pwsh
# بناء تطبيق KURDOST Desktop
# Build script for KURDOST Desktop Application

Write-Host @"
╔════════════════════════════════════════════════════╗
║  KURDOST Desktop Application Builder               ║
║  برنامج بناء تطبيق سطح المكتب                    ║
╚════════════════════════════════════════════════════╝
"@

# التحقق من وجود PyInstaller
$pyinstaller = pip show pyinstaller 2>$null

if (-not $pyinstaller) {
    Write-Host "⏳ تثبيت PyInstaller..." -ForegroundColor Yellow
    pip install pyinstaller
}

Write-Host "`n🔨 بدء بناء التطبيق...`n" -ForegroundColor Cyan

# حذف المجلدات القديمة
if (Test-Path "build") { Remove-Item -Recurse -Force "build" }
if (Test-Path "dist") { Remove-Item -Recurse -Force "dist" }
if (Test-Path "__pycache__") { Remove-Item -Recurse -Force "__pycache__" }

# بناء التطبيق
pyinstaller kurdost.spec

Write-Host "`n" -ForegroundColor Cyan

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ تم بناء التطبيق بنجاح!" -ForegroundColor Green
    Write-Host "`n📁 التطبيق موجود في: dist\KURDOST.exe`n" -ForegroundColor Green
    Write-Host "🚀 جرب التطبيق: .\dist\KURDOST.exe" -ForegroundColor Cyan
} else {
    Write-Host "❌ فشل بناء التطبيق" -ForegroundColor Red
}
