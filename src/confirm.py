import logfire

from src.models import ResolvedCart
from src.webhook import send_linq_message

def format_resolved_cart(cart: ResolvedCart, address: str | None) -> str:
    lines = []
    for item in cart.items:
        lines.append(f"{item.qty}x {item.brand} {item.name} — Rs {item.unit_price_inr * item.qty}")
    if address:
        lines.append(f"Delivering to: {address}")
    lines.append("\nReply Y to confirm, or tell me what to change (different brand, different address, quantity, etc.)")
    return "\n".join(lines)


async def send_confirmation_request(cart: ResolvedCart, address: str | None, to: str, session_id: str) -> str:
    with logfire.span("node.confirm.send", session_id=session_id):
        msg = format_resolved_cart(cart, address)
        await send_linq_message(to, msg)
        logfire.info("confirmation sent", to=to, item_count=len(cart.items))
        return msg


async def handle_confirmation_reply(reply_text: str) -> tuple[bool, str | None]:
    normalized = reply_text.strip().lower()
    words = set(normalized.split())
    if words & _AFFIRMATIVES or normalized in _AFFIRMATIVES:
        return True, None
    return False, reply_text
