"""Tests de proveedores: payload, personalización y reintentos HTTP."""

import pytest

import providers.base as base
import providers.openai_compat as openai_compat
from providers.base import post_with_retry
from providers.deepseek import DeepSeekProvider
from providers.grok import GrokProvider


class FakeResponse:
    def __init__(self, status_code=200, payload=None, headers=None):
        self.status_code = status_code
        self._payload = payload or {}
        self.headers = headers or {}

    def json(self):
        return self._payload

    def raise_for_status(self):
        if self.status_code >= 400:
            raise base.requests.HTTPError(f"HTTP {self.status_code}")


def _patch_post(monkeypatch, response):
    captured = {}

    def fake_post(url, *, headers=None, json_payload=None, timeout=30.0, max_retries=3):
        captured.update(
            url=url,
            headers=headers,
            payload=json_payload,
            timeout=timeout,
        )
        return response

    monkeypatch.setattr(openai_compat, "post_with_retry", fake_post)
    return captured


def test_deepseek_payload_and_personalization(monkeypatch):
    captured = _patch_post(
        monkeypatch,
        FakeResponse(
            payload={"choices": [{"message": {"content": '{"hablar": true, "mensaje": "ok"}'}}]}
        ),
    )

    provider = DeepSeekProvider(
        {
            "api_key": "test-key",
            "model": "deepseek-flash",
            "user_name": "Ana",
            "tone_profile": "breve y cercano",
        }
    )
    result = provider.analyze(b"fake-png", context=[{"role": "assistant", "content": "hola"}])

    assert result["mensaje"] == "ok"
    assert captured["url"] == "https://api.deepseek.com/chat/completions"
    assert captured["payload"]["model"] == "deepseek-flash"

    system = captured["payload"]["messages"][0]["content"]
    assert "Ana" in system
    assert "breve y cercano" in system

    user_content = captured["payload"]["messages"][1]["content"]
    kinds = [part["type"] for part in user_content]
    assert "image_url" in kinds
    assert any("Historial reciente" in part.get("text", "") for part in user_content)


def test_grok_endpoint(monkeypatch):
    captured = _patch_post(
        monkeypatch,
        FakeResponse(
            payload={"choices": [{"message": {"content": '{"hablar": false, "mensaje": ""}'}}]}
        ),
    )

    provider = GrokProvider({"api_key": "k", "model": "grok-4.7"})
    result = provider.analyze(b"fake-png")

    assert result["hablar"] is False
    assert captured["url"] == "https://api.x.ai/v1/chat/completions"
    assert captured["payload"]["model"] == "grok-4.7"


def test_missing_api_key_raises():
    provider = DeepSeekProvider({"api_key": "", "model": "deepseek-flash"})
    with pytest.raises(ValueError):
        provider.analyze(b"fake-png")


def test_test_connection_ok(monkeypatch):
    captured = _patch_post(monkeypatch, FakeResponse(payload={}))

    provider = DeepSeekProvider({"api_key": "k", "model": "deepseek-flash"})
    ok, message = provider.test_connection()

    assert ok is True
    assert "deepseek-flash" in message
    assert captured["payload"]["max_tokens"] == 1
    assert "image_url" not in str(captured["payload"])


def test_test_connection_missing_key():
    provider = DeepSeekProvider({"api_key": "", "model": "deepseek-flash"})
    ok, message = provider.test_connection()

    assert ok is False
    assert "API key" in message


def test_post_with_retry_recovers_from_429(monkeypatch):
    responses = [FakeResponse(status_code=429), FakeResponse(status_code=200)]

    def fake_post(*args, **kwargs):
        return responses.pop(0)

    monkeypatch.setattr(base.requests, "post", fake_post)
    monkeypatch.setattr(base.time, "sleep", lambda _seconds: None)

    response = post_with_retry("https://example.test", json_payload={})
    assert response.status_code == 200
    assert responses == []


def test_post_with_retry_gives_up(monkeypatch):
    def fake_post(*args, **kwargs):
        return FakeResponse(status_code=429)

    monkeypatch.setattr(base.requests, "post", fake_post)
    monkeypatch.setattr(base.time, "sleep", lambda _seconds: None)

    with pytest.raises(RuntimeError):
        post_with_retry("https://example.test", json_payload={}, max_retries=2)
