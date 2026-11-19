"""
providers/openai_compat.py
Base para proveedores compatibles con la API de Chat Completions de OpenAI.
"""

import base64
from typing import Dict, Any, Optional, List, Tuple

from .base import BaseProvider, post_with_retry


DEFAULT_INSTRUCTION = (
    "Esta es la pantalla actual. Decide si comentar algo siguiendo las reglas. "
    "Responde solo el JSON."
)


class OpenAICompatProvider(BaseProvider):
    """Proveedor genérico compatible con /chat/completions."""

    api_url = ""
    extra_headers: Dict[str, str] = {}
    supports_json_mode = True

    def analyze(
        self,
        image_bytes: bytes,
        context: Optional[List[Dict[str, str]]] = None,
        instruction: Optional[str] = None,
        system_prompt: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        if not self.api_key:
            raise ValueError(f"API Key de {self.__class__.__name__} no configurada")

        b64_image = base64.b64encode(image_bytes).decode("utf-8")

        content = []
        history = self.context_text(context)
        if history:
            content.append({"type": "text", "text": history})
        content.append({"type": "text", "text": instruction or DEFAULT_INSTRUCTION})
        content.append(
            {
                "type": "image_url",
                "image_url": {"url": f"data:image/png;base64,{b64_image}"},
            }
        )

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": self._personalize(system_prompt or self.system_prompt),
                },
                {"role": "user", "content": content},
            ],
            "max_tokens": 400,
            "temperature": 0.7,
        }
        if self.supports_json_mode:
            payload["response_format"] = {"type": "json_object"}

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            **self.extra_headers,
        }

        response = post_with_retry(
            self.api_url, headers=headers, json_payload=payload, timeout=30.0
        )
        data = response.json()

        try:
            message = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            return None

        if isinstance(message, list):
            text = "".join(
                part.get("text", "") for part in message if isinstance(part, dict)
            )
        else:
            text = message or ""

        return self._parse_json(text)

    def test_connection(self) -> Tuple[bool, str]:
        if not self.api_key:
            return False, "Falta la API key."
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            **self.extra_headers,
        }
        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": "ping"}],
            "max_tokens": 1,
        }
        try:
            post_with_retry(
                self.api_url,
                headers=headers,
                json_payload=payload,
                timeout=20.0,
                max_retries=2,
            )
        except Exception as exc:
            return False, str(exc)
        return True, f"Conexión OK con {self.model}."
