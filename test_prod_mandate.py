import asyncio
import httpx
from src.config import settings

async def main():
    async with httpx.AsyncClient() as client:
        print("Testing POST /v1/mandates on prod URL")
        resp = await client.get(
            f"https://api.prava.space/v1/mandates",
            headers={"Authorization": f"Bearer {settings.prava_secret_key}"}
        )
        print(resp.status_code)
        try:
            print(resp.json())
        except:
            print(resp.text)

asyncio.run(main())
