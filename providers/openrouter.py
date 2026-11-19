"""
providers/openrouter.py
Proveedor para OpenRouter (acceso a múltiples modelos, varios gratuitos).
"""

from .openai_compat import OpenAICompatProvider


class OpenRouterProvider(OpenAICompatProvider):
    api_url = "https://openrouter.ai/api/v1/chat/completions"
    supports_json_mode = True
    extra_headers = {
        "HTTP-Referer": "https://deskbuddy.app",
        "X-Title": "DeskBuddy",
    }
