import asyncio
import httpx
from src.config import settings

async def main():
    async with httpx.AsyncClient() as client:
        txn_id = "txn_01KYZK9HHDTAMGTKJ03YRFSV0G"
        for endpoint in ["/verify", "/capture", "/otp", "/submit", "/charge"]:
            print(f"Testing {endpoint}")
            resp = await client.post(
                f"https://sandbox.api.prava.space/v1/transactions/{txn_id}{endpoint}",
                headers={"Authorization": f"Bearer {settings.prava_secret_key}"},
                json={"otp": "456789"}
            )
            print(resp.status_code)
            if resp.status_code != 404:
                try:
                    print(resp.json())
                except:
                    print(resp.text)

asyncio.run(main())
