"""Tests for src/graph.py — Task 6 Step 2 (TDD).

DRY_RUN=true is forced for all tests so node_payment is never reached.
All external I/O is patched; no real DB, Zepto, Prava, or Linq calls.
"""
import os
from unittest.mock import AsyncMock, patch

import pytest

from src.models import (
    IngestEvent,
    ParsedItem,
    ParsedList,
    ResolvedCart,
    ResolvedItem,
)

os.environ["DRY_RUN"] = "true"

_PARSED = ParsedList(
    items=[ParsedItem(raw_name="doodh", qty=1.0, unit="L", confidence=0.9)]
)
_CART = ResolvedCart(
    items=[
        ResolvedItem(
            sku_id="Z1",
            name="Amul Milk",
            brand="Amul",
            size="500ml",
            unit_price_inr=28.0,
            qty=1,
        )
    ]
)


@pytest.mark.asyncio
async def test_dry_run_does_not_call_order_placement():
    """In dry-run mode, neither _zepto_order_placement nor _prava_charge is called."""
    from src.graph import run_butler

    event = IngestEvent(
        modality="text",
        from_number="+91x",
        message_id="m1",
        raw_text="doodh 1L",
    )
    with (
        patch("src.graph.extract", new=AsyncMock(return_value=_PARSED)),
        patch(
            "src.graph.send_confirmation_request",
            new=AsyncMock(return_value="I read..."),
        ),
        patch(
            "src.confirm.handle_confirmation_reply",
            new=AsyncMock(return_value=(True, None)),
        ),
        patch("src.graph.resolve_cart", new=AsyncMock(return_value=_CART)),
        patch(
            "src.graph.check_budget", new=AsyncMock(return_value=(True, "OK"))
        ),
        patch(
            "src.graph._zepto_order_placement", new_callable=AsyncMock
        ) as mock_o,
        patch("src.graph._prava_charge", new_callable=AsyncMock) as mock_p,
        patch("src.graph.send_linq_message", new_callable=AsyncMock),
    ):
        result = await run_butler(event, household_id="hh1", conn=None)

    assert mock_o.call_count == 0, "order_placement must NOT be called in dry-run"
    assert mock_p.call_count == 0, "prava charge must NOT be called in dry-run"
    assert "DRY RUN" in result or "dry run" in result.lower()


@pytest.mark.asyncio
async def test_budget_blocked_sends_block_message():
    """When budget check fails, the result contains a budget-related message."""
    from src.graph import run_butler

    event = IngestEvent(
        modality="text",
        from_number="+91x",
        message_id="m2",
        raw_text="doodh 1L",
    )
    with (
        patch("src.graph.extract", new=AsyncMock(return_value=_PARSED)),
        patch(
            "src.graph.send_confirmation_request",
            new=AsyncMock(return_value="I read..."),
        ),
        patch(
            "src.confirm.handle_confirmation_reply",
            new=AsyncMock(return_value=(True, None)),
        ),
        patch("src.graph.resolve_cart", new=AsyncMock(return_value=_CART)),
        patch(
            "src.graph.check_budget",
            new=AsyncMock(return_value=(False, "Over budget")),
        ),
        patch("src.graph.send_linq_message", new_callable=AsyncMock),
    ):
        result = await run_butler(event, household_id="hh1", conn=None)

    assert "budget" in result.lower() or "Over" in result
