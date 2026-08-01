from unittest.mock import AsyncMock, patch

import pytest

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
    with patch("src.extraction._call_gpt4o_vision", new_callable=AsyncMock) as mock_v:
        mock_v.return_value = MOCK_ITEMS
        result = await extract(event)
    assert isinstance(result, ParsedList)
    assert len(result.items) == 3
    assert result.items[0].raw_name == "aata"


async def test_extract_from_text():
    event = IngestEvent(
        modality="text", from_number="+91x", message_id="m2", raw_text="2 kg aata, 500g doodh"
    )
    with patch("src.extraction._call_gpt4o_text", new_callable=AsyncMock) as mock_t:
        mock_t.return_value = MOCK_ITEMS
        result = await extract(event)
    assert isinstance(result, ParsedList)
    assert len(result.items) == 3


async def test_extract_photo_raises_on_empty_bytes():
    event = IngestEvent(modality="photo", from_number="+91x", message_id="m3", raw_bytes=b"")
    with pytest.raises(ValueError, match="empty"):
        await extract(event)
