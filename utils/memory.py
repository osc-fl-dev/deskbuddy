"""
utils/memory.py
Memoria de sesión persistente: guarda un historial corto de conversación entre
ejecuciones para que el asistente mantenga el tono y el contexto.
"""

import json
import os
import re
import tempfile
from typing import Any

MEMORY_PATH = os.path.expanduser("~/.deskbuddy_memory.json")
MAX_MESSAGES = 12

_VOSEO_WORDS = {
    "vos",
    "tenes",
    "sabes",
    "queres",
    "podes",
    "haces",
    "mira",
    "decime",
    "dale",
    "anda",
    "veni",
    "fijate",
    "escuchame",
    "contame",
    "mostrame",
}
_INFORMAL_WORDS = {
    "che",
    "loco",
    "bro",
    "amigo",
    "capo",
    "genio",
    "jaja",
    "jajaja",
    "obvio",
    "buenisimo",
    "copado",
    "tranqui",
    "dale",
}
_FORMAL_WORDS = {
    "usted",
    "ustedes",
    "disculpe",
    "estimado",
    "estimada",
    "cordialmente",
    "por favor",
    "seria posible",
    "le agradezco",
}


def _default_memory() -> dict[str, Any]:
    return {"context": []}


def load_memory() -> dict[str, Any]:
    if not os.path.exists(MEMORY_PATH):
        return _default_memory()
    try:
        with open(MEMORY_PATH, encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            return _default_memory()
        context = data.get("context") or []
        if not isinstance(context, list):
            context = []
        return {"context": context[-MAX_MESSAGES:]}
    except (OSError, json.JSONDecodeError):
        return _default_memory()


def save_memory(memory: dict[str, Any]) -> None:
    """Escribe la memoria de forma atómica para no corromper el JSON."""
    context: list[dict[str, str]] = list(memory.get("context") or [])[-MAX_MESSAGES:]
    payload = {"context": context}

    try:
        directory = os.path.dirname(MEMORY_PATH) or "."
        fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=".deskbuddy_mem_")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2, ensure_ascii=False)
        os.replace(tmp_path, MEMORY_PATH)
    except OSError:
        pass


def clear_memory() -> None:
    try:
        if os.path.exists(MEMORY_PATH):
            os.remove(MEMORY_PATH)
    except OSError:
        pass


def suggest_tone() -> str:
    """Sugiere un perfil de tono a partir de los mensajes del usuario."""
    context = load_memory().get("context", [])
    messages = [
        message.get("content", "")
        for message in context
        if message.get("role") == "user" and isinstance(message.get("content"), str)
    ]
    messages = [message for message in messages if message.strip()]
    if not messages:
        return ""

    joined = " ".join(messages).lower()
    words = set(re.findall(r"[a-záéíóúüñ]+", joined))
    traits = []

    if words & _VOSEO_WORDS or any(
        t in joined for t in ("tenés", "sabés", "querés", "podés", "hacé")
    ):
        traits.append("con voseo")

    if words & _FORMAL_WORDS or any(t in joined for t in ("por favor", "sería posible")):
        traits.append("formal")
    elif words & _INFORMAL_WORDS or "!" in joined:
        traits.append("informal")
    else:
        traits.append("cercano")

    if any(ord(ch) > 0x1F000 for ch in joined):
        traits.append("con emojis")

    if sum(len(message) for message in messages) / len(messages) < 50:
        traits.append("breve")

    return ", ".join(dict.fromkeys(traits))
