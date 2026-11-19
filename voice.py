"""
voice.py
Entrada por voz: graba del micrófono con sounddevice y transcribe con
SpeechRecognition (Google Web Speech, gratuito pero requiere internet).
"""

from typing import Optional

import numpy as np


def record_and_transcribe(
    language: str = "es-ES",
    max_seconds: float = 10.0,
    silence_after: float = 1.2,
    threshold: float = 0.012,
) -> Optional[str]:
    """Graba hasta detectar silencio y devuelve el texto reconocido.

    Bloqueante: debe llamarse desde un hilo aparte.
    """
    import sounddevice as sd
    import speech_recognition as sr

    fs = 16000
    block_seconds = 0.1
    block = int(fs * block_seconds)

    frames = []
    started = False
    silent_blocks = 0
    elapsed = 0.0

    with sd.InputStream(samplerate=fs, channels=1, dtype="int16") as stream:
        while elapsed < max_seconds:
            data, _overflow = stream.read(block)
            frames.append(data.copy())
            elapsed += block_seconds

            rms = float(np.sqrt(np.mean(data.astype(np.float32) ** 2))) / 32768.0
            if rms > threshold:
                started = True
                silent_blocks = 0
            elif started:
                silent_blocks += 1
                if silent_blocks >= int(silence_after / block_seconds):
                    break

    if not started:
        return None

    raw = b"".join(frame.tobytes() for frame in frames)
    audio = sr.AudioData(raw, fs, 2)
    recognizer = sr.Recognizer()
    return recognizer.recognize_google(audio, language=language)
