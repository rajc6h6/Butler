import hashlib
import hmac
import json

import httpx

from src.config import settings
from src.models import IngestEvent

LINQ_API_BASE = "https://api.linqapp.com/v3"


def _verify_signature(body: bytes, signature: str) -> None:
    expected = hmac.new(settings.linq_webhook_secret.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        raise ValueError("Invalid signature")


async def handle_linq_webhook(body: bytes, signature: str) -> IngestEvent:
    _verify_signature(body, signature)
    payload = json.loads(body)
    from_number = payload["from"]
    message_id = payload["id"]
    parts = payload.get("parts", [])

    media_part = next((p for p in parts if p.get("type") == "media"), None)
    text_part = next((p for p in parts if p.get("type") == "text"), None)

    if media_part:
        # CRITICAL: fetch image bytes immediately -- CDN URL is short-TTL signed
        async with httpx.AsyncClient(timeout=settings.image_fetch_timeout_seconds) as client:
            resp = await client.get(media_part["url"])
            resp.raise_for_status()
            image_bytes = resp.content
        return IngestEvent(
            modality="photo",
            from_number=from_number,
            message_id=message_id,
            raw_bytes=image_bytes,
            cdn_url=None,
        )
    elif text_part:
        return IngestEvent(
            modality="text",
            from_number=from_number,
            message_id=message_id,
            raw_text=text_part["text"],
        )
    else:
        raise ValueError(f"Unrecognised webhook payload: {payload}")


async def send_linq_message(to: str, text: str) -> None:
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{LINQ_API_BASE}/messages",
            headers={"Authorization": f"Bearer {settings.linq_api_key}"},
            json={
                "from": settings.linq_phone_number,
                "to": to,
                "parts": [{"type": "text", "text": text}],
            },
        )
        resp.raise_for_status()
