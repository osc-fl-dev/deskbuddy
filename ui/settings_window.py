"""
ui/settings_window.py
Ventana de configuración del asistente.
"""

from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from config import (
    get_provider_config,
    load_config,
    save_config,
)
from utils.memory import clear_memory, suggest_tone
from utils.security import tesseract_status
from workers import ConnectionTester

PROVIDER_ORDER = ["deepseek", "openrouter", "gemini", "grok", "anthropic"]

PROVIDER_LABELS = [
    "DeepSeek (Visión)",
    "OpenRouter (Gratis)",
    "Gemini Flash (Gratis)",
    "Grok (xAI - Pago)",
    "Claude (Anthropic - Pago)",
]


class SettingsWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Ajustes de DeskBuddy")
        self.setMinimumSize(620, 720)
        self.config = load_config()

        outer = QVBoxLayout(self)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setSpacing(12)

        # ---- Proveedor ----
        group1 = QGroupBox("Proveedor de IA")
        group1_layout = QVBoxLayout()

        provider_layout = QHBoxLayout()
        provider_layout.addWidget(QLabel("Selecciona:"))
        self.provider_combo = QComboBox()
        self.provider_combo.addItems(PROVIDER_LABELS)
        current_provider = self.config.get("provider", "deepseek")
        self.provider_combo.setCurrentIndex(
            PROVIDER_ORDER.index(current_provider) if current_provider in PROVIDER_ORDER else 0
        )
        self.provider_combo.currentIndexChanged.connect(self._on_provider_changed)
        provider_layout.addWidget(self.provider_combo)
        group1_layout.addLayout(provider_layout)

        key_layout = QVBoxLayout()
        key_layout.addWidget(QLabel("API Key:"))
        self.key_input = QTextEdit()
        self.key_input.setPlaceholderText("Pega tu API Key aquí")
        self.key_input.setPlainText(self.config.get("api_key", ""))
        self.key_input.setMaximumHeight(60)
        key_layout.addWidget(self.key_input)
        group1_layout.addLayout(key_layout)

        model_layout = QHBoxLayout()
        model_layout.addWidget(QLabel("Modelo:"))
        self.model_input = QLineEdit(self.config.get("model", ""))
        self.model_input.setPlaceholderText("Ej: deepseek-flash")
        model_layout.addWidget(self.model_input)
        group1_layout.addLayout(model_layout)

        test_layout = QHBoxLayout()
        self.test_btn = QPushButton("Probar conexión")
        self.test_btn.clicked.connect(self._test_connection)
        self.test_label = QLabel("")
        self.test_label.setWordWrap(True)
        test_layout.addWidget(self.test_btn)
        test_layout.addWidget(self.test_label, 1)
        group1_layout.addLayout(test_layout)

        group1.setLayout(group1_layout)
        layout.addWidget(group1)

        # ---- Identidad y memoria ----
        group_identity = QGroupBox("Identidad y memoria")
        identity_layout = QVBoxLayout()

        name_layout = QHBoxLayout()
        name_layout.addWidget(QLabel("Tu nombre:"))
        self.name_input = QLineEdit(self.config.get("user_name", ""))
        self.name_input.setPlaceholderText("Opcional")
        name_layout.addWidget(self.name_input)
        identity_layout.addLayout(name_layout)

        tone_layout = QHBoxLayout()
        tone_layout.addWidget(QLabel("Tono preferido:"))
        self.tone_input = QLineEdit(self.config.get("tone_profile", ""))
        self.tone_input.setPlaceholderText("Ej: cercano, breve, con voseo")
        tone_layout.addWidget(self.tone_input)
        suggest_btn = QPushButton("Sugerir")
        suggest_btn.setToolTip("Deduce el tono a partir del historial guardado")
        suggest_btn.clicked.connect(self._suggest_tone)
        tone_layout.addWidget(suggest_btn)
        identity_layout.addLayout(tone_layout)

        self.memory_check = QCheckBox("Recordar conversación entre sesiones")
        self.memory_check.setChecked(self.config.get("memory_enabled", True))
        identity_layout.addWidget(self.memory_check)

        clear_memory_btn = QPushButton("Borrar memoria guardada")
        clear_memory_btn.clicked.connect(self._clear_memory)
        identity_layout.addWidget(clear_memory_btn)

        group_identity.setLayout(identity_layout)
        layout.addWidget(group_identity)

        # ---- Comportamiento ----
        group2 = QGroupBox("Comportamiento")
        group2_layout = QVBoxLayout()

        self.tts_check = QCheckBox("Activar voz (TTS)")
        self.tts_check.setChecked(self.config.get("tts_enabled", True))
        group2_layout.addWidget(self.tts_check)

        self.markers_check = QCheckBox("Mostrar dibujos en pantalla")
        self.markers_check.setChecked(self.config.get("show_markers", True))
        group2_layout.addWidget(self.markers_check)

        interval_layout = QHBoxLayout()
        interval_layout.addWidget(QLabel("Intervalo de análisis (segundos):"))
        self.interval_spin = QSpinBox()
        self.interval_spin.setRange(2, 60)
        self.interval_spin.setValue(int(self.config.get("interval", 4.0)))
        interval_layout.addWidget(self.interval_spin)
        interval_layout.addStretch(1)
        group2_layout.addLayout(interval_layout)

        cooldown_layout = QHBoxLayout()
        cooldown_layout.addWidget(QLabel("Pausa entre comentarios (segundos):"))
        self.cooldown_spin = QSpinBox()
        self.cooldown_spin.setRange(0, 120)
        self.cooldown_spin.setValue(int(self.config.get("cooldown", 10.0)))
        cooldown_layout.addWidget(self.cooldown_spin)
        cooldown_layout.addStretch(1)
        group2_layout.addLayout(cooldown_layout)

        monitor_layout = QHBoxLayout()
        monitor_layout.addWidget(QLabel("Pantalla a observar:"))
        self.monitor_combo = QComboBox()
        self.monitor_combo.addItems(
            [
                "Todas las pantallas",
                "Pantalla principal",
                "Pantalla 2",
                "Pantalla 3",
                "Pantalla 4",
            ]
        )
        monitor_index = int(self.config.get("monitor", 0) or 0)
        self.monitor_combo.setCurrentIndex(max(0, min(4, monitor_index)))
        monitor_layout.addWidget(self.monitor_combo)
        monitor_layout.addStretch(1)
        group2_layout.addLayout(monitor_layout)

        group2.setLayout(group2_layout)
        layout.addWidget(group2)

        # ---- Preguntas ----
        group3 = QGroupBox("Preguntas")
        group3_layout = QVBoxLayout()

        hotkey_layout = QHBoxLayout()
        hotkey_layout.addWidget(QLabel("Atajo para preguntar:"))
        self.hotkey_input = QLineEdit(self.config.get("hotkey", "<ctrl>+<alt>+d"))
        self.hotkey_input.setPlaceholderText("<ctrl>+<alt>+d")
        hotkey_layout.addWidget(self.hotkey_input)
        group3_layout.addLayout(hotkey_layout)

        self.stt_check = QCheckBox("Habilitar preguntas por voz")
        self.stt_check.setChecked(self.config.get("stt_enabled", True))
        group3_layout.addWidget(self.stt_check)

        lang_layout = QHBoxLayout()
        lang_layout.addWidget(QLabel("Idioma de voz:"))
        self.lang_input = QLineEdit(self.config.get("stt_language", "es-ES"))
        self.lang_input.setPlaceholderText("es-ES")
        lang_layout.addWidget(self.lang_input)
        group3_layout.addLayout(lang_layout)

        group3.setLayout(group3_layout)
        layout.addWidget(group3)

        # ---- Privacidad ----
        group4 = QGroupBox("Privacidad")
        group4_layout = QVBoxLayout()

        self.privacy_check = QCheckBox("Filtrar pantallas privadas antes de enviar")
        self.privacy_check.setChecked(self.config.get("privacy_enabled", True))
        group4_layout.addWidget(self.privacy_check)

        ocr_ok, ocr_message = tesseract_status()
        self.ocr_status = QLabel(("✅ " if ocr_ok else "⚠️ ") + ocr_message)
        self.ocr_status.setWordWrap(True)
        group4_layout.addWidget(self.ocr_status)

        group4_layout.addWidget(QLabel("Apps/ventanas bloqueadas (una por línea):"))
        self.apps_input = QTextEdit()
        self.apps_input.setPlainText("\n".join(self.config.get("blocked_apps", [])))
        self.apps_input.setMaximumHeight(80)
        group4_layout.addWidget(self.apps_input)

        group4_layout.addWidget(QLabel("Procesos bloqueados (uno por línea):"))
        self.processes_input = QTextEdit()
        self.processes_input.setPlainText("\n".join(self.config.get("blocked_processes", [])))
        self.processes_input.setMaximumHeight(70)
        group4_layout.addWidget(self.processes_input)

        group4_layout.addWidget(QLabel("Palabras clave sensibles (una por línea):"))
        self.keywords_input = QTextEdit()
        self.keywords_input.setPlainText("\n".join(self.config.get("blocked_keywords", [])))
        self.keywords_input.setMaximumHeight(80)
        group4_layout.addWidget(self.keywords_input)

        group4.setLayout(group4_layout)
        layout.addWidget(group4)

        layout.addStretch(1)

        # ---- Botones ----
        btn_layout = QHBoxLayout()
        cancel_btn = QPushButton("Cancelar")
        cancel_btn.clicked.connect(self.reject)
        save_btn = QPushButton("Guardar")
        save_btn.clicked.connect(self._save)
        save_btn.setStyleSheet(
            "background-color: #4CAF50; color: white; font-weight: bold; padding: 8px;"
        )

        btn_layout.addWidget(cancel_btn)
        btn_layout.addWidget(save_btn)
        layout.addLayout(btn_layout)

        scroll.setWidget(container)
        outer.addWidget(scroll)

    @staticmethod
    def _lines(text_edit: QTextEdit):
        return [line.strip() for line in text_edit.toPlainText().splitlines() if line.strip()]

    def _clear_memory(self):
        answer = QMessageBox.question(
            self,
            "Borrar memoria",
            "¿Borrar el historial guardado entre sesiones?",
        )
        if answer == QMessageBox.StandardButton.Yes:
            clear_memory()
            QMessageBox.information(self, "Memoria", "Historial borrado.")

    def _suggest_tone(self):
        tone = suggest_tone()
        if tone:
            self.tone_input.setText(tone)
        else:
            QMessageBox.information(
                self,
                "Tono",
                "Todavía no hay mensajes tuyos guardados para analizar.",
            )

    def _on_provider_changed(self, index: int):
        """Actualiza el modelo al valor por defecto del proveedor elegido."""
        provider = PROVIDER_ORDER[index]
        default_model = get_provider_config(provider)["default_model"]
        self.model_input.setText(default_model)

    def _test_connection(self):
        provider = PROVIDER_ORDER[self.provider_combo.currentIndex()]
        config = dict(self.config)
        config.update(
            provider=provider,
            api_key=self.key_input.toPlainText().strip(),
            model=self.model_input.text().strip(),
            user_name=self.name_input.text().strip(),
            tone_profile=self.tone_input.text().strip(),
        )
        self.test_btn.setEnabled(False)
        self.test_label.setText("Probando conexión...")
        self._tester = ConnectionTester(provider, config)
        self._tester.tested.connect(self._on_test_result)
        self._tester.start()

    def _on_test_result(self, ok: bool, message: str):
        self.test_btn.setEnabled(True)
        prefix = "[OK] " if ok else "[!] "
        self.test_label.setText(prefix + message)

    def _save(self):
        """Guarda la configuración y cierra."""
        new_provider = PROVIDER_ORDER[self.provider_combo.currentIndex()]
        api_key = self.key_input.toPlainText().strip()

        if get_provider_config(new_provider).get("needs_key", True) and not api_key:
            QMessageBox.warning(
                self,
                "API Key requerida",
                "Ese proveedor necesita una API Key. Pegala antes de guardar.",
            )
            return

        hotkey = self.hotkey_input.text().strip() or "<ctrl>+<alt>+d"
        model = self.model_input.text().strip()
        if not model:
            model = get_provider_config(new_provider)["default_model"]

        self.config["provider"] = new_provider
        self.config["api_key"] = api_key
        self.config["model"] = model
        self.config["user_name"] = self.name_input.text().strip()
        self.config["tone_profile"] = self.tone_input.text().strip()
        self.config["memory_enabled"] = self.memory_check.isChecked()
        self.config["tts_enabled"] = self.tts_check.isChecked()
        self.config["show_markers"] = self.markers_check.isChecked()
        self.config["interval"] = float(self.interval_spin.value())
        self.config["cooldown"] = float(self.cooldown_spin.value())
        self.config["monitor"] = self.monitor_combo.currentIndex()
        self.config["hotkey"] = hotkey
        self.config["stt_enabled"] = self.stt_check.isChecked()
        self.config["stt_language"] = self.lang_input.text().strip() or "es-ES"
        self.config["privacy_enabled"] = self.privacy_check.isChecked()
        self.config["blocked_apps"] = self._lines(self.apps_input)
        self.config["blocked_processes"] = self._lines(self.processes_input)
        self.config["blocked_keywords"] = self._lines(self.keywords_input)

        save_config(self.config)
        self.accept()
