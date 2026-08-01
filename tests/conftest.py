from pathlib import Path

import asyncpg
import pytest

from src.config import settings


@pytest.fixture
async def test_db():
    try:
        conn = await asyncpg.connect(settings.database_url)
        await conn.execute("CREATE EXTENSION IF NOT EXISTS vector")
        await conn.execute("DROP TABLE IF EXISTS orders CASCADE")
        await conn.execute("DROP TABLE IF EXISTS household_preferences CASCADE")
        sql = Path("migrations/001_initial.sql").read_text()
        await conn.execute(sql)
        yield conn
        await conn.close()
    except (OSError, asyncpg.PostgresError) as e:
        pytest.skip(f"Postgres not available: {e}")
