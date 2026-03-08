import os
import time
import requests
import discord

TOKEN = os.environ.get("DISCORD_BOT_TOKEN", "").strip()
CHANNEL_ID = int(os.environ.get("DISCORD_CHANNEL_ID", "0"))
WEBHOOK_URL = os.environ.get("N8N_WEBHOOK_URL", "").strip()
SECRET = os.environ.get("WEBHOOK_SHARED_SECRET", "").strip()

if not TOKEN or not CHANNEL_ID or not WEBHOOK_URL or not SECRET:
    raise SystemExit(
        "Missing env vars. Required: DISCORD_BOT_TOKEN, DISCORD_CHANNEL_ID, N8N_WEBHOOK_URL, WEBHOOK_SHARED_SECRET"
    )

intents = discord.Intents.default()
intents.message_content = True
client = discord.Client(intents=intents)


def call_n8n(author: str, content: str, message_id: str, channel_id: str):
    payload = {
        "author": author,
        "content": content,
        "messageId": message_id,
        "channelId": channel_id,
        "ts": int(time.time()),
    }

    r = requests.post(
        WEBHOOK_URL,
        json=payload,
        headers={"X-Webhook-Secret": SECRET},
        timeout=180,
    )
    r.raise_for_status()

    try:
        return r.json()
    except Exception:
        text = (r.text or "").strip()
        text = text[:1200]
        return {
            "ok": False,
            "phase": "error",
            "accepted": False,
            "jobId": None,
            "message": f"Non-JSON response from n8n (status={r.status_code})\n{text}",
        }


def format_reply(result: dict) -> str:
    ok = result.get("ok", False)
    phase = (result.get("phase") or "").strip()
    accepted = bool(result.get("accepted", False))
    job_id = (result.get("jobId") or "").strip()
    message = (result.get("message") or "").strip()

    # ACK 응답 전용 표시
    if ok and accepted and phase == "queued":
        if job_id:
            return f"대기열 등록 완료\njobId: `{job_id}`"
        return "대기열 등록 완료"

    # 그 외는 기존 스타일 유지
    stdout = (result.get("stdout") or "").strip()
    stderr = (result.get("stderr") or "").strip()
    exit_code = result.get("exitCode", None)

    body = stdout if stdout else "(stdout 없음)"
    if stderr:
        body += "\n\n[stderr]\n" + stderr

    body = body[:1800]

    prefix = f"ok={ok} exit={exit_code}"
    return f"{prefix}\n```\n{body}\n```"


@client.event
async def on_ready():
    print(f"[discord-bot] ready: {client.user}", flush=True)


@client.event
async def on_message(message: discord.Message):
    print("[discord-bot] message:", message.channel.id, message.author, message.content, flush=True)

    if message.author.bot:
        return
    if not message.guild:
        return
    if message.channel.id != CHANNEL_ID:
        return

    text = (message.content or "").strip()
    if not text:
        return

    await message.channel.send("처리 중...")

    try:
        result = call_n8n(str(message.author), text, str(message.id), str(message.channel.id))
        await message.channel.send(format_reply(result))
    except Exception as e:
        await message.channel.send(f"에러: {e}")


client.run(TOKEN)