"""LangGraph state definition for the AI Butler workflow."""


from pydantic import BaseModel

from src.models import IngestEvent, ParsedList, ResolvedCart


class ButlerState(BaseModel):
    event: IngestEvent
    household_id: str
    parsed: ParsedList | None = None
    confirmed: bool = False
    cart: ResolvedCart | None = None
    delivery_address: str | None = None
    budget_approved: bool = False
    order_id: str | None = None
    final_message: str | None = None
    error: str | None = None
