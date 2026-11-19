"""
providers/grok.py
Proveedor para Grok (xAI). Usa el endpoint compatible con OpenAI.
"""

from .openai_compat import OpenAICompatProvider


class GrokProvider(OpenAICompatProvider):
    api_url = "https://api.x.ai/v1/chat/completions"
    supports_json_mode = True
