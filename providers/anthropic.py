"""
providers/anthropic.py
Proveedor para Claude (Anthropic).
"""

import base64
from typing import Any

from .base import BaseProvider, post_with_retry

DEFAULT_INSTRUCTION = "Esta es la pantalla actual. Decide si comentar algo. Responde solo el JSON."


class AnthropicProvider(BaseProvider):
    def analyze(
        self,
        image_bytes: bytes,
        context: list[dict[str, str]] | None = None,
        instruction: str | None = None,
        system_prompt: str | None = None,
    ) -> dict[str, Any] | None:
        if not self.api_key:
            raise ValueError("API Key de Anthropic no configurada")

        b64_image = base64.b64encode(image_bytes).decode("utf-8")

        content = []
        history = self.context_text(context)
        if history:
            content.append({"type": "text", "text": history})
        content.append({"type": "text", "text": instruction or DEFAULT_INSTRUCTION})
        content.append(
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": "image/png",
                    "data": b64_image,
                },
            }
        )

        response = post_with_retry(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json_payload={
                "model": self.model,
                "max_tokens": 400,
                "system": self._personalize(system_prompt or self.system_prompt),
                "messages": [{"role": "user", "content": content}],
            },
            timeout=30.0,
        )
        data = response.json()

        text = "".join(
            block.get("text", "")
            for block in data.get("content", [])
            if block.get("type") == "text"
        )
        return self._parse_json(text)

    def test_connection(self) -> tuple[bool, str]:
        if not self.api_key:
            return False, "Falta la API key."
        try:
            post_with_retry(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json_payload={
                    "model": self.model,
                    "max_tokens": 1,
                    "messages": [{"role": "user", "content": "ping"}],
                },
                timeout=20.0,
                max_retries=2,
            )
        except Exception as exc:
            return False, str(exc)
        return True, f"Conexión OK con {self.model}."
