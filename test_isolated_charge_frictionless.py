import asyncio
import httpx
from src.config import settings

async def main():
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://sandbox.api.prava.space/v1/mandates/mdt_01KYZK4D3AQ8Q1846HW8HNDT28/charge",
            headers={"Authorization": f"Bearer {settings.prava_secret_key}"},
            json={
                "amount": "1000.00",
                "currency": "INR",
                "card": {
                    "number": "4622943123137912",
                    "cvv": "999",
                    "expiry_month": "12",
                    "expiry_year": "2027"
                }
            }
        )
        print(resp.status_code)
        try:
            print(resp.json())
        except:
            print(resp.text)

asyncio.run(main())
