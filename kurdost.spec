# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec file for KURDOST Desktop App

a = Analysis(
    ['desktop_app.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('dashboard_ui.py', '.'),
        ('main.py', '.'),
        ('router.py', '.'),
        ('database.py', '.'),
        ('database_models.py', '.'),
        ('models.py', '.'),
        ('api_schemas.py', '.'),
        ('auth.py', '.'),
        ('state.py', '.'),
        ('client.py', '.'),
        ('requirements.txt', '.'),
    ],
    hiddenimports=[
        'streamlit',
        'fastapi',
        'sqlalchemy',
        'plotly',
        'pandas',
        'requests',
        'pydantic',
        'python_jose',
        'passlib',
        'httpx',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludedimports=[],
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=None)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='KURDOST',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='kurdost_icon.ico',  # اختياري: أضف icon.ico إذا كان موجود
)
