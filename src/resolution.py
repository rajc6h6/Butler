import json

import logfire
from openai import AsyncOpenAI
from thefuzz import fuzz

from src.config import settings
from src.db import find_preference
from src.models import ParsedItem, ParsedList, ResolvedCart, ResolvedItem

_oai = AsyncOpenAI(api_key=settings.openai_api_key)
_FUZZY_THRESHOLD = 70


async def _zepto_search(query: str) -> list[dict]:
    from mcp import ClientSession
    from mcp.client.streamable_http import streamablehttp_client

    async with streamablehttp_client("https://mcp.zepto.co.in/mcp") as (
        r,
        w,
        _,
    ), ClientSession(r, w) as session:
        await session.initialize()
        result = await session.call_tool("search_products", {"query": query})
        if result.content:
            try:
                return json.loads(result.content[0].text)
            except (ValueError, KeyError):
                return []
    return []


_PICK_PROMPT = """Pick the single best Zepto search result for the grocery request.
Consider brand (if mentioned), size closest to requested qty, price.
Return JSON: {"sku_id": str, "name": str, "brand": str, "size": str, "unit_price_inr": float}"""


async def _llm_pick_best(item: ParsedItem, candidates: list[dict]) -> ResolvedItem:
    resp = await _oai.chat.completions.create(
        model="gpt-4o-mini",
        response_format={"type": "json_object"},
        messages=[
            {"role": "system", "content": _PICK_PROMPT},
            {
                "role": "user",
                "content": json.dumps(
                    {
                        "requested": {"name": item.raw_name, "qty": item.qty, "unit": item.unit},
                        "candidates": candidates[:5],
                    }
                ),
            },
        ],
    )
    p = json.loads(resp.choices[0].message.content)
    return ResolvedItem(
        sku_id=p["sku_id"],
        name=p["name"],
        brand=p["brand"],
        size=p["size"],
        unit_price_inr=float(p["unit_price_inr"]),
        qty=int(item.qty) or 1,
    )


async def _fuzzy_fallback(item: ParsedItem, candidates: list[dict]) -> ResolvedItem | None:
    best_score, best = 0, None
    for c in candidates:
        score = fuzz.token_set_ratio(item.raw_name.lower(), c["name"].lower())
        if score > best_score:
            best_score, best = score, c
    if best and best_score >= _FUZZY_THRESHOLD:
        return ResolvedItem(
            sku_id=best["sku_id"],
            name=best["name"],
            brand=best.get("brand", ""),
            size=best.get("size", ""),
            unit_price_inr=float(best["unit_price_inr"]),
            qty=int(item.qty) or 1,
        )
    return None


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
            fallback = await _fuzzy_fallback(item, candidates)
            if fallback:
                resolved.append(fallback)
                logfire.warn("fuzzy fallback", raw=item.raw_name)
            else:
                raise ValueError(f"Cannot resolve '{item.raw_name}' to any Zepto SKU")
    return ResolvedCart(items=resolved)
