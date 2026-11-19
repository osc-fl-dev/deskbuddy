"""
hotkey.py
Atajo de teclado global para abrir la cajita de preguntas.
Funciona aunque la app no tenga el foco.
"""

from PyQt6.QtCore import QObject, pyqtSignal


class HotkeyListener(QObject):
    triggered = pyqtSignal()

    def __init__(self, combo: str = "<ctrl>+<alt>+d"):
        super().__init__()
        self.combo = combo
        self._listener = None
        self.error = ""

    def start(self) -> bool:
        try:
            from pynput import keyboard

            self._listener = keyboard.GlobalHotKeys({self.combo: self._on_activate})
            self._listener.daemon = True
            self._listener.start()
            return True
        except Exception as e:
            self.error = str(e)
            self._listener = None
            return False

    def _on_activate(self):
        # pynput corre en su propio hilo; la señal se entrega en el hilo de Qt.
        self.triggered.emit()

    def stop(self):
        if self._listener is not None:
            try:
                self._listener.stop()
            except Exception:
                pass
            self._listener = None
