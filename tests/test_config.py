"""Tests básicos de configuración y utilidades de proveedores."""

import json
import os

import pytest

import config
from providers.base import clean_json_text, format_context


def test_clean_json_text():
    raw = '```json\n{"hablar": false}\n```'
    assert clean_json_text(raw) == '{"hablar": false}'
    assert clean_json_text("  plain  ") == "plain"


def test_format_context():
    context = [
        {"role": "assistant", "content": "hola"},
        {"role": "user", "content": "qué ves"},
    ]
    text = format_context(context)
    assert "Asistente: hola" in text
    assert "Usuario: qué ves" in text


def test_load_config_migrates_removed_provider(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    path.write_text(
        json.dumps({"provider": "legacy-local", "model": "old-model"}),
        encoding="utf-8",
    )
    monkeypatch.setattr(config, "CONFIG_PATH", str(path))

    loaded = config.load_config()
    assert loaded["provider"] == "deepseek"
    assert loaded["model"] == "deepseek-flash"


def test_provider_info_has_vision():
    for name in ["deepseek", "openrouter", "gemini", "grok", "anthropic"]:
        info = config.get_provider_config(name)
        assert info["vision"] is True
        assert info["needs_key"] is True


def test_save_and_load_roundtrip(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    monkeypatch.setattr(config, "CONFIG_PATH", str(path))

    cfg = config.load_config()
    cfg["user_name"] = "Test"
    config.save_config(cfg)

    reloaded = config.load_config()
    assert reloaded["user_name"] == "Test"


def test_old_plaintext_api_key_still_loads(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"api_key": "vieja-key"}), encoding="utf-8")
    monkeypatch.setattr(config, "CONFIG_PATH", str(path))

    assert config.load_config()["api_key"] == "vieja-key"


@pytest.mark.skipif(os.name != "nt", reason="DPAPI solo existe en Windows")
def test_api_key_encrypted_on_disk(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    monkeypatch.setattr(config, "CONFIG_PATH", str(path))

    cfg = config.load_config()
    cfg["api_key"] = "sk-secreto-123"
    config.save_config(cfg)

    raw = path.read_text(encoding="utf-8")
    assert "sk-secreto-123" not in raw
    assert "api_key_enc" in raw
    assert config.load_config()["api_key"] == "sk-secreto-123"


def test_load_config_invalid_json_returns_defaults(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    path.write_text("{", encoding="utf-8")
    monkeypatch.setattr(config, "CONFIG_PATH", str(path))

    assert config.load_config()["provider"] == config.FALLBACK_PROVIDER


def test_load_config_oserror_returns_defaults(monkeypatch):
    monkeypatch.setattr(config.os.path, "exists", lambda _path: True)
    monkeypatch.setattr(
        "builtins.open",
        lambda *args, **kwargs: (_ for _ in ()).throw(OSError("boom")),
    )

    assert config.load_config()["provider"] == config.FALLBACK_PROVIDER


def test_migrate_invalid_monitor(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    path.write_text(json.dumps({"monitor": "todos"}), encoding="utf-8")
    monkeypatch.setattr(config, "CONFIG_PATH", str(path))

    assert config.load_config()["monitor"] == 0


def test_provider_readiness():
    assert config.is_provider_ready({"provider": "desconocido", "api_key": "k"}) is False
    assert config.is_provider_ready({"provider": "deepseek", "api_key": ""}) is False
    assert config.is_provider_ready({"provider": "deepseek", "api_key": "k"}) is True
    assert config.provider_needs_key("desconocido") is True


def test_apply_provider_defaults():
    cfg = config.apply_provider_defaults({"provider": "gemini", "model": "viejo"})

    assert cfg["model"] == config.PROVIDERS["gemini"]["default_model"]


def test_save_config_creates_directory(tmp_path, monkeypatch):
    path = tmp_path / "nested" / "config.json"
    monkeypatch.setattr(config, "CONFIG_PATH", str(path))

    config.save_config(config.load_config())

    assert path.exists()


def test_save_config_empty_api_key(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    monkeypatch.setattr(config, "CONFIG_PATH", str(path))
    cfg = config.load_config()
    cfg["api_key"] = ""

    config.save_config(cfg)

    saved = json.loads(path.read_text(encoding="utf-8"))
    assert saved["api_key"] == ""
    assert "api_key_enc" not in saved
