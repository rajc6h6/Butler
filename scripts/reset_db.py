import asyncio
import asyncpg
from src.config import settings

async def main():
    dsn = settings.database_url.replace("postgresql+asyncpg://", "postgresql://")
    conn = await asyncpg.connect(dsn)
    await conn.execute("DROP TABLE IF EXISTS orders;")
    await conn.execute("DROP TABLE IF EXISTS household_preferences;")
    with open("migrations/001_initial.sql", "r") as f:
        sql = f.read()
    await conn.execute(sql)
    print("Dropped and recreated tables!")
    await conn.close()

if __name__ == "__main__":
    asyncio.run(main())
