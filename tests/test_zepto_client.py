"""Mocked unit tests for src/zepto_client.py — Task 9, Step 1 (TDD).

These tests patch `src.zepto_client._mcp_call` so they run fully offline.
Run:  pytest tests/test_zepto_client.py -v
"""

from unittest.mock import AsyncMock, patch

import pytest


@pytest.mark.asyncio
async def test_search_returns_list():
    """zepto_search_products must return the list from _mcp_call."""
    mock_result = [
        {
            "sku_id": "Z1",
            "name": "Amul Milk",
            "brand": "Amul",
            "size": "500ml",
            "unit_price_inr": 28.0,
        }
    ]
    with patch(
        "src.zepto_client._mcp_call",
        new=AsyncMock(return_value=mock_result),
    ):
        from src.zepto_client import zepto_search_products

        results = await zepto_search_products("milk")
    assert results[0]["sku_id"] == "Z1"
    assert results[0]["name"] == "Amul Milk"


@pytest.mark.asyncio
async def test_search_returns_empty_list_on_none():
    """zepto_search_products must return [] when _mcp_call returns None."""
    with patch(
        "src.zepto_client._mcp_call",
        new=AsyncMock(return_value=None),
    ):
        from src.zepto_client import zepto_search_products

        results = await zepto_search_products("nonexistent_item_xyz")
    assert results == []


@pytest.mark.asyncio
async def test_place_order_returns_order_id():
    """zepto_place_order must return the order_id string."""
    with patch(
        "src.zepto_client._mcp_call",
        new=AsyncMock(return_value={"order_id": "ZO123"}),
    ):
        from src.zepto_client import zepto_place_order

        order_id = await zepto_place_order("token123", "cvv123")
    assert order_id == "ZO123"


@pytest.mark.asyncio
async def test_add_to_cart_calls_mcp():
    """zepto_add_to_cart must invoke _mcp_call with correct tool name."""
    mock_call = AsyncMock(return_value=None)
    with patch("src.zepto_client._mcp_call", new=mock_call):
        from src.zepto_client import zepto_add_to_cart

        await zepto_add_to_cart("SKU_ABC", 3)
    mock_call.assert_called_once_with("add_to_cart", {"sku_id": "SKU_ABC", "quantity": 3})
