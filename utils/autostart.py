"""
utils/autostart.py
Arranque automático con Windows usando la clave HKCU Run (no requiere admin).
"""

import os
import sys

APP_NAME = "DeskBuddy"
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def _is_windows() -> bool:
    return os.name == "nt"


def _command() -> str:
    """Comando que Windows ejecutará al iniciar sesión."""
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    exe = sys.executable
    pythonw = os.path.join(os.path.dirname(exe), "pythonw.exe")
    if os.path.exists(pythonw):
        exe = pythonw
    script = os.path.abspath(
        os.path.join(os.path.dirname(os.path.dirname(__file__)), "main.py")
    )
    return f'"{exe}" "{script}"'


def is_enabled() -> bool:
    if not _is_windows():
        return False
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            value, _ = winreg.QueryValueEx(key, APP_NAME)
            return value == _command()
    except (FileNotFoundError, OSError):
        return False


def enable() -> bool:
    if not _is_windows():
        return False
    try:
        import winreg

        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, _command())
        return True
    except OSError:
        return False


def disable() -> bool:
    if not _is_windows():
        return False
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE
        ) as key:
            winreg.DeleteValue(key, APP_NAME)
        return True
    except (FileNotFoundError, OSError):
        return False


def set_enabled(enabled: bool) -> bool:
    return enable() if enabled else disable()
