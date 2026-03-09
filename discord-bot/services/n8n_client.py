import time
from typing import Any

import requests

from config import N8N_WEBHOOK_URL, WEBHOOK_SHARED_SECRET


def call_n8n(author: str, content: str, message_id: str, channel_id: str) -> dict[str, Any]:
    payload = {
        "author": author,
        "content": content,
        "messageId": message_id,
        "channelId": channel_id,
        "ts": int(time.time()),
    }

    response = requests.post(
        N8N_WEBHOOK_URL,
        json=payload,
        headers={"X-Webhook-Secret": WEBHOOK_SHARED_SECRET},
        timeout=180,
    )
    response.raise_for_status()

    try:
        return response.json()
    except Exception:
        text = (response.text or "").strip()[:1200]
        return {
            "ok": False,
            "phase": "error",
            "accepted": False,
            "jobId": None,
            "message": f"Non-JSON response from n8n (status={response.status_code})\n{text}",
        }


def format_reply(result: dict[str, Any]) -> str:
    ok = result.get("ok", False)
    phase = (result.get("phase") or "").strip()
    accepted = bool(result.get("accepted", False))
    job_id = (result.get("jobId") or "").strip()

    if ok and accepted and phase == "queued":
        if job_id:
            return f"대기열 등록 완료\njobId: `{job_id}`"
        return "대기열 등록 완료"

    stdout = (result.get("stdout") or "").strip()
    stderr = (result.get("stderr") or "").strip()
    exit_code = result.get("exitCode", None)

    body = stdout if stdout else "(stdout 없음)"
    if stderr:
        body += "\n\n[stderr]\n" + stderr

    body = body[:1800]

    prefix = f"ok={ok} exit={exit_code}"
    return f"{prefix}\n```\n{body}\n```"