import asyncio
import httpx
from src.config import settings

async def main():
    async with httpx.AsyncClient() as client:
        print("Testing POST /v1/mandates")
        resp = await client.post(
            f"https://sandbox.api.prava.space/v1/mandates",
            headers={"Authorization": f"Bearer {settings.prava_secret_key}"},
            json={
                "merchant_id": "Zepto",
                "amount_cap": "50000.00",
                "frequency": "one_time",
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
