"""
utils/secret.py
Protección de datos sensibles en reposo con DPAPI de Windows.
La API key se guarda cifrada y solo la puede descifrar el mismo usuario de Windows.
"""

import base64
import ctypes
import os
from ctypes import wintypes

_IS_WINDOWS = os.name == "nt"

if _IS_WINDOWS:
    class _DATA_BLOB(ctypes.Structure):
        _fields_ = [
            ("cbData", wintypes.DWORD),
            ("pbData", ctypes.POINTER(ctypes.c_char)),
        ]

    _crypt32 = ctypes.windll.crypt32
    _kernel32 = ctypes.windll.kernel32

    _crypt32.CryptProtectData.argtypes = [
        ctypes.POINTER(_DATA_BLOB),
        wintypes.LPCWSTR,
        ctypes.POINTER(_DATA_BLOB),
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(_DATA_BLOB),
    ]
    _crypt32.CryptProtectData.restype = wintypes.BOOL
    _crypt32.CryptUnprotectData.argtypes = [
        ctypes.POINTER(_DATA_BLOB),
        ctypes.POINTER(wintypes.LPWSTR),
        ctypes.POINTER(_DATA_BLOB),
        ctypes.c_void_p,
        ctypes.c_void_p,
        wintypes.DWORD,
        ctypes.POINTER(_DATA_BLOB),
    ]
    _crypt32.CryptUnprotectData.restype = wintypes.BOOL
    _kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    _kernel32.LocalFree.restype = ctypes.c_void_p


def _to_blob(data: bytes):
    buffer = ctypes.create_string_buffer(data)
    blob = _DATA_BLOB(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))
    return blob, buffer


def protect(text: str) -> str:
    """Cifra un texto con DPAPI. Devuelve '' si no se puede."""
    if not text or not _IS_WINDOWS:
        return ""
    blob_in, _buffer = _to_blob(text.encode("utf-8"))
    blob_out = _DATA_BLOB()
    if not _crypt32.CryptProtectData(
        ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)
    ):
        return ""
    try:
        raw = ctypes.string_at(blob_out.pbData, blob_out.cbData)
        return base64.b64encode(raw).decode("ascii")
    finally:
        _kernel32.LocalFree(blob_out.pbData)


def unprotect(token: str) -> str:
    """Descifra un texto protegido con DPAPI. Devuelve '' si falla."""
    if not token or not _IS_WINDOWS:
        return ""
    try:
        raw = base64.b64decode(token)
    except (ValueError, TypeError):
        return ""
    blob_in, _buffer = _to_blob(raw)
    blob_out = _DATA_BLOB()
    if not _crypt32.CryptUnprotectData(
        ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)
    ):
        return ""
    try:
        return ctypes.string_at(blob_out.pbData, blob_out.cbData).decode(
            "utf-8", errors="replace"
        )
    finally:
        _kernel32.LocalFree(blob_out.pbData)
