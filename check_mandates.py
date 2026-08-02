import asyncio
import httpx
from src.config import settings

async def main():
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            "https://sandbox.api.prava.space/v1/mandates",
            headers={"Authorization": f"Bearer {settings.prava_secret_key}"}
        )
        print(resp.status_code)
        if resp.status_code == 200:
            print(resp.json())
        else:
            print(resp.text)

asyncio.run(main())
