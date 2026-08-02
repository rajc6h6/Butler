import asyncio
from src.zepto_client import _mcp_call

async def main():
    print("Testing select_saved_address...")
    res = await _mcp_call("select_saved_address", {"userAddressId": "ee694d1f-84b7-4ba8-ab5f-c9735c7daf10"})
    with open("mcp_addresses.txt", "w", encoding="utf-8") as f:
        f.write(res)
    
if __name__ == "__main__":
    asyncio.run(main())
