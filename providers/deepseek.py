"""
providers/deepseek.py
Proveedor para DeepSeek (API compatible con OpenAI, con visión en deepseek-flash).
"""

from .openai_compat import OpenAICompatProvider


class DeepSeekProvider(OpenAICompatProvider):
    api_url = "https://api.deepseek.com/chat/completions"
    supports_json_mode = True
