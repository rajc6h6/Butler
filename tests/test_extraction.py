from unittest.mock import AsyncMock, patch

import httpx
import pytest
import respx

from src.config import settings
from src.extraction import extract
from src.models import IngestEvent, ParsedList

MOCK_ITEMS = [
    {"raw_name": "aata", "qty": 2.0, "unit": "kg", "confidence": 0.95},
    {"raw_name": "doodh", "qty": 0.5, "unit": "L", "confidence": 0.88},
    {"raw_name": "kela", "qty": 12.0, "unit": "pcs", "confidence": 0.79},
]


async def test_extract_from_photo():
    event = IngestEvent(
        modality="photo", from_number="+91x", message_id="m1", raw_bytes=b"fake_jpg"
    )
    with patch("src.extraction._call_gemini_vision", new_callable=AsyncMock) as mock_v:
        mock_v.return_value = MOCK_ITEMS
        result = await extract(event)
    assert isinstance(result, ParsedList)
    assert len(result.items) == 3
    assert result.items[0].raw_name == "aata"


async def test_extract_from_text():
    event = IngestEvent(
        modality="text", from_number="+91x", message_id="m2", raw_text="2 kg aata, 500g doodh"
    )
    with patch("src.extraction._call_gemini_text", new_callable=AsyncMock) as mock_t:
        mock_t.return_value = MOCK_ITEMS
        result = await extract(event)
    assert isinstance(result, ParsedList)
    assert len(result.items) == 3


async def test_extract_photo_raises_on_empty_bytes():
    event = IngestEvent(modality="photo", from_number="+91x", message_id="m3", raw_bytes=b"")
    with pytest.raises(ValueError, match="empty"):
        await extract(event)


@respx.mock
async def test_gemini_request_keeps_api_key_out_of_url(monkeypatch):
    monkeypatch.setattr(settings, "gemini_api_key", "test-gemini-key")
    route = respx.post(
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"{settings.gemini_model}:generateContent"
    ).mock(
        return_value=httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": '{"items": []}'}]}}]},
        )
    )

    event = IngestEvent(modality="text", from_number="+91x", message_id="m4", raw_text="doodh")
    result = await extract(event)

    assert result.items == []
    request = route.calls[0].request
    assert "key=" not in str(request.url)
    assert request.headers["x-goog-api-key"] == "test-gemini-key"
