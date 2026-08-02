import base64
import json

import httpx
import logfire

from src.config import settings
from src.models import IngestEvent, ParsedItem, ParsedList

_SYSTEM_PROMPT = """You extract grocery items from a handwritten list photo or text.
The list may be in Hindi, Hinglish, or English. Items use shorthand, local names, abbreviations.
Common: doodh=milk, aata=wheat flour, makhan=butter, tel=oil, sabun=soap,
chawal=rice, daal=lentils, kela=banana, tamatar=tomato.
Crossed-out items: EXCLUDE.
Return ONLY JSON: {"items": [{"raw_name": str, "qty": number, "unit": str, "confidence": 0-1}]}
Units must be: kg, g, L, ml, pcs, dozen, packet. Default qty=1 unit=pcs if unspecified."""


from src.gemini_client import gemini_generate_json


async def _call_gemini_vision(image_bytes: bytes) -> list[dict]:
    b64 = base64.b64encode(image_bytes).decode()
    data = await gemini_generate_json(
        [
            {"text": _SYSTEM_PROMPT + '\n\nExtract the grocery list. Return {"items": [...]}.'},
            {"inline_data": {"mime_type": "image/jpeg", "data": b64}},
        ]
    )
    return data["items"]


async def _call_gemini_text(text: str, context: str = "") -> list[dict]:
    prompt = _SYSTEM_PROMPT
    if context:
        prompt += f"\n\nContext (Original Cart):\n{context}\n\nUpdate the cart based on the user's correction. Return the FULL updated cart."
        
    data = await gemini_generate_json(
        [{"text": (prompt + f'\n\nExtract from: """{text}"""\nReturn {{"items": [...]}}.')}]
    )
    return data["items"]


async def extract(event: IngestEvent, previous_parsed: ParsedList | None = None) -> ParsedList:
    with logfire.span("node.extract", modality=event.modality):
        context = ""
        if previous_parsed:
            context = "\n".join([f"- {it.qty} {it.unit} {it.raw_name}" for it in previous_parsed.items])
            
        if event.modality == "photo":
            if not event.raw_bytes:
                raise ValueError("Cannot extract from photo: empty bytes")
            raw = await _call_gemini_vision(event.raw_bytes)
        elif event.modality in ("text", "voice"):
            raw = await _call_gemini_text(event.raw_text or "", context)
        else:
            raise ValueError(f"Unknown modality: {event.modality}")

        items = [
            ParsedItem(
                raw_name=it["raw_name"],
                qty=float(it["qty"]),
                unit=it["unit"],
                confidence=float(it["confidence"]),
            )
            for it in raw
        ]
        logfire.info("extraction complete", item_count=len(items))
        return ParsedList(items=items)
