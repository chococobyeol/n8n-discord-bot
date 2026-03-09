from __future__ import annotations

import discord

from config import ADMIN_USER_ID, TTS_MAX_TEXT_LENGTH
from services.tts_client import synthesize_to_wav
from services.voice_client import voice_join, voice_leave, voice_play, voice_where


HELP_TEXT = """사용 가능한 명령

[공통]
- help / !help
  사용법 표시

- where / !where
  현재 음성 연결 상태 표시

[명령 채널 전용]
- ids here / !ids here
  현재 채널의 guild/channel id 표시

- ids guilds / !ids guilds
  봇이 가입한 서버 목록 표시

- ids channels <guild_id> / !ids channels <guild_id>
  해당 서버의 text/voice 채널 id 표시

- ids all / !ids all
  전체 guild/channel 목록 표시

- join <guild_id> <voice_channel_id> / !join <guild_id> <voice_channel_id>
  지정한 음성채널 입장

- leave / !leave
  현재 음성채널 퇴장

- leaveguild <guild_id> / !leaveguild <guild_id>
  지정한 서버에서 봇 퇴장

[tts 채널]
- 일반 메시지
  현재 음성채널에 입장된 상태면 자동으로 읽기

- say <text> / !say <text>
  지정한 텍스트 읽기

주의
- TTS 채널에서 일반 메시지는 자동으로 읽습니다.
- join / leave / leaveguild 같은 운영 명령은 명령 채널에서 쓰는 것을 권장합니다.
- 너무 긴 메시지는 읽지 않습니다.
"""


def _is_admin(message: discord.Message) -> bool:
    if ADMIN_USER_ID <= 0:
        return True
    return message.author.id == ADMIN_USER_ID


def _chunk_text(text: str, limit: int = 1900) -> list[str]:
    if len(text) <= limit:
        return [text]

    chunks: list[str] = []
    current = []

    for line in text.splitlines():
        candidate = "\n".join(current + [line])
        if len(candidate) > limit and current:
            chunks.append("\n".join(current))
            current = [line]
        else:
            current.append(line)

    if current:
        chunks.append("\n".join(current))

    return chunks


async def send_long(message: discord.Message, text: str) -> None:
    for chunk in _chunk_text(text):
        await message.channel.send(chunk)


def normalize_command_text(text: str) -> str:
    raw = (text or "").strip()
    if raw.startswith("!"):
        raw = raw[1:].strip()
    return raw


def _format_guilds(client: discord.Client) -> str:
    guilds = sorted(client.guilds, key=lambda g: g.name.lower())
    if not guilds:
        return "가입한 서버가 없습니다."

    lines = ["가입한 서버 목록"]
    for guild in guilds:
        lines.append(f"- {guild.id} | {guild.name}")
    return "\n".join(lines)


def _format_here(message: discord.Message) -> str:
    guild = message.guild
    channel = message.channel

    if guild is None:
        return "DM에서는 사용할 수 없습니다."

    lines = [
        "현재 위치",
        f"- guild_id: {guild.id}",
        f"- guild_name: {guild.name}",
        f"- channel_id: {channel.id}",
        f"- channel_name: {getattr(channel, 'name', '(unknown)')}",
    ]
    return "\n".join(lines)


def _format_channels(guild: discord.Guild) -> str:
    lines = [
        f"guild: {guild.id} | {guild.name}",
        "",
        "[text channels]",
    ]

    text_channels = sorted(guild.text_channels, key=lambda c: c.position)
    if text_channels:
        for ch in text_channels:
            lines.append(f"- {ch.id} | {ch.name}")
    else:
        lines.append("- 없음")

    lines.append("")
    lines.append("[voice channels]")

    voice_channels = sorted(guild.voice_channels, key=lambda c: c.position)
    if voice_channels:
        for ch in voice_channels:
            lines.append(f"- {ch.id} | {ch.name}")
    else:
        lines.append("- 없음")

    return "\n".join(lines)


def _format_all(client: discord.Client) -> str:
    guilds = sorted(client.guilds, key=lambda g: g.name.lower())
    if not guilds:
        return "가입한 서버가 없습니다."

    lines: list[str] = ["전체 guild/channel 목록"]

    for guild in guilds:
        lines.append("")
        lines.append(f"guild: {guild.id} | {guild.name}")

        lines.append("[text channels]")
        text_channels = sorted(guild.text_channels, key=lambda c: c.position)
        if text_channels:
            for ch in text_channels:
                lines.append(f"- {ch.id} | {ch.name}")
        else:
            lines.append("- 없음")

        lines.append("[voice channels]")
        voice_channels = sorted(guild.voice_channels, key=lambda c: c.position)
        if voice_channels:
            for ch in voice_channels:
                lines.append(f"- {ch.id} | {ch.name}")
        else:
            lines.append("- 없음")

    return "\n".join(lines)


def _find_guild_by_id(client: discord.Client, guild_id: int) -> discord.Guild | None:
    return discord.utils.get(client.guilds, id=guild_id)


def _format_voice_where(data: dict) -> str:
    if not data.get("connected"):
        return "현재 음성 연결 없음"

    lines = [
        "현재 음성 연결",
        f"- guild_id: {data.get('guildId')}",
        f"- guild_name: {data.get('guildName')}",
        f"- channel_id: {data.get('channelId')}",
        f"- channel_name: {data.get('channelName')}",
    ]
    return "\n".join(lines)


def is_readable_tts_text(text: str) -> tuple[bool, str]:
    clean = (text or "").strip()
    if not clean:
        return False, "빈 메시지입니다."
    if len(clean) > TTS_MAX_TEXT_LENGTH:
        return False, f"메시지가 너무 깁니다. 최대 {TTS_MAX_TEXT_LENGTH}자까지 읽습니다."
    return True, clean


def extract_say_text(text: str) -> tuple[bool, str | None]:
    normalized = normalize_command_text(text)
    lowered = normalized.lower()

    if lowered.startswith("say "):
        return True, normalized[4:].strip()
    if lowered == "say":
        return True, ""
    return False, None


async def play_tts_text(message: discord.Message, text: str) -> None:
    ok, result = is_readable_tts_text(text)
    if not ok:
        await message.channel.send(result)
        return

    where = voice_where()
    if not where.get("connected"):
        await message.channel.send("현재 음성채널에 입장되어 있지 않습니다. 먼저 명령 채널에서 join 해주세요.")
        return

    wav_path = synthesize_to_wav(result)
    data = voice_play(wav_path)

    await message.channel.send(
        "재생 요청 완료\n"
        f"- wavPath: `{data.get('wavPath')}`\n"
        f"- guild_id: {data.get('guildId')}\n"
        f"- channel_id: {data.get('channelId')}"
    )


async def handle_command_channel_command(client: discord.Client, message: discord.Message) -> bool:
    normalized = normalize_command_text(message.content)
    if not normalized:
        return False

    parts = normalized.split()
    cmd = parts[0].lower()

    if cmd == "help":
        await send_long(message, HELP_TEXT)
        return True

    if cmd == "ids":
        if len(parts) < 2:
            await message.channel.send(
                "사용법:\n"
                "`ids here`\n"
                "`ids guilds`\n"
                "`ids channels <guild_id>`\n"
                "`ids all`"
            )
            return True

        sub = parts[1].lower()

        if sub == "here":
            await message.channel.send(_format_here(message))
            return True

        if sub == "guilds":
            await send_long(message, _format_guilds(client))
            return True

        if sub == "channels":
            if len(parts) < 3:
                await message.channel.send("사용법: `ids channels <guild_id>`")
                return True

            try:
                guild_id = int(parts[2])
            except ValueError:
                await message.channel.send(f"guild_id가 숫자가 아닙니다: {parts[2]}")
                return True

            guild = _find_guild_by_id(client, guild_id)
            if guild is None:
                await message.channel.send(f"guild를 찾을 수 없습니다: {guild_id}")
                return True

            await send_long(message, _format_channels(guild))
            return True

        if sub == "all":
            await send_long(message, _format_all(client))
            return True

        await message.channel.send(
            "알 수 없는 하위 명령입니다.\n"
            "사용 가능:\n"
            "`ids here`\n"
            "`ids guilds`\n"
            "`ids channels <guild_id>`\n"
            "`ids all`"
        )
        return True

    if cmd == "where":
        try:
            data = voice_where()
            await send_long(message, _format_voice_where(data))
        except Exception as e:
            await message.channel.send(f"voice 상태 조회 실패: {e}")
        return True

    if cmd == "join":
        if len(parts) < 3:
            await message.channel.send("사용법: `join <guild_id> <voice_channel_id>`")
            return True

        try:
            guild_id = int(parts[1])
        except ValueError:
            await message.channel.send(f"guild_id가 숫자가 아닙니다: {parts[1]}")
            return True

        try:
            voice_channel_id = int(parts[2])
        except ValueError:
            await message.channel.send(f"voice_channel_id가 숫자가 아닙니다: {parts[2]}")
            return True

        try:
            data = voice_join(guild_id, voice_channel_id)
            await message.channel.send(
                "입장 완료\n"
                f"- guild_id: {data.get('guildId')}\n"
                f"- guild_name: {data.get('guildName')}\n"
                f"- channel_id: {data.get('channelId')}\n"
                f"- channel_name: {data.get('channelName')}"
            )
        except Exception as e:
            await message.channel.send(f"입장 실패: {e}")
        return True

    if cmd == "leave":
        try:
            data = voice_leave()
            await message.channel.send(data.get("message") or "퇴장 완료")
        except Exception as e:
            await message.channel.send(f"퇴장 실패: {e}")
        return True

    if cmd == "say":
        say_text = normalized[4:].strip() if len(normalized) >= 4 else ""
        if not say_text:
            await message.channel.send("사용법: `say <text>`")
            return True
        try:
            await play_tts_text(message, say_text)
        except Exception as e:
            await message.channel.send(f"TTS 재생 실패: {e}")
        return True

    if cmd == "leaveguild":
        if not _is_admin(message):
            await message.channel.send("이 명령은 관리자만 사용할 수 있습니다.")
            return True

        if len(parts) < 2:
            await message.channel.send("사용법: `leaveguild <guild_id>`")
            return True

        try:
            guild_id = int(parts[1])
        except ValueError:
            await message.channel.send(f"guild_id가 숫자가 아닙니다: {parts[1]}")
            return True

        guild = _find_guild_by_id(client, guild_id)
        if guild is None:
            await message.channel.send(f"guild를 찾을 수 없습니다: {guild_id}")
            return True

        try:
            current_voice = voice_where()
        except Exception:
            current_voice = {"connected": False}

        if current_voice.get("connected") and str(current_voice.get("guildId")) == str(guild_id):
            try:
                voice_leave()
            except Exception as e:
                await message.channel.send(f"서버 퇴장 전 음성 연결 해제 실패: {e}")
                return True

        guild_name = guild.name
        try:
            await guild.leave()
            await message.channel.send(f"서버에서 퇴장했습니다.\n- guild_id: {guild_id}\n- guild_name: {guild_name}")
        except Exception as e:
            await message.channel.send(f"서버 퇴장 실패: {e}")
        return True

    return False


async def handle_tts_channel_input(client: discord.Client, message: discord.Message) -> bool:
    normalized = normalize_command_text(message.content)
    if not normalized:
        return False

    parts = normalized.split()
    cmd = parts[0].lower()

    if cmd == "help":
        await send_long(message, HELP_TEXT)
        return True

    if cmd == "where":
        try:
            data = voice_where()
            await send_long(message, _format_voice_where(data))
        except Exception as e:
            await message.channel.send(f"voice 상태 조회 실패: {e}")
        return True

    is_say, say_text = extract_say_text(message.content)
    if is_say:
        if not say_text:
            await message.channel.send("사용법: `say <text>` 또는 그냥 메시지를 보내면 읽습니다.")
            return True
        try:
            await play_tts_text(message, say_text)
        except Exception as e:
            await message.channel.send(f"TTS 재생 실패: {e}")
        return True

    if cmd in {"join", "leave", "ids", "leaveguild"}:
        await message.channel.send("이 명령은 명령 채널에서 사용해주세요.")
        return True

    try:
        await play_tts_text(message, message.content)
    except Exception as e:
        await message.channel.send(f"TTS 재생 실패: {e}")
    return True