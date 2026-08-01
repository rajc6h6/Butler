from datetime import UTC, datetime
from unittest.mock import AsyncMock, patch

import pytest

from src.db import find_preference, get_monthly_spend, record_order, upsert_preference
from src.models import OrderRecord, ResolvedItem

FAKE_EMBEDDING = [0.0] * 1536


@pytest.fixture
async def conn(test_db):
    yield test_db


async def test_find_preference_returns_none_when_empty(conn):
    with patch("src.db._embed", new=AsyncMock(return_value=FAKE_EMBEDDING)):
        result = await find_preference(conn, "household_1", "doodh")
    assert result is None


async def test_upsert_and_find_preference(conn):
    item = ResolvedItem(
        sku_id="SKU123",
        name="Amul Taza Milk",
        brand="Amul",
        size="500ml",
        unit_price_inr=28.0,
        qty=1,
    )
    with patch("src.db._embed", new=AsyncMock(return_value=FAKE_EMBEDDING)):
        await upsert_preference(conn, "household_1", "doodh", item)
        found = await find_preference(conn, "household_1", "doodh")
    assert found is not None
    assert found.sku_id == "SKU123"


async def test_get_monthly_spend_zero_when_no_orders(conn):
    spend = await get_monthly_spend(conn, "household_1")
    assert spend == 0.0


async def test_record_order_accumulates_spend(conn):
    record = OrderRecord(
        household_id="household_1",
        order_id="Z001",
        amount_inr=500.0,
        items_json="[]",
        placed_at=datetime.now(UTC),
    )
    await record_order(conn, record)
    spend = await get_monthly_spend(conn, "household_1")
    assert spend == 500.0
