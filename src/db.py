import asyncpg
from google import genai

from src.config import settings
from src.models import OrderRecord, ResolvedItem

_gemini_client: genai.Client | None = None

async def _embed(text: str) -> list[float]:
    global _gemini_client
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is required for preference embeddings")
    if _gemini_client is None:
        _gemini_client = genai.Client(api_key=settings.gemini_api_key)
    resp = await _gemini_client.aio.models.embed_content(
        model="gemini-embedding-001", contents=text
    )
    return resp.embeddings[0].values


async def get_db() -> asyncpg.Connection:
    dsn = settings.database_url.replace("postgresql+asyncpg://", "postgresql://")
    conn = await asyncpg.connect(dsn)
    await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
    return conn


async def find_preference(
    conn: asyncpg.Connection, household_id: str, raw_name: str
) -> ResolvedItem | None:
    embedding = await _embed(raw_name)
    vec_str = "[" + ",".join(str(x) for x in embedding) + "]"
    sim_row = await conn.fetchrow(
        """SELECT sku_id, name, brand, size, unit_price_inr,
                  1 - (embedding <=> $1::vector) AS sim
           FROM household_preferences
           WHERE household_id = $2
           ORDER BY embedding <=> $1::vector
           LIMIT 1""",
        vec_str,
        household_id,
    )
    if sim_row is None or sim_row["sim"] < 0.85:
        return None
    return ResolvedItem(
        sku_id=sim_row["sku_id"],
        name=sim_row["name"],
        brand=sim_row["brand"],
        size=sim_row["size"],
        unit_price_inr=sim_row["unit_price_inr"],
        qty=1,
    )


async def upsert_preference(
    conn: asyncpg.Connection, household_id: str, raw_name: str, item: ResolvedItem
) -> None:
    embedding = await _embed(raw_name)
    vec_str = "[" + ",".join(str(x) for x in embedding) + "]"
    await conn.execute(
        """INSERT INTO household_preferences
               (household_id, raw_name, embedding, sku_id, name, brand, size, unit_price_inr)
           VALUES ($1, $2, $3::vector, $4, $5, $6, $7, $8)
           ON CONFLICT (household_id, raw_name)
           DO UPDATE SET embedding=$3::vector, sku_id=$4, name=$5, brand=$6,
                         size=$7, unit_price_inr=$8, updated_at=NOW()""",
        household_id,
        raw_name,
        vec_str,
        item.sku_id,
        item.name,
        item.brand,
        item.size,
        item.unit_price_inr,
    )


async def get_monthly_spend(conn: asyncpg.Connection, household_id: str) -> float:
    row = await conn.fetchrow(
        """SELECT COALESCE(SUM(amount_inr), 0) AS total FROM orders
           WHERE household_id = $1
             AND date_trunc('month', placed_at) = date_trunc('month', NOW())""",
        household_id,
    )
    return float(row["total"])


async def record_order(conn: asyncpg.Connection, record: OrderRecord) -> None:
    await conn.execute(
        """INSERT INTO orders (household_id, order_id, amount_inr, items_json, placed_at)
           VALUES ($1, $2, $3, $4, $5)""",
        record.household_id,
        record.order_id,
        record.amount_inr,
        record.items_json,
        record.placed_at,
    )
