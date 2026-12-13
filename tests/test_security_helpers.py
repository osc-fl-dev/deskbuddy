"""Tests de detección de Tesseract y helpers del gate de privacidad."""

import os

import pytest
from PIL import Image

import utils.security as security


def _img():
    return Image.new("RGB", (64, 32), "white")


def test_bundled_tesseract_candidate(monkeypatch, tmp_path):
    exe = tmp_path / "DeskBuddy.exe"
    exe.write_bytes(b"")
    tesseract = tmp_path / "Tesseract-OCR" / "tesseract.exe"
    tesseract.parent.mkdir()
    tesseract.write_bytes(b"")

    monkeypatch.setattr(security.sys, "executable", str(exe))

    assert str(tesseract) in security._tesseract_candidates()


def test_set_tessdata_prefix(monkeypatch, tmp_path):
    tesseract = tmp_path / "Tesseract-OCR" / "tesseract.exe"
    tesseract.parent.mkdir()
    tesseract.write_bytes(b"")
    tessdata = tesseract.parent / "tessdata"
    tessdata.mkdir()
    monkeypatch.delenv("TESSDATA_PREFIX", raising=False)

    security._set_tessdata_prefix(str(tesseract))

    assert os.environ["TESSDATA_PREFIX"] == str(tessdata)


def test_set_tessdata_prefix_respects_existing_value(monkeypatch, tmp_path):
    tesseract = tmp_path / "Tesseract-OCR" / "tesseract.exe"
    tesseract.parent.mkdir()
    tesseract.write_bytes(b"")
    (tesseract.parent / "tessdata").mkdir()
    monkeypatch.setenv("TESSDATA_PREFIX", "existente")

    security._set_tessdata_prefix(str(tesseract))

    assert os.environ["TESSDATA_PREFIX"] == "existente"


def test_set_tessdata_prefix_ignores_relative_command(monkeypatch):
    monkeypatch.delenv("TESSDATA_PREFIX", raising=False)

    security._set_tessdata_prefix("tesseract")

    assert "TESSDATA_PREFIX" not in os.environ


@pytest.mark.skipif(security.pytesseract is None, reason="pytesseract no instalado")
def test_configure_tesseract_uses_bundled_binary(monkeypatch, tmp_path):
    exe = tmp_path / "DeskBuddy.exe"
    exe.write_bytes(b"")
    tesseract = tmp_path / "Tesseract-OCR" / "tesseract.exe"
    tesseract.parent.mkdir()
    tesseract.write_bytes(b"")
    (tesseract.parent / "tessdata").mkdir()
    monkeypatch.setattr(security.sys, "executable", str(exe))
    monkeypatch.setattr(security.shutil, "which", lambda _name: None)
    monkeypatch.setattr(security.pytesseract.pytesseract, "tesseract_cmd", "")
    monkeypatch.delenv("TESSDATA_PREFIX", raising=False)

    security._configure_tesseract()

    assert security.pytesseract.pytesseract.tesseract_cmd == str(tesseract)
    assert os.environ["TESSDATA_PREFIX"] == str(tesseract.parent / "tessdata")


@pytest.mark.skipif(security.pytesseract is None, reason="pytesseract no instalado")
def test_configure_tesseract_without_pytesseract(monkeypatch):
    monkeypatch.setattr(security, "pytesseract", None)

    security._configure_tesseract()


@pytest.mark.skipif(security.pytesseract is None, reason="pytesseract no instalado")
def test_ocr_text_falls_back_to_english(monkeypatch):
    calls = []

    def fake_image_to_string(_image, lang):
        calls.append(lang)
        if lang == "spa+eng":
            raise RuntimeError("spa no instalado")
        return "HOLA"

    monkeypatch.setattr(security, "_tesseract_ok", lambda: True)
    monkeypatch.setattr(security.pytesseract, "image_to_string", fake_image_to_string)

    assert security.ocr_text(_img(), "spa+eng") == "hola"
    assert calls == ["spa+eng", "eng"]


def test_tesseract_status_unavailable(monkeypatch):
    monkeypatch.setattr(security, "_tesseract_ok", lambda: False)

    available, message = security.tesseract_status()

    assert available is False
    assert "Tesseract" in message


def test_window_helpers(monkeypatch):
    monkeypatch.setattr(security, "get_active_window_details", lambda: ("Titulo", "app.exe", 42))

    assert security.get_active_window_info() == ("Titulo", "app.exe")
    assert security.get_active_window_title() == "Titulo"


def test_privacy_gate_uses_default_blocked_app(monkeypatch):
    monkeypatch.setattr(security, "get_active_window_details", lambda: ("Banco Galicia", "", 0))
    monkeypatch.setattr(security, "ocr_text", lambda _img, languages="spa+eng": "")

    allowed, reason = security.PrivacyGate().check(_img())

    assert allowed is False
    assert "Ventana bloqueada" in reason


def test_privacy_gate_update_config(monkeypatch):
    monkeypatch.setattr(security, "get_active_window_details", lambda: ("Chrome", "chrome.exe", 0))
    monkeypatch.setattr(security, "ocr_text", lambda _img, languages="spa+eng": "")

    gate = security.PrivacyGate({"privacy_enabled": False})
    gate.update_config(
        {
            "privacy_enabled": True,
            "blocked_apps": ["Chrome"],
            "blocked_processes": [],
            "blocked_keywords": [],
        }
    )

    assert gate.config["blocked_apps"] == ["Chrome"]
    allowed, reason = gate.check(_img())
    assert allowed is False
    assert "Chrome" in reason


def test_is_sensitive_content(monkeypatch):
    monkeypatch.setattr(security, "get_active_window_details", lambda: ("Banco", "", 0))
    monkeypatch.setattr(security, "ocr_text", lambda _img, languages="spa+eng": "")

    assert security.is_sensitive_content(_img()) is True
