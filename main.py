"""
main.py
Punto de entrada: bandeja del sistema, overlay, watcher y canal de preguntas.
"""

import logging
import sys

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QIcon, QPainter, QPixmap
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from config import is_provider_ready, load_config
from hotkey import HotkeyListener
from overlay import Overlay
from screen_watcher import ScreenWatcher
from speaker import Speaker
from ui import AskWindow, ConsentWindow, SettingsWindow
from utils.autostart import is_enabled as autostart_is_enabled
from utils.autostart import set_enabled as autostart_set
from utils.logging_setup import LOG_PATH, setup_logging

logger = logging.getLogger(__name__)


def make_tray_icon() -> QIcon:
    """Genera un ícono simple en código."""
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setBrush(QColor(80, 200, 255))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawEllipse(2, 2, 28, 28)
    painter.end()
    return QIcon(pixmap)


def main():
    setup_logging()
    sys.excepthook = lambda exc_type, exc, tb: logger.error(
        "Error no controlado", exc_info=(exc_type, exc, tb)
    )
    logger.info("DeskBuddy iniciando (log en %s)", LOG_PATH)

    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    # Cargar configuración
    config = load_config()

    # Si no ha dado consentimiento, mostrar ventana de consentimiento
    if not config.get("consent_given", False):
        consent = ConsentWindow()
        if consent.exec() != ConsentWindow.DialogCode.Accepted:
            logger.info("El usuario no dio consentimiento; cerrando")
            sys.exit(0)
        config = load_config()  # Recargar config guardada
        logger.info("Consentimiento aceptado; proveedor=%s", config.get("provider"))

    # Inicializar componentes
    overlay = Overlay()
    speaker = Speaker()
    watcher = ScreenWatcher(interval_seconds=config.get("interval", 4.0))
    overlay.set_capture_rect(*watcher.capture_geometry())
    ask_window = AskWindow(watcher)

    def on_suggestion(message, shapes):
        cfg = load_config()
        if message:
            overlay.say(message)
            if cfg.get("tts_enabled", True):
                speaker.say(message)
        if shapes and cfg.get("show_markers", True):
            overlay.draw_shapes(shapes)

    def on_error(msg):
        logger.warning("Error del watcher: %s", msg)
        overlay.say(f"⚠️ {msg}", duration=6.0)

    def on_privacy_blocked(reason):
        logger.info("Captura bloqueada por privacidad: %s", reason)
        overlay.say(f"🔒 No miré esa pantalla: {reason}", duration=5.0)

    watcher.suggestion.connect(on_suggestion)
    watcher.error.connect(on_error)
    watcher.privacy_blocked.connect(on_privacy_blocked)

    def on_answer(text):
        overlay.say(text, duration=10.0)
        if load_config().get("tts_enabled", True):
            speaker.say(text)

    ask_window.answer_ready.connect(on_answer)

    # Atajo global para preguntar
    hotkey = HotkeyListener(config.get("hotkey", "<ctrl>+<alt>+d"))
    hotkey.triggered.connect(ask_window.open_for_question)
    hotkey_ok = hotkey.start()

    # Verificar si el proveedor está listo (API Key configurada)
    if not is_provider_ready(config):
        logger.warning("Proveedor no listo: falta API key o configuración")
        overlay.say(
            "⚠️ No hay API Key configurada. Ve a Ajustes para configurar tu proveedor.",
            duration=8.0,
        )
    else:
        logger.info("Proveedor listo (%s); iniciando watcher", config.get("provider"))
        watcher.start()

    # ---- Bandeja del sistema ----
    tray = QSystemTrayIcon(make_tray_icon())
    tray.setToolTip("DeskBuddy")

    menu = QMenu()

    toggle_action = menu.addAction("Mostrar/Ocultar")
    toggle_action.triggered.connect(overlay.toggle_visible)

    ask_action = menu.addAction("Preguntar…")
    ask_action.triggered.connect(ask_window.open_for_question)

    pause_action = menu.addAction("Pausar")
    pause_action.setCheckable(True)

    def on_pause_toggled(checked):
        watcher.pause(checked)
        overlay.set_muted(checked)
        pause_action.setText("Reanudar" if checked else "Pausar")

    pause_action.toggled.connect(on_pause_toggled)

    menu.addSeparator()

    settings_action = menu.addAction("Ajustes")
    settings_action.triggered.connect(
        lambda: _open_settings(watcher, overlay, speaker, hotkey, ask_window)
    )

    autostart_action = menu.addAction("Iniciar con Windows")
    autostart_action.setCheckable(True)
    autostart_action.setChecked(autostart_is_enabled())

    def on_autostart_toggled(checked):
        ok = autostart_set(checked)
        if not ok:
            autostart_action.setChecked(not checked)
            overlay.say("⚠️ No pude cambiar el arranque automático", duration=4.0)

    autostart_action.toggled.connect(on_autostart_toggled)

    menu.addSeparator()

    def quit_app():
        logger.info("Cerrando DeskBuddy")
        watcher.stop()
        hotkey.stop()
        speaker.stop()
        app.quit()

    quit_action = menu.addAction("Salir")
    quit_action.triggered.connect(quit_app)

    tray.setContextMenu(menu)
    tray.show()

    combo = config.get("hotkey", "<ctrl>+<alt>+d")
    if not is_provider_ready(config):
        overlay.say(
            f"👋 ¡Hola! Configurá tu API Key en Ajustes. Después apretá {combo} para preguntarme algo.",
            duration=8.0,
        )
    elif hotkey_ok:
        overlay.say(
            f"👋 ¡Hola! Ya estoy mirando tu pantalla. Apretá {combo} para preguntarme algo.",
            duration=8.0,
        )
    else:
        overlay.say(
            f"👋 ¡Hola! No pude registrar el atajo {combo}. Usá la bandeja para preguntar.",
            duration=8.0,
        )

    sys.exit(app.exec())


def _open_settings(watcher, overlay, speaker, hotkey, ask_window):
    """Abre la ventana de ajustes y recarga configuraciones."""
    settings = SettingsWindow()
    if settings.exec() == SettingsWindow.DialogCode.Accepted:
        watcher.reload_config()
        speaker.stop()

        cfg = load_config()
        ready = is_provider_ready(cfg)
        if ready and not watcher.isRunning():
            watcher.start()

        overlay.set_capture_rect(*watcher.capture_geometry())

        # Reiniciar atajo si cambió
        new_combo = cfg.get("hotkey", "<ctrl>+<alt>+d")
        hotkey_ok = True
        if new_combo != hotkey.combo:
            hotkey.stop()
            hotkey.combo = new_combo
            hotkey_ok = hotkey.start()

        ask_window.config = cfg
        logger.info(
            "Ajustes guardados: proveedor=%s listo=%s atajo=%s",
            cfg.get("provider"),
            ready,
            new_combo,
        )
        if hotkey_ok:
            overlay.say("✅ Configuración actualizada", duration=3.0)
        else:
            overlay.say(
                f"⚠️ Configuración guardada, pero no pude registrar el atajo {new_combo}",
                duration=6.0,
            )


if __name__ == "__main__":
    main()
