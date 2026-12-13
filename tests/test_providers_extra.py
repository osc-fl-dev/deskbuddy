"""Tests adicionales de proveedores, reintentos y helpers de la clase base."""

import pytest

import providers.anthropic as anthropic
import providers.base as base
import providers.gemini as gemini
import providers.openai_compat as openai_compat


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


def test_gemini_analyze_payload_and_response(monkeypatch):
    captured = {}

    def fake_post(url, *, json_payload=None, timeout=30.0, max_retries=3):
        captured.update(url=url, payload=json_payload, timeout=timeout)
        return FakeResponse(
            payload={
                "candidates": [
                    {"content": {"parts": [{"text": '{"hablar": true, "mensaje": "ok"}'}]}}
                ]
            }
        )

    monkeypatch.setattr(gemini, "post_with_retry", fake_post)
    provider = gemini.GeminiProvider(
        {"api_key": "k", "model": "gemini-2.5-flash", "user_name": "Ana"}
    )

    result = provider.analyze(
        b"png", context=[{"role": "user", "content": "hola"}], instruction="pregunta"
    )

    assert result["mensaje"] == "ok"
    assert "key=k" in captured["url"]
    assert captured["timeout"] == 30.0
    parts = captured["payload"]["contents"][0]["parts"]
    assert "Ana" in parts[0]["text"]
    assert any(part.get("text") == "pregunta" for part in parts)
    assert parts[-1]["inline_data"]["mime_type"] == "image/png"


def test_gemini_invalid_response_returns_none(monkeypatch):
    monkeypatch.setattr(gemini, "post_with_retry", lambda *args, **kwargs: FakeResponse(payload={}))
    provider = gemini.GeminiProvider({"api_key": "k", "model": "gemini"})

    assert provider.analyze(b"png") is None


def test_gemini_missing_key_raises():
    provider = gemini.GeminiProvider({"api_key": "", "model": "gemini"})

    with pytest.raises(ValueError):
        provider.analyze(b"png")


def test_gemini_test_connection(monkeypatch):
    def fake_post(url, *, json_payload=None, timeout=20.0, max_retries=2):
        return FakeResponse()

    monkeypatch.setattr(gemini, "post_with_retry", fake_post)
    provider = gemini.GeminiProvider({"api_key": "k", "model": "gemini"})

    ok, message = provider.test_connection()

    assert ok is True
    assert "gemini" in message


def test_gemini_test_connection_error(monkeypatch):
    def fake_post(*args, **kwargs):
        raise RuntimeError("sin red")

    monkeypatch.setattr(gemini, "post_with_retry", fake_post)
    provider = gemini.GeminiProvider({"api_key": "k", "model": "gemini"})

    ok, message = provider.test_connection()

    assert ok is False
    assert "sin red" in message


def test_anthropic_analyze_payload_and_response(monkeypatch):
    captured = {}

    def fake_post(url, *, headers=None, json_payload=None, timeout=30.0, max_retries=3):
        captured.update(url=url, headers=headers, payload=json_payload)
        return FakeResponse(
            payload={"content": [{"type": "text", "text": '{"hablar": false, "mensaje": "ok"}'}]}
        )

    monkeypatch.setattr(anthropic, "post_with_retry", fake_post)
    provider = anthropic.AnthropicProvider({"api_key": "k", "model": "claude-sonnet-4-6"})

    result = provider.analyze(
        b"png",
        context=[{"role": "assistant", "content": "hola"}],
        instruction="pregunta",
        system_prompt="sistema",
    )

    assert result["mensaje"] == "ok"
    assert captured["url"] == "https://api.anthropic.com/v1/messages"
    assert captured["headers"]["x-api-key"] == "k"
    assert captured["payload"]["system"] == "sistema"
    content = captured["payload"]["messages"][0]["content"]
    assert content[0]["type"] == "text"
    assert content[-1]["type"] == "image"


def test_anthropic_invalid_response_returns_none(monkeypatch):
    monkeypatch.setattr(
        anthropic, "post_with_retry", lambda *args, **kwargs: FakeResponse(payload={"content": []})
    )
    provider = anthropic.AnthropicProvider({"api_key": "k", "model": "claude"})

    assert provider.analyze(b"png") is None


def test_anthropic_missing_key_raises():
    provider = anthropic.AnthropicProvider({"api_key": "", "model": "claude"})

    with pytest.raises(ValueError):
        provider.analyze(b"png")


def test_anthropic_test_connection_error(monkeypatch):
    def fake_post(*args, **kwargs):
        raise RuntimeError("sin red")

    monkeypatch.setattr(anthropic, "post_with_retry", fake_post)
    provider = anthropic.AnthropicProvider({"api_key": "k", "model": "claude"})

    ok, message = provider.test_connection()

    assert ok is False
    assert "sin red" in message


class DummyOpenAI(openai_compat.OpenAICompatProvider):
    api_url = "https://example.test/chat"


def test_openai_compat_list_content(monkeypatch):
    captured = {}

    def fake_post(url, *, headers=None, json_payload=None, timeout=30.0, max_retries=3):
        captured.update(url=url, headers=headers, payload=json_payload)
        return FakeResponse(
            payload={
                "choices": [
                    {"message": {"content": [{"text": '{"hablar": true, "mensaje": "ok"}'}]}}
                ]
            }
        )

    monkeypatch.setattr(openai_compat, "post_with_retry", fake_post)
    provider = DummyOpenAI({"api_key": "k", "model": "m"})

    result = provider.analyze(b"png")

    assert result["mensaje"] == "ok"
    assert captured["payload"]["response_format"] == {"type": "json_object"}
    assert captured["headers"]["Authorization"] == "Bearer k"


def test_openai_compat_without_json_mode(monkeypatch):
    captured = {}

    def fake_post(url, *, json_payload=None, timeout=30.0, max_retries=3, headers=None):
        captured["payload"] = json_payload
        return FakeResponse(payload={"choices": [{"message": {"content": "{}"}}]})

    monkeypatch.setattr(openai_compat, "post_with_retry", fake_post)
    provider = DummyOpenAI({"api_key": "k", "model": "m"})
    provider.supports_json_mode = False

    provider.analyze(b"png")

    assert "response_format" not in captured["payload"]


def test_openai_compat_invalid_response_returns_none(monkeypatch):
    monkeypatch.setattr(
        openai_compat, "post_with_retry", lambda *args, **kwargs: FakeResponse(payload={})
    )
    provider = DummyOpenAI({"api_key": "k", "model": "m"})

    assert provider.analyze(b"png") is None


def test_openai_compat_missing_key_raises():
    provider = DummyOpenAI({"api_key": "", "model": "m"})

    with pytest.raises(ValueError):
        provider.analyze(b"png")


def test_openai_compat_test_connection_error(monkeypatch):
    def fake_post(*args, **kwargs):
        raise RuntimeError("sin red")

    monkeypatch.setattr(openai_compat, "post_with_retry", fake_post)
    provider = DummyOpenAI({"api_key": "k", "model": "m"})

    ok, message = provider.test_connection()

    assert ok is False
    assert "sin red" in message


def test_format_context_empty_and_blank():
    assert base.format_context(None) == ""
    assert base.format_context([]) == ""
    assert base.format_context([{"role": "user", "content": "   "}]) == ""


def test_clean_json_text_plain_fence():
    assert base.clean_json_text("```\nhola\n```") == "hola"


class DummyProvider(base.BaseProvider):
    def analyze(self, image_bytes, context=None, instruction=None, system_prompt=None):
        return {"mensaje": "ok"}


def test_base_provider_helpers():
    provider = DummyProvider({})

    assert provider._personalize("prompt") == "prompt"
    assert provider._parse_json("no es json") is None
    assert provider.test_connection()[0] is False
    assert provider.ask("pregunta", b"png") == "ok"


def test_post_with_retry_retries_request_exception(monkeypatch):
    responses = [base.requests.RequestException("boom"), FakeResponse()]

    def fake_post(*args, **kwargs):
        item = responses.pop(0)
        if isinstance(item, Exception):
            raise item
        return item

    monkeypatch.setattr(base.requests, "post", fake_post)
    monkeypatch.setattr(base.time, "sleep", lambda _seconds: None)

    response = base.post_with_retry("https://example.test", json_payload={})

    assert response.status_code == 200
    assert responses == []


def test_post_with_retry_request_exception_exhausted(monkeypatch):
    def fake_post(*args, **kwargs):
        raise base.requests.RequestException("boom")

    monkeypatch.setattr(base.requests, "post", fake_post)
    monkeypatch.setattr(base.time, "sleep", lambda _seconds: None)

    with pytest.raises(RuntimeError):
        base.post_with_retry("https://example.test", json_payload={}, max_retries=2)


def test_post_with_retry_honors_retry_after(monkeypatch):
    responses = [
        FakeResponse(status_code=503, headers={"Retry-After": "7"}),
        FakeResponse(status_code=200),
    ]
    sleeps = []

    def fake_post(*args, **kwargs):
        return responses.pop(0)

    monkeypatch.setattr(base.requests, "post", fake_post)
    monkeypatch.setattr(base.time, "sleep", sleeps.append)

    response = base.post_with_retry("https://example.test", json_payload={})

    assert response.status_code == 200
    assert sleeps == [7.0]


def test_post_with_retry_invalid_retry_after(monkeypatch):
    responses = [
        FakeResponse(status_code=503, headers={"Retry-After": "pronto"}),
        FakeResponse(status_code=200),
    ]
    sleeps = []

    def fake_post(*args, **kwargs):
        return responses.pop(0)

    monkeypatch.setattr(base.requests, "post", fake_post)
    monkeypatch.setattr(base.time, "sleep", sleeps.append)

    response = base.post_with_retry("https://example.test", json_payload={})

    assert response.status_code == 200
    assert sleeps == [1.0]


def test_post_with_retry_5xx_exhausted(monkeypatch):
    def fake_post(*args, **kwargs):
        return FakeResponse(status_code=503)

    monkeypatch.setattr(base.requests, "post", fake_post)
    monkeypatch.setattr(base.time, "sleep", lambda _seconds: None)

    with pytest.raises(RuntimeError, match="saturado"):
        base.post_with_retry("https://example.test", json_payload={}, max_retries=2)


def test_post_with_retry_4xx_raises(monkeypatch):
    monkeypatch.setattr(
        base.requests, "post", lambda *args, **kwargs: FakeResponse(status_code=400)
    )

    with pytest.raises(RuntimeError, match="Error HTTP"):
        base.post_with_retry("https://example.test", json_payload={})
