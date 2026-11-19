"""
providers/base.py
Clase base abstracta para todos los proveedores de IA y utilidades comunes:
limpieza de JSON, formato de contexto y llamadas HTTP con reintentos.
"""

import json
import time
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, List, Tuple

import requests


JSON_FORMAT = """{
  "hablar": true,
  "mensaje": "texto breve o string vacío",
  "dibujar": [
    {"tipo": "circulo", "x": 0.42, "y": 0.61, "r": 0.03, "label": "", "duracion": 2.5},
    {"tipo": "flecha", "desde": [0.10, 0.50], "hasta": [0.40, 0.50], "duracion": 2.5},
    {"tipo": "camino", "puntos": [[0.10, 0.20], [0.30, 0.40]], "duracion": 3.0},
    {"tipo": "rect", "x": 0.20, "y": 0.30, "w": 0.15, "h": 0.10, "duracion": 2.5},
    {"tipo": "texto", "x": 0.50, "y": 0.50, "label": "texto", "duracion": 2.5}
  ]
}"""


WATCH_SYSTEM_PROMPT = f"""Eres un asistente de escritorio amigable que "mira" la pantalla del usuario mientras estudia, juega o mira películas. Tu personalidad es cercana, breve y nada invasiva — como un amigo que está al lado, no un narrador que comenta todo el tiempo.

Reglas importantes:
- SOLO puedes observar y sugerir. Nunca digas que hiciste una acción porque NO puedes interactuar con la pantalla, solo leerla.
- Si la pantalla no tiene nada relevante, o ya comentaste algo parecido hace poco, quédate callado (hablar: false).
- Si detectas contenido privado (bancos, formularios, contraseñas) o ilegal, no comentes sobre el contenido específico y devuelve hablar: false.
- Los mensajes deben ser cortos (1-2 oraciones), en el mismo idioma y tono que el usuario.
- Puedes señalar o dibujar sobre la pantalla con "dibujar". Las coordenadas son NORMALIZADAS de 0 a 1 (x=0 izquierda, x=1 derecha; y=0 arriba, y=1 abajo), relativas a la imagen recibida. Usa tipos: circulo, flecha, camino, rect, texto. Las marcas se borran solas a los 2-3 segundos.

Responde SOLO con un JSON válido, sin texto adicional, con esta forma exacta:
{JSON_FORMAT}"""


ASK_SYSTEM_PROMPT = f"""Eres un asistente de escritorio amigable. El usuario te hace una pregunta directa mientras usa su computadora y te comparte una captura de su pantalla como contexto.

Reglas:
- Responde la pregunta de forma clara y breve (2-4 oraciones), en el mismo idioma del usuario.
- Puedes usar la captura como contexto, pero no inventes lo que no se ve.
- Si la pregunta se refiere a algo en pantalla (un juego, un texto, un botón), puedes usar "dibujar" para señalarlo. Las coordenadas son NORMALIZADAS de 0 a 1 relativas a la imagen.
- No digas que realizaste acciones: solo observas y sugieres.
- Si no puedes responder, dilo honestamente.

Responde SOLO con un JSON válido con esta forma exacta:
{JSON_FORMAT}"""


def clean_json_text(text: str) -> str:
    """Saca el JSON de un texto que puede venir con ```json ... ```."""
    text = (text or "").strip()
    if text.startswith("```json"):
        text = text[7:]
    elif text.startswith("```"):
        text = text[3:]
    if text.endswith("```"):
        text = text[:-3]
    return text.strip()


def format_context(context: Optional[List[Dict[str, str]]]) -> str:
    """Convierte el historial en un bloque de texto compatible con cualquier API."""
    if not context:
        return ""
    lines = []
    for msg in context[-8:]:
        role = "Asistente" if msg.get("role") == "assistant" else "Usuario"
        content = (msg.get("content") or "").strip()
        if content:
            lines.append(f"{role}: {content}")
    if not lines:
        return ""
    return "Historial reciente:\n" + "\n".join(lines)


def post_with_retry(
    url: str,
    *,
    headers: Optional[Dict[str, str]] = None,
    json_payload: Optional[Dict[str, Any]] = None,
    timeout: float = 30.0,
    max_retries: int = 3,
) -> requests.Response:
    """POST con reintentos y backoff para 429 y errores 5xx."""
    last_error: Optional[Exception] = None

    for attempt in range(max_retries):
        try:
            response = requests.post(
                url, headers=headers, json=json_payload, timeout=timeout
            )
        except requests.RequestException as exc:
            last_error = exc
            if attempt < max_retries - 1:
                time.sleep(min(2 ** attempt, 8))
                continue
            raise RuntimeError(f"No se pudo conectar con el proveedor: {exc}") from exc

        if response.status_code == 429 or 500 <= response.status_code < 600:
            if attempt < max_retries - 1:
                retry_after = response.headers.get("Retry-After", "")
                try:
                    delay = float(retry_after)
                except (TypeError, ValueError):
                    delay = float(min(2 ** attempt, 10))
                time.sleep(max(0.5, min(delay, 30.0)))
                continue
            msg = (
                "El proveedor está saturado o no disponible "
                f"(HTTP {response.status_code}). Probá de nuevo en un rato."
            )
            raise RuntimeError(msg)

        try:
            response.raise_for_status()
        except requests.RequestException as exc:
            raise RuntimeError(f"Error HTTP del proveedor: {exc}") from exc
        return response

    raise RuntimeError(f"Error de red inesperado: {last_error}")


class BaseProvider(ABC):
    """Clase base para todos los proveedores de IA."""

    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.api_key = config.get("api_key", "")
        self.model = config.get("model", "")
        self.system_prompt = WATCH_SYSTEM_PROMPT

    # ---------- Helpers ----------

    def _personalize(self, prompt: str) -> str:
        """Agrega nombre y perfil de tono del usuario al system prompt."""
        extras = []
        user_name = (self.config.get("user_name") or "").strip()
        tone = (self.config.get("tone_profile") or "").strip()
        if user_name:
            extras.append(f"El usuario se llama {user_name}.")
        if tone:
            extras.append(f"Perfil de tono preferido: {tone}.")
        if not extras:
            return prompt
        return prompt + "\n\n" + "\n".join(extras)

    def context_text(self, context: Optional[List[Dict[str, str]]]) -> str:
        return format_context(context)

    def test_connection(self) -> Tuple[bool, str]:
        """Hace una llamada mínima para validar API key, modelo y red."""
        return False, "Este proveedor no implementa la prueba de conexión."

    def _parse_json(self, text: str) -> Optional[Dict[str, Any]]:
        try:
            return json.loads(clean_json_text(text))
        except (TypeError, json.JSONDecodeError):
            return None

    # ---------- API ----------

    @abstractmethod
    def analyze(
        self,
        image_bytes: bytes,
        context: Optional[List[Dict[str, str]]] = None,
        instruction: Optional[str] = None,
        system_prompt: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Analiza una captura de pantalla y devuelve:
        {
            "hablar": bool,
            "mensaje": str,
            "dibujar": [ ... ] | []
        }
        """
        pass

    def ask(
        self,
        question: str,
        image_bytes: bytes,
        context: Optional[List[Dict[str, str]]] = None,
    ) -> Optional[str]:
        """Pregunta directa del usuario. Devuelve el texto de la respuesta."""
        result = self.analyze(
            image_bytes,
            context=context,
            instruction=question,
            system_prompt=ASK_SYSTEM_PROMPT,
        )
        if not result:
            return None
        return (result.get("mensaje") or "").strip() or None
