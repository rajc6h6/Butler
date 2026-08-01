"""Mocked unit tests for src/zepto_client.py — Task 9, Step 1 (TDD).

These tests patch `src.zepto_client._mcp_call` so they run fully offline.
Run:  pytest tests/test_zepto_client.py -v
"""

from unittest.mock import AsyncMock, patch

import pytest


@pytest.mark.asyncio
async def test_search_returns_list():
    """zepto_search_products must wrap the raw MCP text in {"raw_text": ...}."""
    mock_text = "1. Amul Toned Milk 500ml \u20b928\n2. Mother Dairy Full Cream 500ml \u20b932"
    with patch(
        "src.zepto_client._mcp_call",
        new=AsyncMock(return_value=mock_text),
    ):
        from src.zepto_client import zepto_search_products

        results = await zepto_search_products("milk")
    assert len(results) == 1
    assert results[0]["raw_text"] == mock_text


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
    """zepto_place_order must return the raw response string from _mcp_call."""
    raw_response = "Order placed successfully! Order ID: ZO123, arriving in ~12 min."
    with patch(
        "src.zepto_client._mcp_call",
        new=AsyncMock(return_value=raw_response),
    ):
        from src.zepto_client import zepto_place_order

        result = await zepto_place_order("token123", "cvv123")
    # zepto_place_order returns the raw text; graph.py extracts order_id
    assert result == raw_response


@pytest.mark.asyncio
async def test_add_to_cart_calls_mcp():
    """zepto_add_to_cart must invoke _mcp_call with the real server tool name."""
    mock_call = AsyncMock(return_value=None)
    with patch("src.zepto_client._mcp_call", new=mock_call):
        from src.zepto_client import zepto_add_to_cart

        await zepto_add_to_cart("SKU_ABC", 3)
    # Real tool name is update_cart (not add_to_cart); productVariantId is the SKU key.
    mock_call.assert_called_once_with("update_cart", {"productVariantId": "SKU_ABC", "quantity": 3})
