import asyncio
import hmac
import hashlib
import json
import httpx
from src.config import settings

def _sign(body: bytes) -> str:
    return hmac.new(settings.linq_webhook_secret.encode(), body, hashlib.sha256).hexdigest()

async def main():
    payload = json.dumps({
        "from": "+916204781284",
        "id": "msg_live_123",
        "parts": [{"type": "text", "text": "2 kg aata, 1 L doodh, 12 pcs kela, 1 pcs sabun, 5 kg chawal, 100 g makhan"}]
    }).encode()
    
    headers = {
        "x-linq-signature": _sign(payload),
        "content-type": "application/json"
    }
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        print("Sending webhook to ngrok...")
        resp = await client.post("https://surround-entomb-unproven.ngrok-free.dev/webhook/linq", content=payload, headers=headers)
        print("Status:", resp.status_code)
        print("Response:", resp.json())

if __name__ == "__main__":
    asyncio.run(main())
