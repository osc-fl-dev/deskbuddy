"""
speaker.py
Sistema de voz (TTS) que corre en un hilo aparte para no congelar la UI.
"""

import queue
import threading


class Speaker:
    def __init__(self):
        self._queue: "queue.Queue[str | None]" = queue.Queue()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()
        self.available = True

    def _run(self):
        try:
            import pyttsx3

            engine = pyttsx3.init()
            engine.setProperty("rate", 160)
            engine.setProperty("volume", 0.9)
        except Exception:
            self.available = False
            print("⚠️ TTS no disponible - instala pyttsx3")
            return

        while True:
            text = self._queue.get()
            if text is None:
                break
            try:
                engine.say(text)
                engine.runAndWait()
            except Exception:
                pass

    def say(self, text: str):
        if self.available and text:
            self._queue.put(text)

    def stop(self):
        """Descarta lo que esté pendiente de decir."""
        while not self._queue.empty():
            try:
                self._queue.get_nowait()
            except queue.Empty:
                break
