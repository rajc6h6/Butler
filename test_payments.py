import asyncio
import httpx
from src.config import settings

async def main():
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://sandbox.api.prava.space/v1/payments",
            headers={"Authorization": f"Bearer {settings.prava_secret_key}"},
            json={
                "mandate_id": "mdt_01KYZK4D3AQ8Q1846HW8HNDT28",
                "amount": "1000.00",
                "currency": "INR",
                "card": {
                    "number": "4622943123137789",
                    "cvv": "757",
                    "otp": "456789"
                }
            }
        )
        print(resp.status_code)
        try:
            print(resp.json())
        except:
            print(resp.text)

asyncio.run(main())
