"""
screen_watcher.py
Captura la pantalla, filtra privacidad y consulta al proveedor de IA.
"""

import io
import logging
import threading
import time
from typing import Any

import mss
import numpy as np
from PIL import Image
from PyQt6.QtCore import QThread, pyqtSignal

from config import load_config
from providers import get_provider
from utils.memory import MAX_MESSAGES, load_memory, save_memory
from utils.security import PrivacyGate
from utils.shapes import parse_shapes

logger = logging.getLogger(__name__)


class ScreenWatcher(QThread):
    # (mensaje: str | None, formas: list[dict])
    suggestion = pyqtSignal(object, object)
    error = pyqtSignal(str)
    privacy_blocked = pyqtSignal(str)

    def __init__(self, interval_seconds: float = 4.0, change_threshold: float = 0.04):
        super().__init__()
        self.interval = interval_seconds
        self.change_threshold = change_threshold
        self._stop_event = threading.Event()
        self._paused = False
        self._last_frame_small = None
        self._last_suggestion = 0.0
        self._last_block_notice = 0.0
        self._last_error_notice = 0.0
        self._ctx_lock = threading.Lock()
        self._config = load_config()
        self._provider = None
        self._gate = PrivacyGate(self._config)
        self._memory = (
            load_memory() if self._config.get("memory_enabled", True) else {"context": []}
        )
        self.conversation_context = list(self._memory.get("context", []))[-MAX_MESSAGES:]
        self._init_provider()

    # ---------- Configuración ----------

    def _init_provider(self):
        """Inicializa el proveedor con la configuración actual."""
        try:
            self._provider = get_provider(self._config["provider"], self._config)
        except Exception as e:
            self._emit_error(f"Error inicializando proveedor: {e}")
            self._provider = None

    def reload_config(self):
        """Recarga la configuración y reinicia el proveedor."""
        self._config = load_config()
        self.interval = float(self._config.get("interval", self.interval))
        self._gate.update_config(self._config)
        self._last_frame_small = None
        self._init_provider()

    def pause(self, paused: bool):
        self._paused = paused

    def stop(self):
        self._stop_event.set()

    # ---------- Ciclo principal ----------

    def run(self):
        if not self._provider:
            self.error.emit("❌ No hay proveedor configurado. Ve a Ajustes.")
            return

        with mss.mss() as sct:
            while not self._stop_event.is_set():
                if self._paused or not self._provider:
                    self._stop_event.wait(self.interval)
                    continue

                cooldown = float(self._config.get("cooldown", 10.0))
                if time.time() - self._last_suggestion < cooldown:
                    self._stop_event.wait(self.interval)
                    continue

                try:
                    monitor = self._pick_monitor(sct)
                    raw = sct.grab(monitor)
                    img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")

                    if self._changed_significantly(img):
                        allowed, reason = self._gate.check(img)
                        if not allowed:
                            self._notify_blocked(reason)
                        else:
                            png_bytes, size = self._to_png_bytes(img)
                            message, shapes = self._analyze_screen(png_bytes, size)
                            if message or shapes:
                                self._last_suggestion = time.time()
                                self.suggestion.emit(message, shapes)
                except Exception as e:
                    self._emit_error(str(e))

                self._stop_event.wait(self.interval)

    def _emit_error(self, message: str, cooldown: float = 30.0):
        """Evita repetir el mismo error en cada ciclo."""
        now = time.time()
        if now - self._last_error_notice >= cooldown:
            self._last_error_notice = now
            logger.warning("ScreenWatcher: %s", message)
            self.error.emit(message)

    def _notify_blocked(self, reason: str):
        cooldown = float(self._config.get("block_notice_cooldown", 30.0))
        if time.time() - self._last_block_notice >= cooldown:
            self._last_block_notice = time.time()
            logger.info("Pantalla bloqueada por privacidad: %s", reason)
            self.privacy_blocked.emit(reason)

    def _changed_significantly(self, img: Image.Image) -> bool:
        """Compara el frame actual con el anterior para ahorrar llamadas."""
        small = img.resize((64, 36)).convert("L")
        arr = np.asarray(small, dtype=np.int16)

        if self._last_frame_small is None:
            self._last_frame_small = arr
            return True

        diff = np.abs(arr - self._last_frame_small)
        changed_ratio = np.mean(diff > 20)
        self._last_frame_small = arr

        return changed_ratio > self.change_threshold

    # ---------- Captura / imagen ----------

    def _pick_monitor(self, sct) -> dict[str, int]:
        """Devuelve el monitor configurado (0 = escritorio virtual completo)."""
        monitors = sct.monitors
        index = int(self._config.get("monitor", 0) or 0)
        if index <= 0 or index >= len(monitors):
            return monitors[0]
        return monitors[index]

    def capture_geometry(self) -> tuple[int, int, int, int]:
        """(left, top, width, height) del área que se está capturando."""
        with mss.mss() as sct:
            monitor = self._pick_monitor(sct)
        return (
            int(monitor["left"]),
            int(monitor["top"]),
            int(monitor["width"]),
            int(monitor["height"]),
        )

    def _to_png_bytes(self, img: Image.Image) -> tuple[bytes, tuple[int, int]]:
        """Reduce a 1024px de ancho y devuelve (png, (ancho, alto)) de la imagen enviada."""
        target_w = min(1024, img.width)
        target_h = int(target_w * img.height / img.width)
        resized = img.resize((target_w, target_h))
        buf = io.BytesIO()
        resized.save(buf, format="PNG")
        return buf.getvalue(), (target_w, target_h)

    def capture_png(self) -> tuple[bytes, tuple[int, int]]:
        """Captura la pantalla actual (para preguntas puntuales)."""
        with mss.mss() as sct:
            monitor = self._pick_monitor(sct)
            raw = sct.grab(monitor)
            img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")
        return self._to_png_bytes(img)

    # ---------- Análisis ----------

    def _analyze_screen(
        self, png_bytes: bytes, target_size: tuple[int, int]
    ) -> tuple[str | None, list[dict[str, Any]]]:
        """Analiza la pantalla usando el proveedor configurado."""
        try:
            result = self._provider.analyze(png_bytes, self._context_snapshot())
        except Exception as e:
            self._emit_error(f"Error al consultar IA: {e}")
            return None, []

        if not result:
            return None, []

        message = result.get("mensaje") if result.get("hablar") else None
        shapes = parse_shapes(result, target_size)

        if message:
            self._remember(message)

        return message, shapes

    def ask_question(self, question: str, png_bytes: bytes) -> str | None:
        """Pregunta directa del usuario; devuelve la respuesta en texto."""
        if not self._provider:
            raise RuntimeError("No hay proveedor configurado. Ve a Ajustes.")
        self._remember(question, role="user")
        answer = self._provider.ask(question, png_bytes, self._context_snapshot())
        if answer:
            self._remember(answer)
        return answer

    def _context_snapshot(self) -> list[dict[str, str]]:
        with self._ctx_lock:
            return list(self.conversation_context)

    def _remember(self, text: str, role: str = "assistant"):
        with self._ctx_lock:
            self.conversation_context.append({"role": role, "content": text})
            self.conversation_context = self.conversation_context[-MAX_MESSAGES:]
            if self._config.get("memory_enabled", True):
                self._memory["context"] = self.conversation_context
                save_memory(self._memory)
