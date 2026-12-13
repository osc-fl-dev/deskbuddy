# -*- mode: python ; coding: utf-8 -*-

from PyInstaller.utils.hooks import collect_data_files

# uiautomation carga sus DLLs con ctypes desde la carpeta bin del paquete.
uiautomation_data = collect_data_files("uiautomation")

a = Analysis(
    ['main.py'],
    pathex=[],
    binaries=[],
    datas=uiautomation_data,
    hiddenimports=[
        'pynput.keyboard._win32',
        'pynput.mouse._win32',
        'pyttsx3.drivers',
        'pyttsx3.drivers.sapi5',
        'speech_recognition',
        'sounddevice',
        'psutil',
        'uiautomation',
        'comtypes',
        'comtypes.client',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name='DeskBuddy',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)
