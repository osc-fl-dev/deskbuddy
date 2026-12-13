"""
providers/__init__.py
Factory para crear proveedores.
"""

from typing import Any

from .anthropic import AnthropicProvider
from .base import BaseProvider
from .deepseek import DeepSeekProvider
from .gemini import GeminiProvider
from .grok import GrokProvider
from .openrouter import OpenRouterProvider

PROVIDER_CLASSES = {
    "deepseek": DeepSeekProvider,
    "openrouter": OpenRouterProvider,
    "gemini": GeminiProvider,
    "grok": GrokProvider,
    "anthropic": AnthropicProvider,
}


def get_provider(provider_name: str, config: dict[str, Any]) -> BaseProvider:
    """Factory: devuelve la instancia del proveedor solicitado."""
    provider_class = PROVIDER_CLASSES.get(provider_name)
    if not provider_class:
        raise ValueError(f"Proveedor no soportado: {provider_name}")
    return provider_class(config)
