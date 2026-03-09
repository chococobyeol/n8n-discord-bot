from __future__ import annotations

import discord

from config import (
    COMMAND_CHANNEL_ID,
    COMMAND_GUILD_ID,
    DISCORD_CHANNEL_ID,
    TTS_CHANNEL_ID,
    TTS_GUILD_ID,
)
from handlers.command_handler import (
    handle_command_channel_command,
    handle_tts_channel_input,
)
from services.n8n_client import call_n8n, format_reply


def _is_command_channel(message: discord.Message) -> bool:
    if message.guild is None:
        return False
    if COMMAND_GUILD_ID <= 0 or COMMAND_CHANNEL_ID <= 0:
        return False
    return (
        message.guild.id == COMMAND_GUILD_ID
        and message.channel.id == COMMAND_CHANNEL_ID
    )


def _is_tts_channel(message: discord.Message) -> bool:
    if message.guild is None:
        return False
    if TTS_GUILD_ID <= 0 or TTS_CHANNEL_ID <= 0:
        return False
    return (
        message.guild.id == TTS_GUILD_ID
        and message.channel.id == TTS_CHANNEL_ID
    )


def _is_n8n_channel(message: discord.Message) -> bool:
    if message.guild is None:
        return False
    return message.channel.id == DISCORD_CHANNEL_ID


async def _handle_n8n_message(message: discord.Message) -> None:
    text = (message.content or "").strip()
    if not text:
        return

    await message.channel.send("처리 중...")

    result = call_n8n(
        author=str(message.author),
        content=text,
        message_id=str(message.id),
        channel_id=str(message.channel.id),
    )
    await message.channel.send(format_reply(result))


async def handle_message(client: discord.Client, message: discord.Message) -> None:
    print(
        "[discord-bot] message:",
        getattr(message.channel, "id", None),
        str(message.author),
        repr(message.content),
        flush=True,
    )

    if message.author.bot:
        return

    if message.guild is None:
        return

    # 1) 명령 채널
    if _is_command_channel(message):
        handled = await handle_command_channel_command(client, message)
        if handled:
            return

    # 2) TTS 채널
    if _is_tts_channel(message):
        handled = await handle_tts_channel_input(client, message)
        if handled:
            return

    # 3) 기존 n8n 채널
    if _is_n8n_channel(message):
        try:
            await _handle_n8n_message(message)
        except Exception as e:
            await message.channel.send(f"에러: {e}")
        return

    # 4) 그 외 채널은 무시
    return