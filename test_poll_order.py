import asyncio
import httpx
from src.config import settings

async def main():
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://sandbox.api.prava.space/v1/orders/ord_01KYZK7WCGEDGMSWQA1PSPEXQP/payment-result",
            headers={"Authorization": f"Bearer {settings.prava_secret_key}"}
        )
        print(resp.status_code)
        try:
            print(resp.json())
        except:
            print(resp.text)

asyncio.run(main())
