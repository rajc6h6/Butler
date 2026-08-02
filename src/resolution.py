import json

import httpx
import logfire
from thefuzz import fuzz

from src.config import settings
from src.db import find_preference
from src.models import ParsedItem, ParsedList, ResolvedCart, ResolvedItem

_FUZZY_THRESHOLD = 70


async def _zepto_search(query: str) -> list[dict]:
    from src.zepto_client import _mcp_call
    
    # Ensure location is set first for HSR Layout
    await _mcp_call("get_location_serviceability", {"latitude": 12.9121, "longitude": 77.6446})
    
    text = await _mcp_call("search_products", {"query": query})
    if text:
        return [{"raw_text": text}]
    return []


_PICK_PROMPT = """Pick the single best Zepto search result for the grocery request.
Consider brand (if mentioned), size closest to requested qty, price.
Return JSON: {"sku_id": str, "name": str, "brand": str, "size": str, "unit_price_inr": float}"""


from src.gemini_client import gemini_generate_json


async def _llm_pick_best(item: ParsedItem, candidates: list[dict]) -> ResolvedItem:
    from src.config import settings

    prompt = _PICK_PROMPT + "\n\n" + json.dumps({
        "requested": {"name": item.raw_name, "qty": item.qty, "unit": item.unit},
        "candidates": candidates[:5],
    })

    if settings.openai_api_key:
        import openai
        client = openai.AsyncOpenAI(api_key=settings.openai_api_key)
        resp = await client.chat.completions.create(
            model="gpt-4o",
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            response_format={"type": "json_object"}
        )
        p = json.loads(resp.choices[0].message.content)
    else:
        p = await gemini_generate_json([{"text": prompt}])

    return ResolvedItem(
        sku_id=p["sku_id"],
        name=p["name"],
        brand=p.get("brand", ""),
        size=p.get("size", ""),
        unit_price_inr=float(p["unit_price_inr"]),
        qty=int(item.qty) or 1,
    )





async def resolve_cart(parsed: ParsedList, conn, household_id: str) -> ResolvedCart:
    resolved = []
    with logfire.span("node.resolve", item_count=len(parsed.items)):
        for item in parsed.items:
            pref = await find_preference(conn, household_id, item.raw_name)
            if pref:
                resolved.append(pref.model_copy(update={"qty": int(item.qty) or 1}))
                logfire.info("pref hit", raw=item.raw_name, sku=pref.sku_id)
                continue
            candidates = await _zepto_search(item.raw_name)
            if candidates:
                picked = await _llm_pick_best(item, candidates)
                resolved.append(picked)
                logfire.info("zepto+llm", raw=item.raw_name, sku=picked.sku_id)
                continue
            
            raise ValueError(f"Cannot resolve '{item.raw_name}' to any Zepto SKU")
    return ResolvedCart(items=resolved)
