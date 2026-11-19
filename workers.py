"""
workers.py
Hilos para tareas lentas (llamadas a la IA y reconocimiento de voz),
así la interfaz no se congela.
"""

from PyQt6.QtCore import QThread, pyqtSignal

from voice import record_and_transcribe


class QuestionWorker(QThread):
    answer = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, watcher, question: str):
        super().__init__()
        self.watcher = watcher
        self.question = question

    def run(self):
        try:
            png_bytes, _size = self.watcher.capture_png()
            text = self.watcher.ask_question(self.question, png_bytes)
            if text:
                self.answer.emit(text)
            else:
                self.error.emit("No obtuve una respuesta válida del modelo.")
        except Exception as e:
            self.error.emit(str(e))


class VoiceWorker(QThread):
    transcribed = pyqtSignal(str)
    error = pyqtSignal(str)

    def __init__(self, language: str = "es-ES"):
        super().__init__()
        self.language = language

    def run(self):
        try:
            text = record_and_transcribe(self.language)
            if text:
                self.transcribed.emit(text)
            else:
                self.error.emit("No se escuchó nada. Probá de nuevo.")
        except Exception as e:
            self.error.emit(str(e))


class ConnectionTester(QThread):
    """Prueba la API key/modelo de un proveedor sin bloquear la interfaz."""

    tested = pyqtSignal(bool, str)

    def __init__(self, provider_name: str, provider_config: dict):
        super().__init__()
        self.provider_name = provider_name
        self.provider_config = provider_config

    def run(self):
        try:
            from providers import get_provider

            provider = get_provider(self.provider_name, self.provider_config)
            ok, message = provider.test_connection()
            self.tested.emit(ok, message)
        except Exception as e:
            self.tested.emit(False, str(e))
