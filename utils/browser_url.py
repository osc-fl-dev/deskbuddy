"""
utils/browser_url.py
Detección best-effort de la URL visible en el navegador activo (Windows).
Usa UI Automation para leer la barra de direcciones. Si no está disponible o
no se puede leer, devuelve None y el filtro sigue funcionando como antes.
"""

import contextlib
import re
import time

BROWSER_PROCESSES = {
    "chrome.exe",
    "msedge.exe",
    "brave.exe",
    "vivaldi.exe",
    "opera.exe",
    "opera_gx.exe",
    "firefox.exe",
    "librewolf.exe",
    "waterfox.exe",
}

_URL_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*\.[A-Za-z]{2,}(?:[/:?#].*)?$")
_FILE_EXTENSIONS = {
    "txt",
    "md",
    "pdf",
    "doc",
    "docx",
    "xls",
    "xlsx",
    "ppt",
    "pptx",
    "png",
    "jpg",
    "jpeg",
    "gif",
    "bmp",
    "svg",
    "webp",
    "ico",
    "zip",
    "rar",
    "7z",
    "tar",
    "gz",
    "exe",
    "msi",
    "dll",
    "bat",
    "ps1",
    "py",
    "js",
    "ts",
    "json",
    "xml",
    "html",
    "css",
    "csv",
    "log",
    "mp3",
    "mp4",
    "wav",
    "avi",
    "mkv",
    "mov",
    "webm",
}
_ADDRESS_HINTS = (
    "omnibox",
    "urlbar",
    "address",
    "direcciones",
    "barra de direcciones",
    "enter address",
    "search with",
    "buscar con",
)

_cache_hwnd = 0
_cache_url: str | None = None
_cache_time = 0.0
_CACHE_TTL = 1.5


def is_browser_process(process: str | None) -> bool:
    return bool(process) and process.lower() in BROWSER_PROCESSES


def looks_like_url(text: str) -> bool:
    """True si el texto parece una URL o un dominio navegable."""
    if not text:
        return False
    value = text.strip()
    if not value or len(value) > 2048 or any(ch.isspace() for ch in value):
        return False
    lowered = value.lower()
    if lowered.startswith(("http://", "https://", "file://", "view-source:")):
        return True
    if not _URL_RE.match(value):
        return False
    tld = value.split(".", 1)[1].split("/", 1)[0].split("?", 1)[0].lower()
    return tld not in _FILE_EXTENSIONS


def normalize_url(text: str) -> str:
    """Agrega https:// cuando la barra muestra solo el dominio."""
    value = (text or "").strip()
    if value and "://" not in value and not value.lower().startswith("view-source:"):
        return "https://" + value
    return value


def _is_address_bar(control) -> bool:
    haystack = " ".join(
        str(part or "")
        for part in (
            getattr(control, "Name", ""),
            getattr(control, "AutomationId", ""),
            getattr(control, "ClassName", ""),
        )
    ).lower()
    return any(hint in haystack for hint in _ADDRESS_HINTS)


def _read_with_uia(hwnd: int) -> str | None:
    try:
        import uiautomation as auto
    except Exception:
        return None

    with contextlib.suppress(Exception):
        auto.SetGlobalSearchTimeout(0.5)

    try:
        control = auto.ControlFromHandle(hwnd) if hwnd else auto.GetForegroundControl()
    except Exception:
        return None
    if control is None:
        return None

    fallback = None
    try:
        for child, _depth in auto.WalkControl(control, includeTop=False, maxDepth=16):
            try:
                if child.ControlType not in (
                    auto.ControlType.EditControl,
                    auto.ControlType.ComboBoxControl,
                ):
                    continue
                value = ""
                try:
                    value = (child.GetValuePattern().Value or "").strip()
                except Exception:
                    value = (child.Name or "").strip()
                if not value or not looks_like_url(value):
                    continue
                if _is_address_bar(child):
                    return normalize_url(value)
                if fallback is None:
                    fallback = normalize_url(value)
            except Exception:
                continue
    except Exception:
        return fallback
    return fallback


def get_browser_url(hwnd: int = 0, process: str | None = None, force: bool = False) -> str | None:
    """Devuelve la URL del navegador activo o None si no se puede determinar."""
    global _cache_hwnd, _cache_url, _cache_time

    if not is_browser_process(process):
        return None

    now = time.monotonic()
    if not force and hwnd and hwnd == _cache_hwnd and (now - _cache_time) < _CACHE_TTL:
        return _cache_url

    url = _read_with_uia(hwnd)
    if hwnd:
        _cache_hwnd = hwnd
        _cache_url = url
        _cache_time = now
    return url


def url_matches_keywords(url: str | None, keywords) -> str | None:
    """Devuelve la primera palabra clave presente en la URL, o None."""
    if not url:
        return None
    lowered = url.lower()
    for keyword in keywords or []:
        if keyword and keyword.lower() in lowered:
            return keyword
    return None
