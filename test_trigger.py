import asyncio
import httpx
import uuid

async def main():
    async with httpx.AsyncClient(timeout=60.0) as client:
        def make_payload(text):
            return {
                "event_type": "message.received",
                "data": {
                    "sender_handle": {"handle": "+916204781284"},
                    "id": str(uuid.uuid4()),
                    "parts": [{"type": "text", "value": text}]
                }
            }

        # Step 1: Send '1L milk'
        print("Sending '1L milk'...")
        r1 = await client.post("http://127.0.0.1:8000/webhook/linq", json=make_payload("1L milk"))
        print("Response 1:", r1.json())
        
        print("Waiting 10s for graph to process...")
        await asyncio.sleep(10)
        
        # Step 2: Send correction
        print("Sending correction 'actually make it Amul Gold'...")
        r2 = await client.post("http://127.0.0.1:8000/webhook/linq", json=make_payload("actually make it Amul Gold"))
        print("Response 2:", r2.json())
        
        print("Waiting 10s for graph to process...")
        await asyncio.sleep(10)
        
        # Step 3: Send 'Y'
        print("Sending 'Y'...")
        r3 = await client.post("http://127.0.0.1:8000/webhook/linq", json=make_payload("Y"))
        print("Response 3:", r3.json())

if __name__ == "__main__":
    asyncio.run(main())
