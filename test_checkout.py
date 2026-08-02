import asyncio
import os
from src.zepto_client import zepto_place_order

async def main():
    print("Calling Zepto MCP to get payment link...")
    try:
        url = await zepto_place_order()
        print(f"Result URL from Zepto: {url}")
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())
