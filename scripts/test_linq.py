import asyncio
import httpx
from src.config import settings

async def main():
    headers = {"Authorization": f"Bearer {settings.linq_api_key}"}
    payloads = [
        # 1. parts directly, text=...
        {
            "from": settings.linq_phone_number,
            "to": "+919876543210",
            "type": "text",
            "text": "test 1"
        },
        {
            "from": settings.linq_phone_number,
            "to": "+919876543210",
            "type": "text",
            "value": "test 2"
        },
        {
            "from": settings.linq_phone_number,
            "to": "+919876543210",
            "text": "test 3"
        },
        {
            "to": "+919876543210",
            "text": "test 4"
        }
    ]

    async with httpx.AsyncClient() as client:
        for p in payloads:
            print("Trying:", p)
            r = await client.post("https://api.linqapp.com/v3/messages", json=p, headers=headers)
            print(r.status_code, r.text)

if __name__ == "__main__":
    asyncio.run(main())
