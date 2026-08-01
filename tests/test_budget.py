from unittest.mock import AsyncMock, patch

from src.budget import check_budget
from src.models import ResolvedCart, ResolvedItem


def _cart(total: float):
    return ResolvedCart(
        items=[
            ResolvedItem(
                sku_id="X", name="Item", brand="B", size="1kg", unit_price_inr=total, qty=1
            )
        ]
    )


async def test_approved_within_limit():
    with patch("src.budget.get_monthly_spend", new=AsyncMock(return_value=5000.0)):
        approved, _ = await check_budget(_cart(1000.0), conn=None, household_id="hh1")
    assert approved is True


async def test_blocked_when_over():
    with patch("src.budget.get_monthly_spend", new=AsyncMock(return_value=14500.0)):
        approved, msg = await check_budget(_cart(1000.0), conn=None, household_id="hh1")
    assert approved is False and "budget" in msg.lower()


async def test_exactly_at_limit_approved():
    with patch("src.budget.get_monthly_spend", new=AsyncMock(return_value=14000.0)):
        approved, _ = await check_budget(_cart(1000.0), conn=None, household_id="hh1")
    assert approved is True


async def test_one_rupee_over_blocked():
    with patch("src.budget.get_monthly_spend", new=AsyncMock(return_value=14000.01)):
        approved, _ = await check_budget(_cart(1000.0), conn=None, household_id="hh1")
    assert approved is False
