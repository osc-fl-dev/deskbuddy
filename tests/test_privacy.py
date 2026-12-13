"""Tests del gate de privacidad (sin depender de Tesseract ni de la ventana real)."""

from PIL import Image

import utils.security as security


def _img():
    return Image.new("RGB", (32, 32), "white")


def test_allowed_when_clean(monkeypatch):
    monkeypatch.setattr(
        security, "get_active_window_details", lambda: ("Visual Studio Code", "Code.exe", 0)
    )
    monkeypatch.setattr(security, "ocr_text", lambda img, languages="spa+eng": "hola mundo")

    gate = security.PrivacyGate(
        {
            "privacy_enabled": True,
            "blocked_apps": ["Banco"],
            "blocked_processes": ["keepass.exe"],
            "blocked_keywords": ["password"],
        }
    )
    allowed, reason = gate.check(_img())
    assert allowed is True
    assert reason == ""


def test_blocked_window_title(monkeypatch):
    monkeypatch.setattr(
        security, "get_active_window_details", lambda: ("Banco Galicia - Chrome", "chrome.exe", 0)
    )
    monkeypatch.setattr(security, "ocr_text", lambda img, languages="spa+eng": "")

    gate = security.PrivacyGate(
        {
            "privacy_enabled": True,
            "blocked_apps": ["Banco"],
            "blocked_processes": [],
            "blocked_keywords": [],
        }
    )
    allowed, reason = gate.check(_img())
    assert allowed is False
    assert "Ventana bloqueada" in reason


def test_blocked_process(monkeypatch):
    monkeypatch.setattr(security, "get_active_window_details", lambda: ("Algo", "KeePass.exe", 0))
    monkeypatch.setattr(security, "ocr_text", lambda img, languages="spa+eng": "")

    gate = security.PrivacyGate(
        {
            "privacy_enabled": True,
            "blocked_apps": [],
            "blocked_processes": ["keepass.exe"],
            "blocked_keywords": [],
        }
    )
    allowed, reason = gate.check(_img())
    assert allowed is False
    assert "Proceso bloqueado" in reason


def test_blocked_keyword(monkeypatch):
    monkeypatch.setattr(security, "get_active_window_details", lambda: ("Chrome", "chrome.exe", 0))
    monkeypatch.setattr(
        security, "ocr_text", lambda img, languages="spa+eng": "ingresa tu contraseña"
    )

    gate = security.PrivacyGate(
        {
            "privacy_enabled": True,
            "blocked_apps": [],
            "blocked_processes": [],
            "blocked_keywords": ["contraseña"],
        }
    )
    allowed, reason = gate.check(_img())
    assert allowed is False
    assert "Palabra sensible" in reason


def test_blocked_url(monkeypatch):
    monkeypatch.setattr(
        security,
        "get_active_window_details",
        lambda: ("Mi cuenta - Brave", "brave.exe", 1234),
    )
    monkeypatch.setattr(
        security,
        "get_browser_url",
        lambda hwnd, process, force=False: "https://mybank.com/account",
    )
    monkeypatch.setattr(security, "ocr_text", lambda img, languages="spa+eng": "")

    gate = security.PrivacyGate(
        {
            "privacy_enabled": True,
            "blocked_apps": [],
            "blocked_processes": [],
            "blocked_keywords": ["bank"],
        }
    )
    allowed, reason = gate.check(_img())
    assert allowed is False
    assert "URL bloqueada" in reason


def test_disabled_privacy_allows_everything(monkeypatch):
    monkeypatch.setattr(security, "get_active_window_details", lambda: ("Banco", "keepass.exe", 0))
    monkeypatch.setattr(security, "ocr_text", lambda img, languages="spa+eng": "password")

    gate = security.PrivacyGate({"privacy_enabled": False})
    allowed, reason = gate.check(_img())
    assert allowed is True
    assert reason == ""
