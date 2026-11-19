"""
providers/gemini.py
Proveedor para Gemini (Google) - tiene un plan gratuito generoso.
"""

from typing import Dict, Any, Optional, List, Tuple

from .base import BaseProvider, post_with_retry


DEFAULT_INSTRUCTION = (
    "Esta es la pantalla actual. Decide si comentar algo siguiendo las reglas. "
    "Responde solo el JSON."
)


class GeminiProvider(BaseProvider):
    """Proveedor de Gemini."""

    def analyze(
        self,
        image_bytes: bytes,
        context: Optional[List[Dict[str, str]]] = None,
        instruction: Optional[str] = None,
        system_prompt: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        if not self.api_key:
            raise ValueError("API Key de Gemini no configurada")

        import base64

        b64_image = base64.b64encode(image_bytes).decode("utf-8")

        system_text = self._personalize(system_prompt or self.system_prompt)
        history = self.context_text(context)

        parts = [{"text": system_text}]
        if history:
            parts.append({"text": history})
        parts.append({"text": instruction or DEFAULT_INSTRUCTION})
        parts.append(
            {
                "inline_data": {
                    "mime_type": "image/png",
                    "data": b64_image,
                }
            }
        )

        payload = {
            "contents": [{"parts": parts}],
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 400,
                "responseMimeType": "application/json",
            },
        }

        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )

        response = post_with_retry(url, json_payload=payload, timeout=30.0)
        data = response.json()

        try:
            text = data["candidates"][0]["content"]["parts"][0]["text"]
        except (KeyError, IndexError, TypeError):
            return None

        return self._parse_json(text)

    def test_connection(self) -> Tuple[bool, str]:
        if not self.api_key:
            return False, "Falta la API key."
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        payload = {
            "contents": [{"parts": [{"text": "ping"}]}],
            "generationConfig": {"maxOutputTokens": 1},
        }
        try:
            post_with_retry(url, json_payload=payload, timeout=20.0, max_retries=2)
        except Exception as exc:
            return False, str(exc)
        return True, f"Conexión OK con {self.model}."
