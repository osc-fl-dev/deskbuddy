"""
utils/security.py
Gate de privacidad: decide si una captura puede enviarse a la IA o no.
Se evalúa SIEMPRE antes de llamar a cualquier proveedor.
"""

import os
import shutil
import sys
from typing import Any

from PIL import Image

from utils.browser_url import get_browser_url, url_matches_keywords

try:
    import pytesseract
except Exception:  # pragma: no cover - pytesseract opcional
    pytesseract = None

# Valores por defecto (la configuración real vive en config.py)
DEFAULT_SENSITIVE_KEYWORDS = [
    "contraseña",
    "password",
    "cvv",
    "número de tarjeta",
    "numero de tarjeta",
    "iniciar sesión",
    "sign in",
    "banco",
    "bank",
    "paypal",
    "dni",
    "cedula",
    "1password",
    "bitwarden",
    "authenticator",
]

DEFAULT_BLOCKED_WINDOW_TITLES = [
    "Banco",
    "Banking",
    "PayPal",
    "1Password",
    "Bitwarden",
    "Mi cuenta",
    "My Account",
]

DEFAULT_BLOCKED_PROCESSES = [
    "keepass.exe",
    "1password.exe",
    "bitwarden.exe",
    "banking.exe",
]

_tesseract_checked = False
_tesseract_available = False
_tesseract_version = ""


def _tesseract_candidates() -> list[str]:
    """Rutas típicas de instalación en Windows (incluido el Tesseract empaquetado)."""
    candidates = []
    if sys.executable:
        exe_dir = os.path.dirname(os.path.abspath(sys.executable))
        candidates.append(os.path.join(exe_dir, "Tesseract-OCR", "tesseract.exe"))
        candidates.append(os.path.join(exe_dir, "tesseract", "tesseract.exe"))
    for env in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        base = os.environ.get(env)
        if base:
            candidates.append(os.path.join(base, "Tesseract-OCR", "tesseract.exe"))
            candidates.append(os.path.join(base, "Programs", "Tesseract-OCR", "tesseract.exe"))
    user_profile = os.environ.get("USERPROFILE")
    if user_profile:
        candidates.append(
            os.path.join(user_profile, "scoop", "apps", "tesseract", "current", "tesseract.exe")
        )
    return candidates


def _set_tessdata_prefix(tesseract_cmd: str) -> None:
    """Apunta TESSDATA_PREFIX al tessdata que acompaña al binario empaquetado."""
    if not os.path.isabs(tesseract_cmd):
        return
    tessdata = os.path.join(os.path.dirname(tesseract_cmd), "tessdata")
    if os.path.isdir(tessdata) and not os.environ.get("TESSDATA_PREFIX"):
        os.environ["TESSDATA_PREFIX"] = tessdata


def _configure_tesseract() -> None:
    """Si tesseract no está en PATH, busca en las rutas habituales de Windows."""
    if pytesseract is None:
        return
    current = getattr(pytesseract.pytesseract, "tesseract_cmd", "")
    if current and (os.path.isfile(current) or shutil.which(current)):
        _set_tessdata_prefix(current)
        return
    found = shutil.which("tesseract")
    if found:
        pytesseract.pytesseract.tesseract_cmd = found
        _set_tessdata_prefix(found)
        return
    for candidate in _tesseract_candidates():
        if os.path.isfile(candidate):
            pytesseract.pytesseract.tesseract_cmd = candidate
            _set_tessdata_prefix(candidate)
            return


def _tesseract_ok() -> bool:
    """Comprueba una sola vez si el binario de Tesseract está disponible."""
    global _tesseract_checked, _tesseract_available, _tesseract_version
    if _tesseract_checked:
        return _tesseract_available
    _tesseract_checked = True
    if pytesseract is None:
        _tesseract_available = False
        return False
    _configure_tesseract()
    try:
        _tesseract_version = str(pytesseract.get_tesseract_version())
        _tesseract_available = True
    except Exception:
        _tesseract_available = False
    return _tesseract_available


def tesseract_status() -> tuple[bool, str]:
    """Devuelve (disponible, mensaje legible) para mostrar en Ajustes."""
    if _tesseract_ok():
        return True, f"OCR disponible (Tesseract {_tesseract_version})."
    return (
        False,
        "OCR no disponible: instalá Tesseract y reiniciá la app "
        "(winget install UB-Mannheim.TesseractOCR).",
    )


def ocr_text(img: Image.Image, languages: str = "spa+eng") -> str:
    """Extrae texto de la imagen. Devuelve '' si OCR no está disponible."""
    if not _tesseract_ok():
        return ""
    small = img.resize((800, int(800 * img.height / img.width)))
    for lang in (languages, "eng"):
        try:
            return pytesseract.image_to_string(small, lang=lang).lower()
        except Exception:
            continue
    return ""


def get_active_window_details() -> tuple[str, str, int]:
    """Devuelve (título, proceso, hwnd) de la ventana activa."""
    title = ""
    process = ""
    hwnd = 0
    try:
        import ctypes

        user32 = ctypes.windll.user32
        hwnd = int(user32.GetForegroundWindow() or 0)
        if hwnd:
            length = int(user32.GetWindowTextLengthW(hwnd))
            buffer = ctypes.create_unicode_buffer(length + 1)
            user32.GetWindowTextW(hwnd, buffer, length + 1)
            title = buffer.value or ""

            pid = ctypes.c_ulong()
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            import psutil

            process = psutil.Process(pid.value).name()
    except Exception:
        pass

    if not title:
        try:
            import pygetwindow as gw

            win = gw.getActiveWindow()
            title = win.title if win and win.title else ""
        except Exception:
            title = ""

    return title, process, hwnd


def get_active_window_info() -> tuple[str, str]:
    """Devuelve (título, nombre_del_proceso) de la ventana activa."""
    title, process, _hwnd = get_active_window_details()
    return title, process


def get_active_window_title() -> str:
    """Compatibilidad: devuelve solo el título de la ventana activa."""
    return get_active_window_info()[0]


class PrivacyGate:
    """Evalúa si un frame puede enviarse a la IA según la configuración."""

    def __init__(self, config: dict[str, Any] | None = None):
        self.config = config or {}

    def update_config(self, config: dict[str, Any]) -> None:
        self.config = config or {}

    def check(self, img: Image.Image) -> tuple[bool, str]:
        """Devuelve (permitido, motivo). Motivo vacío si está permitido."""
        if not self.config.get("privacy_enabled", True):
            return True, ""

        title, process, hwnd = get_active_window_details()

        if title:
            for blocked in self.config.get("blocked_apps", DEFAULT_BLOCKED_WINDOW_TITLES):
                if blocked and blocked.lower() in title.lower():
                    return False, f"Ventana bloqueada: {blocked}"

        if process:
            process_lower = process.lower()
            process_stem = process_lower.rsplit(".", 1)[0]
            blocked_processes = self.config.get("blocked_processes", DEFAULT_BLOCKED_PROCESSES)
            for blocked in blocked_processes:
                if not blocked:
                    continue
                blocked_lower = blocked.lower()
                blocked_stem = blocked_lower.rsplit(".", 1)[0]
                if blocked_lower == process_lower or (
                    blocked_stem and blocked_stem in process_stem
                ):
                    return False, f"Proceso bloqueado: {blocked}"

        keywords = self.config.get("blocked_keywords", DEFAULT_SENSITIVE_KEYWORDS)

        if process and keywords:
            url = get_browser_url(hwnd, process)
            matched_url = url_matches_keywords(url, keywords)
            if matched_url:
                return False, f"URL bloqueada: {matched_url}"

        text = ocr_text(img)
        if text:
            for keyword in keywords:
                if keyword and keyword.lower() in text:
                    return False, f"Palabra sensible en pantalla: {keyword}"

        return True, ""


def is_sensitive_content(img: Image.Image) -> bool:
    """Compatibilidad con el código viejo: True si debe bloquearse."""
    allowed, _ = PrivacyGate().check(img)
    return not allowed
