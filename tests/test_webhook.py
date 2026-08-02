import hashlib
import hmac
import json

import httpx
import pytest
import respx

from src.config import settings
from src.webhook import handle_linq_webhook, send_linq_message


def _sign(body: bytes) -> str:
    return hmac.new(settings.linq_webhook_secret.encode(), body, hashlib.sha256).hexdigest()


PHOTO_PAYLOAD = json.dumps(
    {
        "from": "+919876543210",
        "id": "msg_abc123",
        "parts": [{"type": "media", "url": "https://cdn.linqapp.com/img/test.jpg"}],
    }
).encode()

TEXT_PAYLOAD = json.dumps(
    {
        "from": "+919876543210",
        "id": "msg_def456",
        "parts": [{"type": "text", "text": "2 kg aata, doodh 2, kela dozen"}],
    }
).encode()


@respx.mock
async def test_photo_webhook_fetches_image_bytes():
    respx.get("https://cdn.linqapp.com/img/test.jpg").mock(
        return_value=httpx.Response(200, content=b"fake_image_bytes")
    )
    event = await handle_linq_webhook(PHOTO_PAYLOAD, _sign(PHOTO_PAYLOAD))
    assert event.modality == "photo"
    assert event.raw_bytes == b"fake_image_bytes"
    assert event.cdn_url is None  # must not store URL after fetching


async def test_text_webhook_parses_text():
    event = await handle_linq_webhook(TEXT_PAYLOAD, _sign(TEXT_PAYLOAD))
    assert event.modality == "text"
    assert event.raw_text == "2 kg aata, doodh 2, kela dozen"
    assert event.raw_bytes is None


async def test_invalid_signature_raises():
    with pytest.raises(ValueError, match="Invalid signature"):
        await handle_linq_webhook(PHOTO_PAYLOAD, "bad_signature")


@respx.mock
async def test_send_linq_message():
    respx.post("https://api.linqapp.com/v3/messages").mock(
        return_value=httpx.Response(200, json={"id": "sent_123"})
    )
    await send_linq_message("+919876543210", "Hello from butler")
    assert respx.calls.call_count == 1
    sent_body = json.loads(respx.calls[0].request.content)
    assert sent_body["to"] == ["+919876543210"]
    assert sent_body["message"]["parts"][0]["value"] == "Hello from butler"
