"""
config.py
Gestión centralizada de la configuración del usuario.
Guarda en ~/.deskbuddy_config.json
"""

import json
import os
from typing import Any

from utils.secret import protect, unprotect

CONFIG_PATH = os.path.expanduser("~/.deskbuddy_config.json")

PROVIDERS: dict[str, dict[str, Any]] = {
    "deepseek": {
        "name": "DeepSeek",
        "api_url": "https://api.deepseek.com/chat/completions",
        "default_model": "deepseek-flash",
        "free": False,
        "vision": True,
        "needs_key": True,
    },
    "openrouter": {
        "name": "OpenRouter",
        "api_url": "https://openrouter.ai/api/v1/chat/completions",
        "default_model": "nvidia/nemotron-3.5-super-vl:free",
        "free": True,
        "vision": True,
        "needs_key": True,
    },
    "gemini": {
        "name": "Gemini (Google)",
        "api_url": "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent",
        "default_model": "gemini-2.5-flash",
        "free": True,
        "vision": True,
        "needs_key": True,
    },
    "grok": {
        "name": "Grok (xAI)",
        "api_url": "https://api.x.ai/v1/chat/completions",
        "default_model": "grok-4.7",
        "free": False,
        "vision": True,
        "needs_key": True,
    },
    "anthropic": {
        "name": "Claude (Anthropic)",
        "api_url": "https://api.anthropic.com/v1/messages",
        "default_model": "claude-sonnet-4-6",
        "free": False,
        "vision": True,
        "needs_key": True,
    },
}

FALLBACK_PROVIDER = "deepseek"

DEFAULT_CONFIG: dict[str, Any] = {
    "provider": FALLBACK_PROVIDER,
    "api_key": "",
    "model": PROVIDERS[FALLBACK_PROVIDER]["default_model"],
    "consent_given": False,
    "muted": False,
    "interval": 4.0,
    "tts_enabled": True,
    "show_markers": True,
    # Identidad y memoria
    "user_name": "",
    "tone_profile": "",
    "memory_enabled": True,
    # Privacidad
    "privacy_enabled": True,
    "blocked_apps": [
        "Banco",
        "Banking",
        "PayPal",
        "Mi cuenta",
        "My Account",
        "Contraseña",
        "Password",
        "1Password",
        "Bitwarden",
    ],
    "blocked_processes": [
        "keepass.exe",
        "1password.exe",
        "bitwarden.exe",
        "banking.exe",
    ],
    "blocked_keywords": [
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
    ],
    # Interacción
    "hotkey": "<ctrl>+<alt>+d",
    "stt_enabled": True,
    "stt_language": "es-ES",
    # Captura
    "monitor": 0,  # 0 = todas las pantallas, 1+ = monitor específico
    # Ritmo de comentarios
    "cooldown": 10.0,
    "block_notice_cooldown": 30.0,
}


def load_config() -> dict[str, Any]:
    """Carga la configuración desde el archivo JSON."""
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, encoding="utf-8") as f:
                saved = json.load(f)
                # Fusionar con defaults (por si añadimos nuevas claves)
                config = {**DEFAULT_CONFIG, **saved}
                _migrate(config)
                _decrypt_api_key(config)
                return config
        except (OSError, json.JSONDecodeError):
            pass
    return DEFAULT_CONFIG.copy()


def _migrate(config: dict[str, Any]) -> None:
    """Corrige configuraciones viejas con proveedores discontinuados."""
    provider = config.get("provider")
    if provider not in PROVIDERS:
        config["provider"] = FALLBACK_PROVIDER
        config["model"] = PROVIDERS[FALLBACK_PROVIDER]["default_model"]
    if not isinstance(config.get("monitor"), int):
        config["monitor"] = 0


def _decrypt_api_key(config: dict[str, Any]) -> None:
    """Descifra api_key_enc (DPAPI) y deja api_key en memoria."""
    token = config.pop("api_key_enc", "")
    if token:
        config["api_key"] = unprotect(token)


def save_config(config: dict[str, Any]) -> None:
    """Guarda la configuración; la API key queda cifrada con DPAPI."""
    payload = dict(config)
    api_key = (payload.pop("api_key", "") or "").strip()
    payload.pop("api_key_enc", None)

    token = protect(api_key) if api_key else ""
    if token:
        payload["api_key_enc"] = token
    else:
        # Fallback si DPAPI no está disponible (o el texto está vacío).
        payload["api_key"] = api_key

    directory = os.path.dirname(CONFIG_PATH)
    if directory:
        os.makedirs(directory, exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)


def get_provider_config(provider: str) -> dict[str, Any]:
    """Devuelve la configuración específica de un proveedor."""
    return PROVIDERS.get(provider, PROVIDERS[FALLBACK_PROVIDER])


def provider_needs_key(provider: str) -> bool:
    return bool(get_provider_config(provider).get("needs_key", True))


def is_provider_ready(config: dict[str, Any]) -> bool:
    """True si el proveedor elegido tiene todo lo necesario para usarse."""
    provider = config.get("provider", FALLBACK_PROVIDER)
    if provider not in PROVIDERS:
        return False
    return not (provider_needs_key(provider) and not config.get("api_key"))


def apply_provider_defaults(config: dict[str, Any]) -> dict[str, Any]:
    """Ajusta el modelo por defecto según el proveedor elegido."""
    provider = config.get("provider", FALLBACK_PROVIDER)
    config["model"] = get_provider_config(provider)["default_model"]
    return config
