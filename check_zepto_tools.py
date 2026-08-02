import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client
from src.zepto_client import _load_token, ZEPTO_MCP_URL

async def main():
    token = _load_token()
    headers = {"Authorization": f"Bearer {token}"}
    async with streamablehttp_client(ZEPTO_MCP_URL, headers=headers) as (r, w, _), ClientSession(r, w) as session:
        await session.initialize()
        tools = await session.list_tools()
        for t in tools.tools:
            print(f"Tool: {t.name}")
            print(f"Desc: {t.description.encode('utf-8', 'ignore').decode('utf-8')}")
            print(f"Schema: {t.inputSchema}")
            print("---")

asyncio.run(main())
