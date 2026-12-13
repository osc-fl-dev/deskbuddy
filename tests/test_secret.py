"""Tests del cifrado de la API key con DPAPI."""

import os

import pytest

from utils import secret


@pytest.mark.skipif(os.name != "nt", reason="DPAPI solo existe en Windows")
def test_protect_unprotect_roundtrip():
    token = secret.protect("sk-secreto-123")

    assert token
    assert "sk-secreto-123" not in token
    assert secret.unprotect(token) == "sk-secreto-123"


def test_protect_empty_and_unprotect_invalid():
    assert secret.protect("") == ""
    assert secret.unprotect("") == ""
    assert secret.unprotect("no-es-una-firma-valida") == ""
