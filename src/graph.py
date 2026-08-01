"""LangGraph assembly for the AI Butler workflow.

DRY_RUN enforcement: when settings.dry_run is True, the graph returns
before calling zepto_place_order or prava payment — enforced as a
conditional edge (_route_cart), not buried in node logic.

Task 9 Step 5: stubs replaced with real zepto_client / prava_client calls.
"""

import logfire
from langgraph.graph import END, StateGraph

from src.budget import check_budget
from src.config import settings
from src.confirm import send_confirmation_request
from src.extraction import extract
from src.models import IngestEvent
from src.prava_client import prava_create_session, prava_poll_payment
from src.resolution import resolve_cart
from src.state import ButlerState
from src.webhook import send_linq_message
from src.zepto_client import zepto_add_to_cart as _zac
from src.zepto_client import zepto_place_order as _zpo

# ---------------------------------------------------------------------------
# Internal helpers (formerly stubs, now wired to real clients)
# ---------------------------------------------------------------------------


async def _zepto_add_to_cart(item) -> None:
    """Add one resolved item to the Zepto cart."""
    await _zac(item.sku_id, item.qty)


async def _zepto_order_placement(cart) -> str:
    """Place the final Zepto order after payment approval.

    Returns raw response text; graph.py records it as the order_id.
    The actual order_id extraction is handled by zepto_place_order,
    which at this stage returns the raw response string.
    """
    # network_token / dynamic_cvv come from the payment result stored in state;
    # this thin wrapper is called from node_payment with those values.
    raise NotImplementedError("Call _zepto_place_order_with_payment() in node_payment directly")


async def _prava_charge(mandate_id: str, amount: float) -> dict:
    """Prava charge stub — kept for test_graph.py patching compatibility.

    In the live flow, node_payment calls prava_create_session + prava_poll_payment
    directly instead of this stub, matching Task 9 Step 5 of the plan.
    """
    raise NotImplementedError("Wire node_payment directly — see Task 9 Step 5")


# ---------------------------------------------------------------------------
# Nodes
# ---------------------------------------------------------------------------


async def node_extract(state: ButlerState) -> ButlerState:
    with logfire.span("node.extract"):
        state.parsed = await extract(state.event)
    return state


async def node_confirm(state: ButlerState) -> ButlerState:
    with logfire.span("node.confirm"):
        await send_confirmation_request(
            state.parsed, state.event.from_number, state.event.message_id
        )
    return state


async def node_resolve(state: ButlerState) -> ButlerState:
    with logfire.span("node.resolve"):
        state.cart = await resolve_cart(
            state.parsed, conn=None, household_id=state.household_id
        )
    return state


async def node_budget(state: ButlerState) -> ButlerState:
    with logfire.span("node.budget"):
        approved, msg = await check_budget(
            state.cart, conn=None, household_id=state.household_id
        )
        state.budget_approved = approved
        if not approved:
            state.final_message = msg
    return state


async def node_cart_build(state: ButlerState) -> ButlerState:
    with logfire.span("node.cart"):
        if settings.dry_run:
            total = state.cart.total_inr
            state.final_message = (
                "DRY RUN complete. Would order:\n"
                + "\n".join(
                    f"  * {i.qty}x {i.name} Rs {i.unit_price_inr}"
                    for i in state.cart.items
                )
                + f"\nTotal: Rs {total:.0f} -- no real order placed."
            )
            logfire.info("dry run complete", total=total)
    return state


async def node_payment(state: ButlerState) -> ButlerState:
    """Live payment node — only reached when DRY_RUN=false.

    Implements Task 9 Step 5: prava_create_session -> send link ->
    prava_poll_payment -> zepto_add_to_cart x N -> zepto_place_order.
    """
    import os

    with logfire.span("node.payment"):
        # 1. Create Prava session
        session_data = await prava_create_session(
            state.cart.total_inr, state.household_id
        )
        session_id = session_data["session_id"]

        # 2. Send user the approval link via Linq iMessage
        ngrok_host = os.getenv("NGROK_HOST", settings.ngrok_host)
        link = f"{ngrok_host}/pay?session_id={session_id}"
        await send_linq_message(
            state.event.from_number,
            f"Ready to order! Tap to approve payment: {link}",
        )

        # 3. Poll for payment result
        try:
            payment = await prava_poll_payment(session_id)
        except TimeoutError:
            state.final_message = "Payment approval timed out."
            return state

        if payment.get("status") != "APPROVED":
            state.final_message = f"Payment declined: {payment.get('reason', 'unknown')}"
            return state

        # 4. Add each cart item to Zepto cart
        for item in state.cart.items:
            await _zepto_add_to_cart(item)

        # 5. Place the order using Prava network token + dynamic CVV
        order_raw = await _zpo(payment["network_token"], payment["dynamic_cvv"])
        state.order_id = order_raw or "unknown"
        state.final_message = (
            f"Order placed! #{state.order_id}, "
            f"Rs {state.cart.total_inr:.0f}, arriving in ~12 min."
        )
    return state


# ---------------------------------------------------------------------------
# Routing
# ---------------------------------------------------------------------------


def _route_budget(state: ButlerState) -> str:
    return "cart_build" if state.budget_approved else END


def _route_cart(state: ButlerState) -> str:
    """DRY_RUN enforcement at the graph edge — never in node logic."""
    return END if settings.dry_run else "payment"


# ---------------------------------------------------------------------------
# Graph compilation
# ---------------------------------------------------------------------------


def _build_graph():
    g = StateGraph(ButlerState)
    g.add_node("extract", node_extract)
    g.add_node("confirm", node_confirm)
    g.add_node("resolve", node_resolve)
    g.add_node("budget", node_budget)
    g.add_node("cart_build", node_cart_build)
    g.add_node("payment", node_payment)
    g.set_entry_point("extract")
    g.add_edge("extract", "confirm")
    g.add_edge("confirm", "resolve")
    g.add_edge("resolve", "budget")
    g.add_conditional_edges(
        "budget", _route_budget, {"cart_build": "cart_build", END: END}
    )
    g.add_conditional_edges(
        "cart_build", _route_cart, {END: END, "payment": "payment"}
    )
    g.add_edge("payment", END)
    return g.compile()


butler_graph = _build_graph()


# ---------------------------------------------------------------------------
# Public entrypoint
# ---------------------------------------------------------------------------


async def run_butler(event: IngestEvent, household_id: str, conn) -> str:
    """Run the full butler workflow and return the final message."""
    init = ButlerState(event=event, household_id=household_id)
    # LangGraph ainvoke() returns a dict, not the ButlerState object.
    final: dict = await butler_graph.ainvoke(init)
    msg = final.get("final_message") or "Done."
    if event.from_number:
        await send_linq_message(event.from_number, msg)
    return msg
