import asyncio
import sys
import codecs

sys.stdout = codecs.getwriter("utf-8")(sys.stdout.detach())

async def main():
    try:
        from src.zepto_client import _load_token, _mcp_call
        print("Setting location serviceability...")
        # Coordinates for HSR Layout, Bangalore (common Zepto service area)
        loc = await _mcp_call("get_location_serviceability", {"latitude": 12.9121, "longitude": 77.6446})
        print("Location set successfully.")

        print("\nSearching for 'aata' via authenticated Zepto MCP...")
        from src.zepto_client import zepto_search_products
        results = await zepto_search_products("aata")
        print("\n--- Search Results ---")
        for res in results:
            print(res)
    except Exception as e:
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(main())
