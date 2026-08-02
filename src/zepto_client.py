"""Zepto MCP client via mcp-remote.

Auth: run once: npx mcp-remote https://mcp.zepto.co.in/mcp
Token cached by mcp-remote in ~/.mcp-auth after OTP flow completes.

Live tool names (verified 2026-08-01 against https://mcp.zepto.co.in/mcp):
  search_products, update_cart, create_order, create_online_payment_order,
  create_wallet_order, get_payment_methods, select_saved_address, …

NOTE: The Zepto MCP server returns *human-readable text*, not JSON.
_mcp_call therefore returns the raw text string; callers parse as needed.

WARNING: Zepto has NO sandbox.  Every call to create_order is a real,
fulfilled order with real money.  The DRY_RUN guard in src/graph.py MUST be
confirmed True before this module is wired into the live graph.
"""

import hashlib
import json
from pathlib import Path

ZEPTO_MCP_URL = "https://mcp.zepto.co.in/mcp"

# mcp-remote keys its cache files by md5(server_url)
_CACHE_KEY = hashlib.md5(ZEPTO_MCP_URL.encode()).hexdigest()  # 9b36d85502a1fef918a5db7d2b8d830b


def _load_token() -> str:
    """Read the Bearer access-token cached by ``mcp-remote`` in ~/.mcp-auth.

    mcp-remote stores tokens under:
      ~/.mcp-auth/mcp-remote-<version>/<md5(url)>_tokens.json

    We glob across the version directory so the code survives mcp-remote upgrades.
    """
    base = Path.home() / ".mcp-auth"
    candidates = sorted(base.glob(f"mcp-remote-*/{_CACHE_KEY}_tokens.json"), reverse=True)
    if not candidates:
        raise RuntimeError(
            "No Zepto MCP token found. "
            "Run: npx mcp-remote https://mcp.zepto.co.in/mcp  "
            "and complete the OTP flow first."
        )
    data = json.loads(candidates[0].read_text(encoding="utf-8"))
    return data["access_token"]


async def _mcp_call(tool: str, args: dict):
    """Low-level MCP call via the streamable-HTTP transport.

    Reads the OAuth Bearer token cached by mcp-remote and injects it as an
    Authorization header.

    Returns the raw text string from the first content block, or None if the
    response has no content.  Zepto's MCP server returns human-readable text
    (not JSON), so callers receive and handle the text directly.
    """
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client

    token = _load_token()
    headers = {"Authorization": f"Bearer {token}"}

    async with (
        streamablehttp_client(ZEPTO_MCP_URL, headers=headers) as (r, w, _),
        ClientSession(r, w) as session,
    ):
        await session.initialize()
        result = await session.call_tool(tool, args)
        if result.content:
            return result.content[0].text
    return None


async def zepto_search_products(query: str) -> list[dict]:
    """Search Zepto catalogue and return up to N product candidates.

    NOTE: Requires a store context to be set first (select_saved_address).
    Returns the raw text response from the Zepto MCP for now; the RESOLVE
    node in graph.py feeds this into GPT-4o for structured extraction.
    """
    text = await _mcp_call("search_products", {"query": query})
    # Zepto returns human-readable product listings, not JSON.
    # Return as a single-element list so callers get a consistent list[dict]
    # shape; graph.py's RESOLVE node will parse the text with GPT-4o.
    return [{"raw_text": text}] if text else []


async def zepto_list_saved_addresses() -> str:
    """List saved addresses on the Zepto account."""
    text = await _mcp_call("list_saved_addresses", {})
    return text or ""


async def zepto_select_saved_address(address_id: str) -> str:
    """Select a saved address by ID."""
    text = await _mcp_call("select_saved_address", {"userAddressId": address_id})
    return text or ""


async def zepto_add_to_cart(sku_id: str, qty: int) -> None:
    """Add / update a SKU in the Zepto cart.

    Real tool name on server: ``update_cart``
    Parameters use productVariantId + quantity (from search_products results).

    CAUTION: Only call inside a live, post-DRY_RUN flow.
    """
    await _mcp_call("update_cart", {"productVariantId": sku_id, "quantity": qty})


async def zepto_place_order() -> str:
    """Place the Zepto order and return the payment link URL.

    Real tool name on server: ``create_online_payment_order``.
    
    This calls the MCP to confirm the order and generate an online payment link,
    which can then be automated with Playwright.

    CAUTION: This triggers a REAL, FULFILLED, PAID order.
    Only call when DRY_RUN is confirmed False and payment is pre-approved.
    """
    result = await _mcp_call(
        "create_online_payment_order",
        {"confirmOrder": True},
    )
    # The response is human-readable text containing the payment link and/or order ID.
    return result or ""
