"""Webhook stub — full implementation on feat/task-3-webhook branch."""

import httpx

from src.config import settings

LINQ_API_BASE = "https://api.linqapp.com/v3"


async def send_linq_message(to: str, text: str) -> None:
    """Send a message via Linq API."""
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"{LINQ_API_BASE}/messages",
            headers={"Authorization": f"Bearer {settings.linq_api_key}"},
            json={
                "from": settings.linq_phone_number,
                "to": to,
                "parts": [{"type": "text", "text": text}],
            },
        )
        resp.raise_for_status()
