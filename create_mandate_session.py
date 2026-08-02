import asyncio
import httpx
from src.config import settings

async def main():
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            "https://sandbox.api.prava.space/v1/sessions",
            headers={"Authorization": f"Bearer {settings.prava_secret_key}"},
            json={
                "user_id": "raj_butler_user",
                "user_email": "you@example.com",
                "total_amount": "5000.00",
                "currency": "INR",
                "integration_type": "full_checkout",
                "callback_url": "https://dummy.ngrok.io/payment-done",
                "purchase_context": [{
                "merchant_details": { "name": "Zepto", "url": "https://www.zeptonow.com", "country_code_iso2": "IN" },
                "product_details": [{ "description": "Grocery order budget", "unit_price": "5000.00" }]
                }],
                "mandate_setup": {
                "intent": "mandate_setup",
                "recurring_frequency": "one_time",
                "merchant_scope": "listed",
                "max_charges": 1
                }
            }
        )
        print(resp.status_code)
        try:
            data = resp.json()
            print("IFRAME_URL=" + data.get("iframe_url", ""))
            print("SESSION_ID=" + data.get("session_id", ""))
        except:
            print(resp.text)

asyncio.run(main())
