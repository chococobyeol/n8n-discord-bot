from __future__ import annotations

import discord


class VoiceManager:
    def __init__(self):
        self.active_guild_id: int | None = None
        self.active_channel_id: int | None = None

    async def disconnect_all(self, client: discord.Client) -> int:
        count = 0

        for guild in client.guilds:
            vc = guild.voice_client
            if vc and vc.is_connected():
                try:
                    await vc.disconnect(force=True)
                    count += 1
                except Exception as e:
                    print(f"[voice] disconnect error guild={guild.id}: {e}", flush=True)

        self.active_guild_id = None
        self.active_channel_id = None
        return count

    async def join(self, client: discord.Client, guild_id: int, voice_channel_id: int) -> tuple[bool, str]:
        guild = discord.utils.get(client.guilds, id=guild_id)
        if guild is None:
            return False, f"guild를 찾을 수 없습니다: {guild_id}"

        channel = guild.get_channel(voice_channel_id)
        if channel is None:
            return False, f"channel을 찾을 수 없습니다: {voice_channel_id}"

        if not isinstance(channel, discord.VoiceChannel):
            return False, f"지정한 channel은 음성채널이 아닙니다: {voice_channel_id}"

        await self.disconnect_all(client)

        try:
            await channel.connect()
        except Exception as e:
            return False, f"음성채널 입장 실패: {e}"

        self.active_guild_id = guild.id
        self.active_channel_id = channel.id
        return True, f"입장 완료\n- guild_id: {guild.id}\n- guild_name: {guild.name}\n- channel_id: {channel.id}\n- channel_name: {channel.name}"

    def format_where(self, client: discord.Client) -> str:
        connected = []

        for guild in client.guilds:
            vc = guild.voice_client
            if vc and vc.is_connected():
                connected.append((guild, vc))

        if not connected:
            return "현재 음성 연결 없음"

        lines = ["현재 음성 연결"]
        for guild, vc in connected:
            channel = vc.channel
            lines.append(f"- guild_id: {guild.id}")
            lines.append(f"  guild_name: {guild.name}")
            lines.append(f"  channel_id: {channel.id if channel else '-'}")
            lines.append(f"  channel_name: {channel.name if channel else '-'}")

        lines.append("")
        lines.append(f"active_guild_id: {self.active_guild_id}")
        lines.append(f"active_channel_id: {self.active_channel_id}")
        return "\n".join(lines)


voice_manager = VoiceManager()