"""Prava payment session client (sandbox-safe REST implementation).

PRAVA_ENV must be "sandbox" during all development.
Production keys are only activated with deliberate intent — NOT here.

Prava flow:
  1. prava_create_session(amount, user_id) -> {session_id, iframe_url}
  2. Send user to /pay?session_id=... (served by src/server.py via ngrok)
  3. prava_poll_payment(session_id) -> {status, network_token, dynamic_cvv}
  4. On APPROVED: call zepto_add_to_cart + zepto_place_order (in graph.py)
"""
import asyncio

import httpx

from src.config import settings


def _base() -> str:
    return (
        "https://sandbox.api.prava.space/v1"
        if settings.prava_env == "sandbox"
        else "https://api.prava.space/v1"
    )


async def prava_create_session(amount_inr: float, user_id: str) -> dict:
    """Create a Prava checkout session and return {session_id, iframe_url}.

    The session_id is passed to /pay?session_id=... for the user to approve
    payment via the Prava SDK embed.
    """
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{_base()}/sessions",
            headers={"Authorization": f"Bearer {settings.prava_secret_key}"},
            json={
                "user_id": user_id,
                "total_amount": str(int(amount_inr)),
                "currency": "INR",
                "purchase_context": [
                    {
                        "merchant_details": {"name": "Zepto"},
                        "product_details": [],
                    }
                ],
            },
        )
        resp.raise_for_status()
        return resp.json()


async def prava_poll_payment(session_id: str, timeout_sec: int = 300) -> dict:
    """Poll Prava until payment reaches a terminal state (APPROVED / DECLINED).

    Polls every 5 seconds up to timeout_sec total.
    Raises TimeoutError if no terminal state is reached within the window.
    """
    async with httpx.AsyncClient() as client:
        for _ in range(timeout_sec // 5):
            resp = await client.get(
                f"{_base()}/sessions/{session_id}/payment-result",
                headers={"Authorization": f"Bearer {settings.prava_secret_key}"},
            )
            if resp.status_code == 200:
                data = resp.json()
                if data.get("status") in ("APPROVED", "DECLINED"):
                    return data
            await asyncio.sleep(5)
    raise TimeoutError("Payment polling timed out")


async def prava_charge_mandate(mandate_id: str, amount_inr: float, card: dict | None = None) -> dict:
    """Charge an existing mandate, optionally providing card details for AFA."""
    async with httpx.AsyncClient() as client:
        payload = {"amount": str(int(amount_inr)), "currency": "INR"}
        if card:
            payload["card"] = card
            
        resp = await client.post(
            f"{_base()}/mandates/{mandate_id}/charge",
            headers={"Authorization": f"Bearer {settings.prava_secret_key}"},
            json=payload,
        )
        resp.raise_for_status()
        return resp.json()
