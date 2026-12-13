"""Tests de detección y validación de URLs del navegador."""

from utils.browser_url import (
    _is_address_bar,
    is_browser_process,
    looks_like_url,
    normalize_url,
    url_matches_keywords,
)


class FakeControl:
    def __init__(self, name="", automation_id="", class_name=""):
        self.Name = name
        self.AutomationId = automation_id
        self.ClassName = class_name


def test_is_address_bar_detects_firefox_and_chromium_ids():
    assert _is_address_bar(FakeControl(automation_id="urlbar-input"))
    assert _is_address_bar(
        FakeControl(automation_id="view_1012", class_name="BraveOmniboxViewViews")
    )
    assert _is_address_bar(FakeControl(name="Barra de direcciones y de búsqueda"))
    assert not _is_address_bar(FakeControl(name="Buscar en la página", automation_id="find-input"))


def test_is_browser_process():
    assert is_browser_process("brave.exe")
    assert is_browser_process("MSEDGE.EXE")
    assert not is_browser_process("code.exe")
    assert not is_browser_process("")


def test_looks_like_url_accepts_domains_and_schemes():
    assert looks_like_url("https://example.com/login")
    assert looks_like_url("http://localhost:8000")
    assert looks_like_url("youtube.com/watch?v=abc")
    assert looks_like_url("sub.domain.co.uk/path?q=1")


def test_looks_like_url_rejects_search_text():
    assert not looks_like_url("")
    assert not looks_like_url("hola mundo")
    assert not looks_like_url("como hacer una torta")
    assert not looks_like_url("archivo.txt")
    assert not looks_like_url("https://example.com/con espacios")


def test_normalize_url_adds_scheme():
    assert normalize_url("example.com/login") == "https://example.com/login"
    assert normalize_url("https://example.com") == "https://example.com"
    assert normalize_url("view-source:https://x.com") == "view-source:https://x.com"


def test_url_matches_keywords():
    keywords = ["bank", "paypal", "login"]
    assert url_matches_keywords("https://mybank.com/account", keywords) == "bank"
    assert url_matches_keywords("https://example.com", keywords) is None
    assert url_matches_keywords(None, keywords) is None
