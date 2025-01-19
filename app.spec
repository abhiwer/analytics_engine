# -*- mode: python ; coding: utf-8 -*-


# Read the requirements.txt file to get the list of libraries
with open('req.txt') as f:
    hiddenimports = [line.split('==')[0].strip() for line in f if line.strip() and not line.startswith('#')]

a = Analysis(
    ['app.py'],
    pathex=['.'],  # Include the current directory in the path
    binaries=[],
    datas=[
        ('templates', 'templates'),  # Include the templates directory
        ('static', 'static'),        # Include the static directory
        ('currency_list', 'currency_list'),  # Include the currency_list directory
        # Add other directories or files as needed
    ],
    hiddenimports=hiddenimports,  # Include the libraries from requirements.txt
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='app',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
