"""Temporary smoke test for the MCP server tool wiring."""
import asyncio
import sys
from pathlib import Path

# Make the repository root importable regardless of the launch directory.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from mcp.server.mcpserver import MCPServer
import motion_guide_mcp.server as ms


def main() -> None:
    print("launcher:", ms.launcher())
    print("films:", ms._list_films())
    # real CLI call through the launcher
    r = ms._run(["--list"])
    print("--list rc:", r.returncode, "->", r.stdout.strip() or r.stderr.strip())

    server = MCPServer(name="cpp-motion-guide test")
    ms.register_tools(server)
    tools = asyncio.run(server.list_tools())
    names = [t.name for t in tools]
    print("tools:", names)
    assert set(names) == {
        "check_tools", "list_films", "film_info", "render_film",
        "new_film", "read_film_source", "write_film_source",
    }, names

    async def exercise() -> None:
        info = await server.call_tool("film_info", {"name": "starter"})
        print("film_info heads:", str(info)[:200])
        src = await server.call_tool("read_film_source", {"name": "starter"})
        text = str(src)
        print("source chars:", len(text), "has void main:", "void main" in text or "int main" in text)
        assert "film" in str(info).lower()

    asyncio.run(exercise())
    print("OK: all tools registered and wired")


if __name__ == "__main__":
    try:
        main()
        sys.exit(0)
    except Exception as exc:  # noqa: BLE001
        print("FAIL:", type(exc).__name__, exc)
        sys.exit(1)
