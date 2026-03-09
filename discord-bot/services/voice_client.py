from __future__ import annotations

from typing import Any

import requests

from config import VOICE_SERVICE_URL


def voice_health() -> dict[str, Any]:
    r = requests.get(f"{VOICE_SERVICE_URL}/health", timeout=30)
    r.raise_for_status()
    return r.json()


def voice_where() -> dict[str, Any]:
    r = requests.get(f"{VOICE_SERVICE_URL}/where", timeout=30)
    r.raise_for_status()
    return r.json()


def voice_join(guild_id: int, channel_id: int) -> dict[str, Any]:
    r = requests.post(
        f"{VOICE_SERVICE_URL}/join",
        json={
            "guildId": str(guild_id),
            "channelId": str(channel_id),
        },
        timeout=60,
    )
    try:
        data = r.json()
    except Exception:
        r.raise_for_status()
        raise RuntimeError("voice /join returned non-JSON response")
    if not r.ok:
        raise RuntimeError(data.get("message") or f"voice /join failed ({r.status_code})")
    return data


def voice_leave() -> dict[str, Any]:
    r = requests.post(
        f"{VOICE_SERVICE_URL}/leave",
        json={},
        timeout=30,
    )
    try:
        data = r.json()
    except Exception:
        r.raise_for_status()
        raise RuntimeError("voice /leave returned non-JSON response")
    if not r.ok:
        raise RuntimeError(data.get("message") or f"voice /leave failed ({r.status_code})")
    return data


def voice_play(wav_path: str) -> dict[str, Any]:
    r = requests.post(
        f"{VOICE_SERVICE_URL}/play",
        json={"wavPath": wav_path},
        timeout=60,
    )
    try:
        data = r.json()
    except Exception:
        r.raise_for_status()
        raise RuntimeError("voice /play returned non-JSON response")
    if not r.ok:
        raise RuntimeError(data.get("message") or f"voice /play failed ({r.status_code})")
    return data