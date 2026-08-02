import asyncio
from src.prava_client import prava_charge_mandate
from src.config import settings
import json

async def main():
    test_card = {
        "number": "4242424242424242",
        "exp_month": "12",
        "exp_year": "2030",
        "cvc": "123"
    }
    
    # 55 INR to simulate a small amount
    try:
        payment = await prava_charge_mandate(
            settings.prava_mandate_id,
            55.0,
            card=test_card
        )
        print("RETURNED PAYMENT:", json.dumps(payment, indent=2))
    except Exception as e:
        print("EXCEPTION:", e)

if __name__ == "__main__":
    asyncio.run(main())
