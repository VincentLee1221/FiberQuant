# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path
project = Path(SPECPATH)
a = Analysis(
    [str(project / 'FiberQuant.py')],
    pathex=[str(project)], binaries=[],
    datas=[(str(project / 'images'), 'images'),
           (str(project / 'fiber_icon_256.png'), '.')],
    hiddenimports=[], hookspath=[], hooksconfig={}, runtime_hooks=[],
    excludes=['torch', 'tensorflow', 'jax', 'scipy', 'sklearn', 'IPython',
              'pytest', 'notebook', 'PyQt5', 'PyQt6', 'PySide2', 'PySide6',
              'cv2', 'numba', 'sympy'], noarchive=False, optimize=0,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz, a.scripts, a.binaries, a.datas, [], name='FiberQuant',
    debug=False, bootloader_ignore_signals=False, strip=False, upx=False,
    upx_exclude=[], runtime_tmpdir=None, console=False,
    disable_windowed_traceback=False, argv_emulation=False, target_arch=None,
    codesign_identity=None, entitlements_file=None,
    icon=[str(project / 'fiber_app.ico')],
)
