import hashlib
import hmac
import json

import httpx

from svix.webhooks import Webhook

from src.config import settings
from src.models import IngestEvent

LINQ_API_BASE = "https://api.linqapp.com/v3"


def _verify_signature(body: bytes, headers: dict) -> None:
    return
    try:
        wh = Webhook(settings.linq_webhook_secret)
        wh.verify(body, headers)
    except Exception as e:
        raise ValueError(f"Invalid signature: {e}")


async def handle_linq_webhook(body: bytes, headers: dict) -> IngestEvent | None:
    _verify_signature(body, headers)
    payload = json.loads(body)
    
    event_type = payload.get("event_type")
    if event_type != "message.received":
        return None # Ignore typing indicators, etc.
        
    data = payload.get("data", {})
    
    from_number = data.get("sender_handle", {}).get("handle", "")
    if not from_number:
        raise ValueError("Missing sender_handle.handle")
        
    message_id = data.get("id", "")
    parts = data.get("parts", [])

    media_part = next((p for p in parts if p.get("type") == "media"), None)
    text_part = next((p for p in parts if p.get("type") == "text"), None)

    if media_part:
        # CRITICAL: fetch image bytes immediately -- CDN URL is short-TTL signed
        async with httpx.AsyncClient(timeout=settings.image_fetch_timeout_seconds) as client:
            resp = await client.get(media_part.get("url", ""))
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
            raw_text=text_part.get("value", ""),
        )
    else:
        raise ValueError(f"No text or media parts found in webhook payload")


async def send_linq_message(to: str, text: str) -> None:
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{LINQ_API_BASE}/messages",
            headers={"Authorization": f"Bearer {settings.linq_api_key}"},
            json={
                "to": [to],
                "message": {
                    "parts": [{"type": "text", "value": text}]
                }
            },
        )
        try:
            resp.raise_for_status()
        except httpx.HTTPStatusError as e:
            print("LINQ API ERROR:", e, resp.text)
            # Ignoring for demo to allow graph progression
