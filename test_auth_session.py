import asyncio
import httpx
from src.config import settings

async def main():
    async with httpx.AsyncClient() as client:
        # Try authorizing the session directly
        for endpoint in ["/charge", "/authorize", "/payment"]:
            print(f"Testing {endpoint}")
            resp = await client.post(
                f"https://sandbox.api.prava.space/v1/sessions/ses_01KYZHYT12VJT3YHCXZ3DG9SZE{endpoint}",
                headers={"Authorization": f"Bearer {settings.prava_secret_key}"},
                json={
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
