"""
diagnose.py
Diagnóstico rápido de DeskBuddy sin abrir la interfaz.
Uso:
    py diagnose.py
    py diagnose.py --voice   # graba 6 segundos y prueba el STT real
"""

import argparse
import os
import sys


def _status(ok: bool, message: str) -> None:
    tag = "[OK]" if ok else "[!]"
    print(f"  {tag} {message}")


def _check_config() -> None:
    print("Configuración y proveedor:")
    try:
        from config import get_provider_config, is_provider_ready, load_config

        config = load_config()
        provider = config.get("provider", "")
        info = get_provider_config(provider)
        print(f"  Proveedor: {provider} ({info.get('name', provider)})")
        print(f"  Modelo: {config.get('model', '')}")
        _status(
            is_provider_ready(config),
            "API key configurada"
            if is_provider_ready(config)
            else "Falta API key o proveedor inválido",
        )
    except Exception as exc:
        _status(False, f"No se pudo leer la configuración: {exc}")


def _check_ocr() -> None:
    print("OCR / privacidad:")
    try:
        from utils.security import tesseract_status

        ok, message = tesseract_status()
        _status(ok, message)
    except Exception as exc:
        _status(False, f"No se pudo comprobar Tesseract: {exc}")


def _check_url() -> None:
    print("URL del navegador:")
    try:
        from utils.browser_url import get_browser_url, is_browser_process
        from utils.security import get_active_window_details

        title, process, hwnd = get_active_window_details()
        if not is_browser_process(process):
            print(f"  La ventana activa no es un navegador (proceso: {process or 'desconocido'}).")
            return
        url = get_browser_url(hwnd, process, force=True)
        _status(
            bool(url),
            f"URL detectada: {url}" if url else "No se pudo leer la barra de direcciones.",
        )
    except Exception as exc:
        _status(False, f"No se pudo leer la URL: {exc}")


def _check_microphone() -> None:
    print("Micrófono:")
    try:
        import sounddevice as sd

        device = sd.query_devices(kind="input")
        inputs = [d for d in sd.query_devices() if d.get("max_input_channels", 0) > 0]
        _status(
            True,
            f"Entrada por defecto: {device.get('name', '?')} ({len(inputs)} dispositivos de entrada)",
        )
    except Exception as exc:
        _status(False, f"No se encontró micrófono: {exc}")


def _check_memory() -> None:
    print("Memoria y arranque:")
    try:
        from utils.autostart import is_enabled
        from utils.memory import load_memory

        messages = load_memory().get("context", [])
        print(f"  Mensajes guardados: {len(messages)}")
        _status(True, f"Iniciar con Windows: {'activado' if is_enabled() else 'desactivado'}")
    except Exception as exc:
        _status(False, f"No se pudo leer la memoria/autostart: {exc}")


def _check_api() -> None:
    print("Prueba de API:")
    try:
        from config import is_provider_ready, load_config
        from providers import get_provider

        config = load_config()
        if not is_provider_ready(config):
            _status(False, "Falta la API key; no se puede probar la conexión.")
            return
        provider = get_provider(config.get("provider", ""), config)
        ok, message = provider.test_connection()
        _status(ok, message)
    except Exception as exc:
        _status(False, f"Error al probar la API: {exc}")


def _check_logs() -> None:
    print("Logs:")
    try:
        from utils.logging_setup import LOG_PATH

        if not os.path.exists(LOG_PATH):
            print(f"  Todavía no hay log. Se creará en: {LOG_PATH}")
            return
        size_kb = os.path.getsize(LOG_PATH) / 1024
        print(f"  Archivo: {LOG_PATH} ({size_kb:.0f} KB)")
        with open(LOG_PATH, encoding="utf-8", errors="replace") as f:
            lines = f.readlines()[-3:]
        for line in lines:
            print("  |", line.rstrip())
    except Exception as exc:
        _status(False, f"No se pudo leer el log: {exc}")


def _check_voice() -> None:
    print("Prueba de voz (6 segundos):")
    print("  Hablá ahora...")
    try:
        from voice import record_and_transcribe

        text = record_and_transcribe(max_seconds=6.0, silence_after=1.2)
        _status(
            bool(text),
            f"Transcripción: {text}" if text else "No se escuchó nada o no se pudo transcribir.",
        )
    except Exception as exc:
        _status(False, f"Error de voz: {exc}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Diagnóstico de DeskBuddy")
    parser.add_argument("--voice", action="store_true", help="probar grabación y STT reales")
    parser.add_argument("--api", action="store_true", help="probar la API key y el modelo")
    args = parser.parse_args()

    print("DeskBuddy - diagnóstico")
    print(f"Python {sys.version.split()[0]} | {sys.platform}")
    print()
    _check_config()
    _check_ocr()
    _check_url()
    _check_microphone()
    _check_memory()
    _check_logs()
    if args.api:
        print()
        _check_api()
    if args.voice:
        print()
        _check_voice()
    print()
    print("Listo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
