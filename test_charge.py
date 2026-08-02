import asyncio
import httpx
from src.config import settings

async def main():
    async with httpx.AsyncClient() as client:
        # Try a few common charge endpoints
        for endpoint in ["/charges", "/mandates/charge", "/payments"]:
            print(f"Testing {endpoint}")
            resp = await client.post(
                f"https://sandbox.api.prava.space/v1{endpoint}",
                headers={"Authorization": f"Bearer {settings.prava_secret_key}"},
                json={
                    "mandate_id": "mnd_test123",
                    "amount": 1000,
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
