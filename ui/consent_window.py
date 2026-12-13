"""
ui/consent_window.py
Ventana de consentimiento que aparece en la primera ejecución.
"""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
)

from config import (
    apply_provider_defaults,
    get_provider_config,
    load_config,
    save_config,
)
from workers import ConnectionTester

PROVIDER_ORDER = ["deepseek", "openrouter", "gemini", "grok", "anthropic"]

PROVIDER_LABELS = [
    "DeepSeek (deepseek-flash - Visión)",
    "OpenRouter (Gratis - múltiples modelos)",
    "Gemini Flash (Google - Gratis)",
    "Grok (xAI - Pago)",
    "Claude (Anthropic - Pago)",
]


class ConsentWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Bienvenido a DeskBuddy")
        self.setFixedSize(600, 610)
        self.setWindowFlags(Qt.WindowType.WindowStaysOnTopHint)

        layout = QVBoxLayout()
        layout.setSpacing(15)

        # Título
        title = QLabel("🔥 ¡Bienvenido a tu IA Compañera!")
        title.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        # Descripción
        desc = QLabel(
            "Para funcionar, necesito ver tu pantalla y enviar capturas a un modelo de IA."
        )
        desc.setWordWrap(True)
        desc.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(desc)

        # Privacidad
        privacy = QTextEdit()
        privacy.setHtml("""
        <b>🔒 Tu privacidad es lo primero:</b><br><br>
        • Las capturas <b>NO</b> se guardan en tu disco duro.<br><br>
        • Si usas un modelo <b>GRATUITO</b> (OpenRouter, Gemini Free), tus capturas <b>pueden ser usadas</b> por el proveedor para mejorar sus modelos.<br><br>
        • Si usas un modelo <b>DE PAGO</b> (DeepSeek, Grok, Claude), tus capturas <b>NO</b> se usan para entrenar.<br><br>
        • La IA se desactiva automáticamente si detecta pantallas de bancos, contraseñas o contenido ilegal.
        """)
        privacy.setReadOnly(True)
        privacy.setMaximumHeight(210)
        privacy.setStyleSheet("background-color: #f0f0f0; border: none;")
        layout.addWidget(privacy)

        # Selector de proveedor
        provider_layout = QHBoxLayout()
        provider_layout.addWidget(QLabel("Proveedor:"))
        self.provider_combo = QComboBox()
        self.provider_combo.addItems(PROVIDER_LABELS)
        config = load_config()
        current = config.get("provider", "deepseek")
        self.provider_combo.setCurrentIndex(
            PROVIDER_ORDER.index(current) if current in PROVIDER_ORDER else 0
        )
        provider_layout.addWidget(self.provider_combo)
        layout.addLayout(provider_layout)

        # API Key (todos los proveedores incluyen visión y requieren key)
        self.key_check = QCheckBox("Tengo mi propia API Key")
        self.key_check.toggled.connect(self._toggle_key_input)
        layout.addWidget(self.key_check)

        self.key_input = QTextEdit()
        self.key_input.setPlaceholderText(
            "Pega tu API Key aquí (DeepSeek, OpenRouter, Gemini, Grok o Claude)"
        )
        self.key_input.setMaximumHeight(60)
        self.key_input.setEnabled(False)
        layout.addWidget(self.key_input)

        test_layout = QHBoxLayout()
        self.test_btn = QPushButton("Probar conexión")
        self.test_btn.setEnabled(False)
        self.test_btn.clicked.connect(self._test_connection)
        self.test_label = QLabel("")
        self.test_label.setWordWrap(True)
        test_layout.addWidget(self.test_btn)
        test_layout.addWidget(self.test_label, 1)
        layout.addLayout(test_layout)

        # Check de consentimiento
        self.consent_check = QCheckBox(
            "Acepto que mis capturas pueden ser usadas para mejorar los modelos gratuitos"
        )
        self.consent_check.setChecked(False)
        layout.addWidget(self.consent_check)

        # Botones
        btn_layout = QHBoxLayout()
        self.accept_btn = QPushButton("Aceptar y Continuar")
        self.accept_btn.setEnabled(False)
        self.accept_btn.clicked.connect(self._accept)
        self.accept_btn.setStyleSheet(
            "background-color: #4CAF50; color: white; font-weight: bold; padding: 8px;"
        )

        self.skip_btn = QPushButton("Salir")
        self.skip_btn.clicked.connect(self.reject)

        btn_layout.addWidget(self.skip_btn)
        btn_layout.addWidget(self.accept_btn)
        layout.addLayout(btn_layout)

        # Conectar check para habilitar botón
        self.consent_check.toggled.connect(lambda checked: self.accept_btn.setEnabled(checked))

        self.setLayout(layout)

    def _toggle_key_input(self, checked: bool):
        self.key_input.setEnabled(checked)
        self.test_btn.setEnabled(checked)

    def _test_connection(self):
        provider = PROVIDER_ORDER[self.provider_combo.currentIndex()]
        api_key = self.key_input.toPlainText().strip()
        if not api_key:
            self.test_label.setText("[!] Pegá una API key primero.")
            return
        config = load_config()
        config["provider"] = provider
        config["api_key"] = api_key
        apply_provider_defaults(config)
        self.test_btn.setEnabled(False)
        self.test_label.setText("Probando conexión...")
        self._tester = ConnectionTester(provider, config)
        self._tester.tested.connect(self._on_test_result)
        self._tester.start()

    def _on_test_result(self, ok: bool, message: str):
        self.test_btn.setEnabled(self.key_check.isChecked())
        prefix = "[OK] " if ok else "[!] "
        self.test_label.setText(prefix + message)

    def _accept(self):
        """Guarda la configuración y cierra con aceptar."""
        provider = PROVIDER_ORDER[self.provider_combo.currentIndex()]
        api_key = self.key_input.toPlainText().strip() if self.key_check.isChecked() else ""

        if get_provider_config(provider).get("needs_key", True) and not api_key:
            QMessageBox.warning(
                self,
                "API Key requerida",
                "Ese proveedor necesita una API Key. Marcá la casilla y pegala antes de continuar.",
            )
            return

        config = load_config()
        config["provider"] = provider
        config["api_key"] = api_key
        config["consent_given"] = True
        apply_provider_defaults(config)

        save_config(config)
        self.accept()
