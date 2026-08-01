# tests/test_server.py
import hmac, hashlib, json
import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, patch
from src.server import app
from src.config import settings
from src.models import IngestEvent

def _sign(body: bytes) -> str:
    return hmac.new(settings.linq_webhook_secret.encode(), body, hashlib.sha256).hexdigest()

TEXT_PAYLOAD = json.dumps({"from":"+919876543210","id":"m1",
                            "parts":[{"type":"text","text":"doodh 1L"}]}).encode()

@pytest.mark.asyncio
async def test_webhook_returns_200():
    event = IngestEvent(modality="text", from_number="+91x", message_id="m1", raw_text="doodh 1L")
    with patch("src.server.handle_linq_webhook", new=AsyncMock(return_value=event)), \
         patch("src.server.run_butler", new=AsyncMock(return_value="DRY RUN complete")), \
         patch("src.server.get_db", new=AsyncMock()):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            resp = await ac.post("/webhook/linq", content=TEXT_PAYLOAD,
                                 headers={"x-linq-signature": _sign(TEXT_PAYLOAD)})
    assert resp.status_code == 200 and resp.json()["status"] == "ok"
