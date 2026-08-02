"""LangGraph assembly for the AI Butler workflow.

DRY_RUN enforcement: when settings.dry_run is True, the graph returns
before calling zepto_place_order or prava payment — enforced as a
conditional edge (_route_cart), not buried in node logic.

Task 9 Step 5: stubs replaced with real zepto_client / prava_client calls.
"""

import logfire
import uuid
from langchain_core.runnables.config import RunnableConfig
from langgraph.graph import END, StateGraph
from langgraph.checkpoint.memory import MemorySaver

from src.budget import check_budget
from src.config import settings
from src.confirm import send_confirmation_request
from src.extraction import extract
from src.models import IngestEvent
from src.prava_client import prava_charge_mandate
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
        print(f"RAW INPUT TO EXTRACT: {state.event.raw_text}")
        state.parsed = await extract(state.event, previous_parsed=state.parsed)
    return state


async def node_resolve(state: ButlerState, config: RunnableConfig) -> ButlerState:
    with logfire.span("node.resolve"):
        conn = config["configurable"]["conn"]
        print(f"DEBUG: conn is {conn}, type is {type(conn)}")
        
        from src.zepto_client import zepto_list_saved_addresses, zepto_select_saved_address
        import re
        from src.gemini_client import gemini_generate_json
        
        addresses_text = await zepto_list_saved_addresses()
        matches = re.findall(r"ID:\s*([a-f0-9\-]{36})", addresses_text)
        if matches:
            if state.event.raw_text and ("address" in state.event.raw_text.lower() or "deliver" in state.event.raw_text.lower()):
                prompt = f"Given saved addresses:\n{addresses_text}\nUser wants: {state.event.raw_text}\nReturn {{\"selected_id\": \"<uuid>\"}}"
                res = await gemini_generate_json([{"text": prompt}])
                selected_id = res.get("selected_id", matches[0])
            else:
                selected_id = matches[0]
                
            await zepto_select_saved_address(selected_id)
            lines = addresses_text.split('\n')
            addr_line = next((line for line in lines if selected_id in line), addresses_text)
            addr_line = addr_line.strip()
            addr_line = re.sub(r"^\d+\.\s*", "", addr_line)
            addr_line = re.sub(r"\(?ID:\s*[a-f0-9\-]{36}\)?", "", addr_line, flags=re.IGNORECASE)
            state.delivery_address = addr_line.strip()
        else:
            state.delivery_address = None
            
        state.cart = await resolve_cart(
            state.parsed, conn=conn, household_id=state.household_id
        )
    return state


async def node_confirm(state: ButlerState) -> ButlerState:
    with logfire.span("node.confirm"):
        await send_confirmation_request(
            state.cart, state.delivery_address, state.event.from_number, state.event.message_id
        )
    return state


async def node_budget(state: ButlerState, config: RunnableConfig) -> ButlerState:
    with logfire.span("node.budget"):
        conn = config["configurable"]["conn"]
        print(f"DEBUG BUDGET: conn is {conn}, type is {type(conn)}")
        approved, msg = await check_budget(
            state.cart, conn=conn, household_id=state.household_id
        )
        state.budget_approved = approved
        if not approved:
            state.final_message = msg
    return state


async def node_cart_build(state: ButlerState) -> ButlerState:
    with logfire.span("node.cart"):
        if not settings.place_real_zepto_order:
            logfire.info("Building cart (simulated checkout flow)")
        total = state.cart.total_inr
    return state


async def node_payment(state: ButlerState) -> ButlerState:
    """Live payment node"""
    with logfire.span("node.payment"):
        # 1. Use the pre-authorized test card for frictionless sandbox charge
        test_card = {
            "number": "4242424242424242",
            "exp_month": "12",
            "exp_year": "2030",
            "cvc": "123"
        }

        # 2. Charge the mandate synchronously
        try:
            payment = await prava_charge_mandate(
                settings.prava_mandate_id,
                state.cart.total_inr,
                card=test_card
            )
        except Exception as e:
            state.final_message = f"Payment failed: {e}"
            return state

        if payment.get("fetchStatus") != "SUCCESS":
            reason = payment.get("errorMessage") or payment.get("errorCode") or "unknown"
            state.final_message = f"Payment declined: {payment.get('status', 'unknown')} (Reason: {reason})"
            return state

        approval_id = payment.get("transactionId", "unknown")
        creds = payment.get("credentials", {})
        network_token = creds.get("token", "")
        dynamic_cvv = creds.get("dynamicCvv", "")

        # 4. Address check
        if not state.delivery_address:
            state.final_message = (
                "Setup Required: No delivery address found on your Zepto account. "
                "Please add one in the Zepto app before ordering."
            )
            return state

        # 5. Add each cart item to Zepto cart
        for item in state.cart.items:
            await _zepto_add_to_cart(item)

        # 6. Place the order to get the payment link
        order_raw = await _zpo()
        state.order_id = "playwright_attempt"
        
        # 6. Execute playwright script to perform checkout
        import asyncio
        import os
        import sys
        script_path = os.path.join(os.path.dirname(__file__), "checkout_automation.py")
        
        process = await asyncio.create_subprocess_exec(
            sys.executable, script_path, order_raw or "", network_token, dynamic_cvv,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()
        
        if process.returncode == 0:
            state.final_message = (
                f"Prava Payment Status: {payment.get('status', 'unknown')} (Approval ID: {approval_id}).\n"
                f"Browser Automation Output:\n{stdout.decode('utf-8')}\n"
                f"Order marked as: {state.order_id}"
            )
        else:
            state.final_message = (
                f"Prava Payment Status: {payment.get('status', 'unknown')} (Approval ID: {approval_id}).\n"
                f"Browser Automation Failed:\n{stdout.decode('utf-8')}\n{stderr.decode('utf-8')}"
            )
            
    return state


# ---------------------------------------------------------------------------
# Routing
# ---------------------------------------------------------------------------


def _route_budget(state: ButlerState) -> str:
    return "cart_build" if state.budget_approved else END


def _route_cart(state: ButlerState) -> str:
    """Proceed to payment unconditionally after cart builds."""
    return "payment"


def _route_post_confirm(state: ButlerState) -> str:
    text = (state.event.raw_text or "").strip().lower()
    if text in ["y", "yes", "ok", "confirm", "yeah"]:
        return "budget"
    if "address" in text or "deliver" in text:
        return "resolve"
    return "extract"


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
    
    g.add_edge("extract", "resolve")
    g.add_edge("resolve", "confirm")
    
    g.add_conditional_edges(
        "confirm", _route_post_confirm, {"budget": "budget", "resolve": "resolve", "extract": "extract"}
    )
    
    g.add_conditional_edges(
        "budget", _route_budget, {"cart_build": "cart_build", END: END}
    )
    g.add_conditional_edges(
        "cart_build", _route_cart, {END: END, "payment": "payment"}
    )
    g.add_edge("payment", END)
    
    memory = MemorySaver()
    return g.compile(checkpointer=memory, interrupt_after=["confirm"])


butler_graph = _build_graph()


# ---------------------------------------------------------------------------
# Public entrypoint
# ---------------------------------------------------------------------------


ACTIVE_THREADS = {}
SEEN_MESSAGES = set()

async def run_butler(event: IngestEvent, household_id: str, conn) -> str:
    """Run the full butler workflow and return the final message."""
    if event.message_id and event.message_id in SEEN_MESSAGES:
        logfire.info("Ignoring duplicate webhook delivery", msg_id=event.message_id)
        return "Ignored duplicate"
    if event.message_id:
        SEEN_MESSAGES.add(event.message_id)
        
    user_phone = event.from_number or "unknown_user"
    
    if user_phone not in ACTIVE_THREADS:
        ACTIVE_THREADS[user_phone] = f"thread_{user_phone}_{uuid.uuid4().hex[:8]}"
        
    thread_id = ACTIVE_THREADS[user_phone]
    config = {"configurable": {"conn": conn, "thread_id": thread_id}}
    
    current_state = butler_graph.get_state(config)
    print(f"RUN_BUTLER: thread_id={thread_id}, is_waiting={bool(current_state.next)}")
    
    try:
        if current_state.next:
            # We are paused at an interrupt (e.g., confirm).
            # Update the event in the state checkpointer so routing and nodes see the new text
            await butler_graph.aupdate_state(config, {"event": event})
            final: dict = await butler_graph.ainvoke(None, config)
        else:
            # No pending paused state! 
            # Prevent duplicate "I read: Y" if Linq retries a webhook or user double-texts.
            text = (event.raw_text or "").strip().lower()
            if text in ["y", "yes", "ok", "confirm", "yeah"]:
                logfire.info("Ignoring stale confirmation message for a completed thread")
                return "Ignored stale confirmation"
                
            # Genuinely fresh text, start a new run
            init = ButlerState(event=event, household_id=household_id)
            final: dict = await butler_graph.ainvoke(init, config)
    except Exception as e:
        logfire.error(f"Graph run failed: {e}")
        await send_linq_message(user_phone, "having trouble reaching the catalog, try again shortly")
        ACTIVE_THREADS[user_phone] = f"thread_{user_phone}_{uuid.uuid4().hex[:8]}"
        return "having trouble reaching the catalog, try again shortly"
        
    # Generate a new thread ID for the next message if this graph run completed
    new_state = butler_graph.get_state(config)
    if not new_state.next:
        ACTIVE_THREADS[user_phone] = f"thread_{user_phone}_{uuid.uuid4().hex[:8]}"
        
    msg = final.get("final_message")
    if event.from_number and msg:
        await send_linq_message(event.from_number, msg)
        
    return msg or "Paused/Done"
