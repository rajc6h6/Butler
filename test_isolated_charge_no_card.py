import asyncio
import sys
from src.prava_client import prava_charge_mandate

async def main():
    if len(sys.argv) < 2:
        print("Usage: python test_isolated_charge_no_card.py <MANDATE_ID>")
        sys.exit(1)
        
    mandate_id = sys.argv[1]
    
    try:
        print(f"Charging mandate {mandate_id} without card...")
        resp = await prava_charge_mandate(mandate_id, 1000.0)
        print("Response:", resp)
    except Exception as e:
        print("Error:", e)

if __name__ == "__main__":
    asyncio.run(main())
