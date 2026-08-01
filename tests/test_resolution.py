from unittest.mock import AsyncMock, patch

from src.models import ParsedItem, ParsedList, ResolvedItem
from src.resolution import _fuzzy_fallback, resolve_cart


def _parsed():
    return ParsedList(
        items=[
            ParsedItem(raw_name="doodh", qty=1.0, unit="L", confidence=0.9),
            ParsedItem(raw_name="aata", qty=2.0, unit="kg", confidence=0.95),
        ]
    )


AMUL = ResolvedItem(
    sku_id="ZS001", name="Amul Taza Milk", brand="Amul", size="500ml", unit_price_inr=28.0, qty=1
)
ASHIRVAAD = ResolvedItem(
    sku_id="ZS002",
    name="Aashirvaad Atta",
    brand="Aashirvaad",
    size="2kg",
    unit_price_inr=135.0,
    qty=2,
)


async def test_resolves_from_preference():
    async def mock_find(conn, hid, raw):
        return AMUL if raw == "doodh" else None

    with (
        patch("src.resolution.find_preference", new=mock_find),
        patch("src.resolution._zepto_search", new_callable=AsyncMock) as mock_z,
        patch("src.resolution._llm_pick_best", new_callable=AsyncMock) as mock_llm,
    ):
        mock_z.return_value = [
            {
                "sku_id": "ZS002",
                "name": "Aashirvaad Atta",
                "brand": "Aashirvaad",
                "size": "2kg",
                "unit_price_inr": 135.0,
            }
        ]
        mock_llm.return_value = ASHIRVAAD
        cart = await resolve_cart(_parsed(), conn=None, household_id="hh1")

    milk = next(i for i in cart.items if "Milk" in i.name)
    assert milk.sku_id == "ZS001"


async def test_fuzzy_fallback_matches():
    candidates = [
        {
            "name": "Amul Taaza Milk 500ml",
            "sku_id": "X1",
            "brand": "Amul",
            "size": "500ml",
            "unit_price_inr": 30.0,
        }
    ]
    item = ParsedItem(raw_name="amul milk", qty=1.0, unit="L", confidence=0.5)
    result = await _fuzzy_fallback(item, candidates)
    assert result is not None and result.sku_id == "X1"


async def test_fuzzy_fallback_returns_none_on_no_match():
    candidates = [
        {
            "name": "Electronics Widget",
            "sku_id": "X2",
            "brand": "Generic",
            "size": "1pc",
            "unit_price_inr": 999.0,
        }
    ]
    item = ParsedItem(raw_name="doodh", qty=1.0, unit="L", confidence=0.4)
    assert await _fuzzy_fallback(item, candidates) is None
