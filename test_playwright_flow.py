import asyncio
import os
from src.state import ButlerState
from src.models import IngestEvent, ResolvedCart, ResolvedItem
from src.graph import node_payment
from unittest.mock import patch, AsyncMock
from src.config import settings

async def main():
    event = IngestEvent(
        modality="text",
        from_number="+919876543210",
        message_id="msg_test",
        raw_text="buy milk"
    )
    cart = ResolvedCart(
        items=[
            ResolvedItem(
                sku_id="mock_sku",
                name="Mock Milk",
                brand="Amul",
                size="500ml",
                unit_price_inr=30.0,
                qty=1
            )
        ]
    )
    state = ButlerState(
        event=event,
        household_id="hh_test",
        cart=cart,
        confirmed=True,
        budget_approved=True
    )

    # Mock prava payment to always succeed and return a dummy token
    async def mock_prava_charge(*args, **kwargs):
        return {
            "status": "APPROVED",
            "id": "app_test",
            "network_token": "4242424242424242",
            "dynamic_cvv": "123"
        }

    # Mock _zepto_add_to_cart to do nothing
    async def mock_add_to_cart(*args):
        pass
        
    # We will let _zpo actually call Zepto to get the link, or mock it if it hangs
    # Since Zepto MCP was hanging, let's mock _zpo to return a dummy URL 
    # to test playwright logic, or we can see if it actually works.
    # Actually, we want to see if Zepto Playwright automation fails on a real Zepto URL.
    # Let's let _zpo run for real.

    with (
        patch("src.graph.prava_charge_mandate", new=mock_prava_charge),
        patch("src.graph._zepto_add_to_cart", new=mock_add_to_cart),
    ):
        print("Running node_payment...")
        new_state = await node_payment(state)
        print("--- FINAL MESSAGE ---")
        print(new_state.final_message)

if __name__ == "__main__":
    asyncio.run(main())
