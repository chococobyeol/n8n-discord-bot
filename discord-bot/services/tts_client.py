from __future__ import annotations

import os
import tempfile
from pathlib import Path

import requests

from config import TTS_EMOTION, TTS_LANGUAGE, TTS_OUTPUT_DIR, TTS_SERVER_URL


def synthesize_to_wav(text: str, emotion: str | None = None, language: str | None = None) -> str:
    clean_text = (text or "").strip()
    if not clean_text:
        raise ValueError("text is empty")

    os.makedirs(TTS_OUTPUT_DIR, exist_ok=True)

    r = requests.post(
        TTS_SERVER_URL,
        json={
            "text": clean_text,
            "emotion": emotion or TTS_EMOTION,
            "language": language or TTS_LANGUAGE,
        },
        timeout=180,
    )
    r.raise_for_status()

    fd, path = tempfile.mkstemp(prefix="tts_", suffix=".wav", dir=TTS_OUTPUT_DIR)
    os.close(fd)

    Path(path).write_bytes(r.content)
    return path