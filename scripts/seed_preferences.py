#!/usr/bin/env python3
"""Seed pgvector with demo household preferences. Run once before demo."""
import asyncio
from src.db import get_db, upsert_preference
from src.models import ResolvedItem

PREFS = [
    ("doodh",  ResolvedItem(sku_id="ZS_AMUL_MILK_500", name="Amul Taza Milk",
                             brand="Amul", size="500ml", unit_price_inr=28.0, qty=1)),
    ("makhan", ResolvedItem(sku_id="ZS_AMUL_BUTTER_100", name="Amul Butter",
                             brand="Amul", size="100g", unit_price_inr=55.0, qty=1)),
    ("aata",   ResolvedItem(sku_id="ZS_ASHIRVAAD_2KG", name="Aashirvaad Atta",
                             brand="Aashirvaad", size="2kg", unit_price_inr=135.0, qty=1)),
    ("chawal", ResolvedItem(sku_id="ZS_INDIA_GATE_5KG", name="India Gate Basmati",
                             brand="India Gate", size="5kg", unit_price_inr=495.0, qty=1)),
]

async def seed():
    conn = await get_db()
    for raw, item in PREFS:
        await upsert_preference(conn, "household_demo", raw, item)
        print(f"Seeded: {raw} -> {item.name}")
    await conn.close()

if __name__ == "__main__":
    asyncio.run(seed())
