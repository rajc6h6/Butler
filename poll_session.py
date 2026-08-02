import asyncio
import httpx
import sys
from src.config import settings

async def main():
    if len(sys.argv) < 2:
        print("Usage: python poll_session.py <session_id>")
        return
        
    session_id = sys.argv[1]
    
    async with httpx.AsyncClient() as client:
        print(f"Polling session {session_id} for completion...")
        for _ in range(60): # 5 mins
            resp = await client.get(
                f"https://sandbox.api.prava.space/v1/sessions/{session_id}/payment-result",
                headers={"Authorization": f"Bearer {settings.prava_secret_key}"}
            )
            if resp.status_code == 200:
                data = resp.json()
                if data.get("status") == "APPROVED":
                    print("\nAPPROVED! Response data:")
                    print(data)
                    return
            await asyncio.sleep(5)
            print(".", end="", flush=True)
        print("\nTimed out.")

if __name__ == "__main__":
    asyncio.run(main())
