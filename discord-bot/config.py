import os


def _get_required(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise SystemExit(f"Missing required env var: {name}")
    return value


def _get_required_int(name: str) -> int:
    raw = _get_required(name)
    try:
        return int(raw)
    except ValueError as e:
        raise SystemExit(f"Env var {name} must be an integer: {raw}") from e


def _get_optional_int(name: str, default: int = 0) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as e:
        raise SystemExit(f"Env var {name} must be an integer: {raw}") from e


DISCORD_BOT_TOKEN = _get_required("DISCORD_BOT_TOKEN")

# 기존 n8n 연동 채널
DISCORD_CHANNEL_ID = _get_required_int("DISCORD_CHANNEL_ID")

# 기존 n8n webhook
N8N_WEBHOOK_URL = _get_required("N8N_WEBHOOK_URL")
WEBHOOK_SHARED_SECRET = _get_required("WEBHOOK_SHARED_SECRET")

# 명령 채널
COMMAND_GUILD_ID = _get_optional_int("COMMAND_GUILD_ID", 0)
COMMAND_CHANNEL_ID = _get_optional_int("COMMAND_CHANNEL_ID", 0)

# TTS 채널
TTS_GUILD_ID = _get_optional_int("TTS_GUILD_ID", 0)
TTS_CHANNEL_ID = _get_optional_int("TTS_CHANNEL_ID", 0)

# 선택: 위험 명령 제한용
ADMIN_USER_ID = _get_optional_int("ADMIN_USER_ID", 0)

# Node 음성 서비스
VOICE_SERVICE_URL = os.environ.get("VOICE_SERVICE_URL", "http://discord-voice:3000").strip()

# Mac TTS 서버
TTS_SERVER_URL = os.environ.get("TTS_SERVER_URL", "").strip()
TTS_LANGUAGE = os.environ.get("TTS_LANGUAGE", "Korean").strip() or "Korean"
TTS_EMOTION = os.environ.get("TTS_EMOTION", "neutral").strip() or "neutral"

# 공유 저장 경로 (discord-bot / discord-voice 둘 다 같은 볼륨 마운트 필요)
TTS_OUTPUT_DIR = os.environ.get("TTS_OUTPUT_DIR", "/shared_tts").strip() or "/shared_tts"

# TTS 최대 길이
TTS_MAX_TEXT_LENGTH = _get_optional_int("TTS_MAX_TEXT_LENGTH", 300)