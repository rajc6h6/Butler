import logfire

from src.config import settings
from src.db import get_monthly_spend
from src.models import ResolvedCart


async def check_budget(cart: ResolvedCart, conn, household_id: str) -> tuple[bool, str]:
    with logfire.span("node.budget", household_id=household_id):
        current = await get_monthly_spend(conn, household_id)
        cart_total = cart.total_inr
        remaining = settings.household_budget_inr - current
        projected = current + cart_total
        logfire.info(
            "budget check",
            current=current,
            cart_total=cart_total,
            budget=settings.household_budget_inr,
        )
        if projected > settings.household_budget_inr:
            return False, (
                f"This order (Rs {cart_total:.0f}) would exceed your monthly budget.\n"
                f"Budget: Rs {settings.household_budget_inr:,} | "
                f"Spent: Rs {current:.0f} | Remaining: Rs {remaining:.0f}\n"
                f"Remove items or reply 'raise budget' to proceed."
            )
        return True, f"Budget OK (Rs {projected:.0f} / Rs {settings.household_budget_inr:,})"
