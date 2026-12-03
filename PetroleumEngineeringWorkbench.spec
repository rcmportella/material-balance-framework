# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_data_files


matplotlib_data = collect_data_files('matplotlib')

a = Analysis(
    ['Petroleum_Engineering_Apps.py'],
    pathex=[],
    binaries=[],
    datas=matplotlib_data,
    hiddenimports=[
        'matplotlib.backends.backend_tkagg',
        'openpyxl',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=['cv2'],
    noarchive=False,
    optimize=1,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='PetroleumEngineeringWorkbench',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name='PetroleumEngineeringWorkbench',
)
