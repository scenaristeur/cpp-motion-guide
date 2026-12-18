"""Temporary end-to-end check: connect a real stdio MCP client and render."""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main() -> None:
    params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "motion_guide_mcp.server"],
        cwd=Path(__file__).resolve().parent.parent,
    )
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools = await session.list_tools()
            print("tools:", [t.name for t in tools.tools])
            result = await session.call_tool(
                "render_film",
                {"name": "starter", "frames": 24},  # whole second at 24 fps
            )
            text = "\n".join(c.text for c in result.content if hasattr(c, "text"))
            print("render output (tail):", text[-600:])
            assert "mp4_sha256" in text or "_mp4" in text, text


asyncio.run(main())
print("END-TO-END OK")
