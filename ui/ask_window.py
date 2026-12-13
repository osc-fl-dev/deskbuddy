"""
ui/ask_window.py
Ventana chica para preguntarle cosas al asistente (texto o voz).
"""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from config import load_config
from workers import QuestionWorker, VoiceWorker


class AskWindow(QDialog):
    answer_ready = pyqtSignal(str)

    def __init__(self, watcher, parent=None):
        super().__init__(parent)
        self.watcher = watcher
        self._workers = []
        self.config = load_config()

        self.setWindowTitle("Preguntale a DeskBuddy")
        self.setMinimumWidth(440)
        self.setWindowFlags(
            Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowCloseButtonHint
        )

        layout = QVBoxLayout()
        layout.setSpacing(10)

        self.status = QLabel("Escribí tu pregunta o usá el micrófono.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        row = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("¿Qué querés preguntar?")
        self.input.returnPressed.connect(self._send)
        row.addWidget(self.input, 1)

        self.send_btn = QPushButton("Enviar")
        self.send_btn.clicked.connect(self._send)
        row.addWidget(self.send_btn)

        self.voice_btn = QPushButton("🎤")
        self.voice_btn.setToolTip("Hablar en vez de escribir")
        self.voice_btn.clicked.connect(self._voice)
        row.addWidget(self.voice_btn)

        layout.addLayout(row)

        self.answer_box = QTextEdit()
        self.answer_box.setReadOnly(True)
        self.answer_box.setPlaceholderText("La respuesta va a aparecer acá…")
        self.answer_box.setMinimumHeight(140)
        layout.addWidget(self.answer_box)

        self.setLayout(layout)

    # ---------- API ----------

    def open_for_question(self):
        self.config = load_config()
        self.answer_box.clear()
        self.status.setText("Escribí tu pregunta o usá el micrófono.")
        self.show()
        self.raise_()
        self.activateWindow()
        self.input.setFocus()

    # ---------- Acciones ----------

    def _send(self):
        question = self.input.text().strip()
        if not question:
            return
        self.input.clear()
        self.status.setText("Pensando…")
        self.send_btn.setEnabled(False)

        worker = QuestionWorker(self.watcher, question)
        worker.answer.connect(self._on_answer)
        worker.error.connect(self._on_error)
        worker.finished.connect(lambda: self._cleanup(worker))
        self._workers.append(worker)
        worker.start()

    def _voice(self):
        if not self.config.get("stt_enabled", True):
            self.status.setText("La entrada por voz está desactivada en Ajustes.")
            return

        self.status.setText("🎤 Escuchando… hablá ahora.")
        self.voice_btn.setEnabled(False)

        worker = VoiceWorker(self.config.get("stt_language", "es-ES"))
        worker.transcribed.connect(self._on_voice_text)
        worker.error.connect(self._on_voice_error)
        worker.finished.connect(lambda: self._cleanup_voice(worker))
        self._workers.append(worker)
        worker.start()

    # ---------- Callbacks ----------

    def _on_answer(self, text: str):
        self.answer_box.setPlainText(text)
        self.status.setText("Listo.")
        self.send_btn.setEnabled(True)
        self.answer_ready.emit(text)

    def _on_error(self, message: str):
        self.answer_box.setPlainText(f"⚠️ {message}")
        self.status.setText("Hubo un error.")
        self.send_btn.setEnabled(True)

    def _on_voice_text(self, text: str):
        self.voice_btn.setEnabled(True)
        self.status.setText(f"Escuché: “{text}”")
        self.input.setText(text)
        self._send()

    def _on_voice_error(self, message: str):
        self.voice_btn.setEnabled(True)
        self.status.setText(f"⚠️ {message}")

    def _cleanup(self, worker):
        if worker in self._workers:
            self._workers.remove(worker)

    def _cleanup_voice(self, worker):
        self.voice_btn.setEnabled(True)
        self._cleanup(worker)
