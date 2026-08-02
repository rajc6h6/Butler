import asyncio
import httpx

async def main():
    async with httpx.AsyncClient() as client:
        for path in ["/openapi.json", "/v1/openapi.json", "/docs", "/v1/docs", "/swagger.json"]:
            print(f"Testing {path}")
            resp = await client.get(f"https://sandbox.api.prava.space{path}")
            print(resp.status_code)
            if resp.status_code == 200:
                print(resp.text[:500])
                break

asyncio.run(main())
