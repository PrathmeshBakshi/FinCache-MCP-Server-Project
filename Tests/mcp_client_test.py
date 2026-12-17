import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

params = StdioServerParameters(
    command=sys.executable,          # the Python inside your venv
    args=["-m", "mcp_server.server"],
)

queries = [
    "What is a stock dividend?",
    "Explain dividends in shares",
    "How do I open a savings account?",
    "How do I close a savings account?",
]


async def main():
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools = await session.list_tools()
            print("TOOLS:", [t.name for t in tools.tools])

            for q in queries:
                result = await session.call_tool("semantic_cache_ask", {"query": q})
                print(q, "->", result.content[0].text)

            info = await session.call_tool("cache_info", {})
            print("CACHE INFO ->", info.content[0].text)


asyncio.run(main())