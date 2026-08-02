import asyncio
import httpx
from src.config import settings
async def main():
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            f"https://sandbox.api.prava.space/v1/mandates/mnd_prompt1/charge",
            headers={"Authorization": f"Bearer {settings.prava_secret_key}"},
            json={
                "amount": "100.00",
                "card": {
                    "number": "4622943123137789",
                    "cvv": "757",
                    "otp": "456789"
                }
            }
        )
        print(resp.status_code, resp.text)
asyncio.run(main())
