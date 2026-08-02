import asyncio
import httpx
from src.config import settings

async def main():
    async with httpx.AsyncClient() as client:
        # Try a few common charge endpoints
        for mandate_id in ["mnd_1234567890123456", "mnd_test123"]:
            print(f"Testing {mandate_id}")
            resp = await client.post(
                f"https://sandbox.api.prava.space/v1/mandates/{mandate_id}/charge",
                headers={"Authorization": f"Bearer {settings.prava_secret_key}"},
                json={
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
