"""DB stub — full implementation on feat/task-2-db branch."""

import asyncpg

from src.models import OrderRecord, ResolvedItem


async def get_db() -> asyncpg.Connection:
    raise NotImplementedError("Stub — wire in Task 2")


async def find_preference(conn, household_id: str, raw_name: str) -> ResolvedItem | None:
    raise NotImplementedError("Stub — wire in Task 2")


async def upsert_preference(conn, household_id: str, raw_name: str, item: ResolvedItem) -> None:
    raise NotImplementedError("Stub — wire in Task 2")


async def get_monthly_spend(conn, household_id: str) -> float:
    raise NotImplementedError("Stub — wire in Task 2")


async def record_order(conn, record: OrderRecord) -> None:
    raise NotImplementedError("Stub — wire in Task 2")
