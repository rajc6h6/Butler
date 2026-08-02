import sys
import asyncio
import re
from playwright.async_api import async_playwright

async def run_checkout(payment_text: str, network_token: str, cvv: str):
    # Extract URL from the text Zepto MCP returned
    # Assuming Zepto MCP returns something like: "Here is your payment link: https://zepto..."
    url_match = re.search(r'https?://[^\s]+', payment_text)
    if not url_match:
        print(f"Error: Could not find payment link in text: {payment_text}")
        sys.exit(1)
        
    payment_url = url_match.group(0)
    print(f"Navigating to payment URL: {payment_url}")

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context()
        page = await context.new_page()

        network_requests = []
        
        # Intercept POST requests to capture payload
        page.on(
            "request", 
            lambda req: network_requests.append(req) if req.method == "POST" else None
        )
        
        await page.goto(payment_url)
        
        # We need to fill the card details.
        # Since we don't have the exact Zepto DOM, we'll try common selectors,
        # but realistically this might fail unless we inspect the page first.
        # Let's wait for the card input.
        try:
            await page.wait_for_selector('input[name="cardNumber"], input[type="tel"]', timeout=10000)
            
            # Fill the network token in the card number field
            card_input = await page.query_selector('input[name="cardNumber"], input[type="tel"]')
            if card_input:
                await card_input.fill(network_token)
                val = await card_input.input_value()
                print(f"DOM Evidence - Card Field Value: {val}")
            
            # Fill CVV
            cvv_input = await page.query_selector('input[name="cvv"], input[name="securityCode"]')
            if cvv_input:
                await cvv_input.fill(cvv)
                val = await cvv_input.input_value()
                print(f"DOM Evidence - CVV Field Value: {'*' * len(val)}")
                
            # Submit
            submit_btn = await page.query_selector('button[type="submit"], button:has-text("Pay")')
            if submit_btn:
                await submit_btn.click()
                
            await page.wait_for_timeout(3000) # wait for decline
            await page.screenshot(path="evidence_screenshot.png")
            print("Screenshot saved to evidence_screenshot.png")
            
            # Extract decline message
            # Typically in an error div
            error_el = await page.query_selector('.error, .decline-message, [role="alert"]')
            if error_el:
                error_msg = await error_el.inner_text()
                print(f"Decline message: {error_msg}")
            else:
                print("No decline message found. Check screenshot.")
                
            # Print intercepted POST requests to see payload
            for req in network_requests:
                if req.post_data:
                    print(f"Intercepted POST to {req.url}")
                    print(f"Payload: {req.post_data}")
                    
        except Exception as e:
            print(f"Playwright automation error: {e}")
            await page.screenshot(path="evidence_error.png")
            sys.exit(1)
            
        finally:
            await browser.close()

if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: python checkout_automation.py <payment_link_text> <network_token> <cvv>")
        sys.exit(1)
        
    asyncio.run(run_checkout(sys.argv[1], sys.argv[2], sys.argv[3]))
