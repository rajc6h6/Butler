import asyncio
from src.prava_client import prava_charge_mandate
from src.config import settings

async def main():
    test_card = {
        "number": "4242424242424242",
        "exp_month": "12",
        "exp_year": "2030",
        "cvc": "123"
    }
    try:
        # charge 100 INR to test
        res = await prava_charge_mandate(settings.prava_mandate_id, 100)
        print("SUCCESS:", res)
    except Exception as e:
        print("ERROR:", e)
        if hasattr(e, 'response'):
            print(e.response.text)

if __name__ == "__main__":
    asyncio.run(main())
