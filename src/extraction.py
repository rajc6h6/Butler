import base64
import json

import logfire
from openai import AsyncOpenAI

from src.config import settings
from src.models import IngestEvent, ParsedItem, ParsedList

_oai = AsyncOpenAI(api_key=settings.openai_api_key)

_SYSTEM_PROMPT = """You extract grocery items from a handwritten list photo or text.
The list may be in Hindi, Hinglish, or English. Items use shorthand, local names, abbreviations.
Common: doodh=milk, aata=wheat flour, makhan=butter, tel=oil, sabun=soap,
chawal=rice, daal=lentils, kela=banana, tamatar=tomato.
Crossed-out items: EXCLUDE.
Return ONLY JSON: {"items": [{"raw_name": str, "qty": number, "unit": str, "confidence": 0-1}]}
Units must be: kg, g, L, ml, pcs, dozen, packet. Default qty=1 unit=pcs if unspecified."""


async def _call_gpt4o_vision(image_bytes: bytes) -> list[dict]:
    b64 = base64.b64encode(image_bytes).decode()
    resp = await _oai.chat.completions.create(
        model="gpt-4o",
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {
                "role": "user",
                "content": [
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:image/jpeg;base64,{b64}",
                            "detail": "high",
                        },
                    },
                    {
                        "type": "text",
                        "text": 'Extract the grocery list. Return {"items": [...]}',
                    },
                ],
            },
        ],
    )
    return json.loads(resp.choices[0].message.content)["items"]


async def _call_gpt4o_text(text: str) -> list[dict]:
    resp = await _oai.chat.completions.create(
        model="gpt-4o",
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": _SYSTEM_PROMPT},
            {
                "role": "user",
                "content": f'Extract from: """{text}"""\nReturn {{"items": [...]}}',
            },
        ],
    )
    return json.loads(resp.choices[0].message.content)["items"]


async def extract(event: IngestEvent) -> ParsedList:
    with logfire.span("node.extract", modality=event.modality):
        if event.modality == "photo":
            if not event.raw_bytes:
                raise ValueError("Cannot extract from photo: empty bytes")
            raw = await _call_gpt4o_vision(event.raw_bytes)
        elif event.modality in ("text", "voice"):
            raw = await _call_gpt4o_text(event.raw_text or "")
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
