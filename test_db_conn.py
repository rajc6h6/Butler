import asyncio
from src.db import get_db

async def main():
    try:
        conn = await get_db()
        print("SUCCESS! Connected to DB.")
        await conn.close()
    except Exception as e:
        print(f"FAILED: {e.__class__.__name__}: {e}")

if __name__ == "__main__":
    asyncio.run(main())
