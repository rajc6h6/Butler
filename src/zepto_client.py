"""Zepto MCP client via mcp-remote.

Auth: run once: npx mcp-remote https://mcp.zepto.co.in/mcp
Token cached by mcp-remote after OTP flow completes.

WARNING: Zepto has NO sandbox.  Every call to order_placement is a real,
fulfilled order with real money.  The DRY_RUN guard in src/graph.py MUST be
confirmed True before this module is wired into the live graph.
"""

import json

ZEPTO_MCP_URL = "https://mcp.zepto.co.in/mcp"


async def _mcp_call(tool: str, args: dict):
    """Low-level MCP call via the streamable-HTTP transport.

    mcp-remote caches the OAuth token locally after the initial OTP flow,
    so subsequent calls authenticate transparently.
    """
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client

    async with (
        streamablehttp_client(ZEPTO_MCP_URL) as (r, w, _),
        ClientSession(r, w) as session,
    ):
        await session.initialize()
        result = await session.call_tool(tool, args)
        if result.content:
            return json.loads(result.content[0].text)
    return None


async def zepto_search_products(query: str) -> list[dict]:
    """Search Zepto catalogue and return up to N product candidates."""
    return await _mcp_call("search_products", {"query": query}) or []


async def zepto_add_to_cart(sku_id: str, qty: int) -> None:
    """Add a single SKU to the Zepto cart.

    CAUTION: Only call inside a live, post-DRY_RUN flow.
    """
    await _mcp_call("add_to_cart", {"sku_id": sku_id, "quantity": qty})


async def zepto_place_order(network_token: str, dynamic_cvv: str) -> str:
    """Place the Zepto order using Prava network token + dynamic CVV.

    Returns the Zepto order_id string.

    CAUTION: This triggers a REAL, FULFILLED, PAID order.
    Only call when DRY_RUN is confirmed False and payment is pre-approved.
    """
    result = await _mcp_call(
        "order_placement",
        {"network_token": network_token, "cvv": dynamic_cvv},
    )
    return result["order_id"]
