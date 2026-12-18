"""Expose C++ Motion Guide to coding assistants through Model Context Protocol.

The server discovers a desktop, runs --check, lists films, inspects the shot
list, renders an MP4 and edits a film. It never installs anything on its own:
every tool delegates to the native launcher so the binary matches what a person
would run on the same machine.

  Linux   -> python linux_guide.py   (portable CPU renderer)
  macOS   -> python mac_guide.py     (Metal, falls back to CPU)
  Windows -> python guide.py         (Direct3D 11 GPU)

Run it for a client that speaks the stdio transport, e.g.

    python -m motion_guide_mcp.server
"""
from __future__ import annotations

import asyncio
import json
import subprocess
import sys
from pathlib import Path

from mcp.server.mcpserver import MCPServer

ROOT = Path(__file__).resolve().parent.parent

# The finish line printed by guide.render(): "... | <seconds> s ... | <path>.mp4"
_MP4_MARKER = " from launch to MP4 | "


def launcher() -> str:
    """Return the name of the launcher script for this OS."""
    if sys.platform == "linux":
        return "linux_guide.py"
    if sys.platform == "darwin":
        return "mac_guide.py"
    if sys.platform == "win32":
        return "guide.py"
    raise RuntimeError(f"Unsupported platform: {sys.platform}")


def _run(args: list[str], timeout: float = 900.0) -> subprocess.CompletedProcess:
    cmd = [sys.executable, launcher(), *args]
    return subprocess.run(
        cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout, check=False
    )


def _returncode_or(r: subprocess.CompletedProcess) -> str:
    if r.returncode == 0:
        return r.stdout
    raise RuntimeError((r.stderr or r.stdout).strip())


def _list_films() -> list[str]:
    out = []
    for film in sorted((ROOT / "films").glob("*/film.cpp")):
        out.append(film.parent.name)
    return out


def _film_source(name: str) -> Path:
    source = ROOT / "films" / name / "film.cpp"
    if not source.is_file():
        raise ValueError(f"Unknown film. Try list_films().")
    return source


def _latest_mp4(name: str) -> Path:
    folder = ROOT / "renders" / name
    candidates = list(folder.glob("*.mp4"))
    if not candidates:
        raise RuntimeError("Render produced no MP4.")
    return max(candidates, key=lambda p: p.stat().st_mtime)


def _read_json(out: str) -> dict:
    for token in out.split():
        if token.endswith(".mp4"):
            sidecar = Path(token).with_suffix(".json")
            if sidecar.is_file():
                return json.loads(sidecar.read_text(encoding="utf-8"))
    raise RuntimeError("Could not locate the render JSON.")


async def run(cmd: list[str], timeout: float = 900.0) -> str:
    """Delegate one launcher command off the event loop, return text or raise."""
    return await asyncio.to_thread(_run_after_launcher, cmd, timeout)


def _run_after_launcher(cmd: list[str], timeout: float) -> str:
    r = _run(cmd, timeout=timeout)
    return _returncode_or(r)


def register_tools(server: MCPServer) -> None:
    @server.add_tool
    async def check_tools() -> str:
        """Verify the build tools (C++ compiler and FFmpeg) are ready."""
        return await run(["--check"])

    @server.add_tool
    async def list_films() -> str:
        """List the film names currently present under films/."""
        return "\n".join(_list_films()) or "(no films)"

    @server.add_tool
    async def film_info(name: str) -> str:
        """Show the shot list and metadata for a film without rendering."""
        out = await run([name, "--info"])
        return out

    @server.add_tool
    async def render_film(
        name: str,
        layer: str = "guide",
        shot: int | None = None,
        start: int | None = None,
        frames: int | None = None,
        out: str | None = None,
    ) -> str:
        """Render one film to a silent 1080p MP4 and return its metadata.

        Args:
            name: a film folder under films/.
            layer: guide, clean, wire, depth or ids.
            shot: render a single shot (starting at 1).
            start: first frame (overridden by shot).
            frames: number of frames (overridden by shot).
            out: optional output MP4 path.
        """
        args = [name, "--pass", layer]
        if shot is not None:
            args += ["--shot", str(shot)]
        else:
            if start is not None:
                args += ["--start", str(start)]
            if frames is not None:
                args += ["--frames", str(frames)]
        if out:
            args += ["--out", str(out)]
        text = await run(args)
        meta = _read_json(text)
        meta["_mp4"] = str(_latest_mp4(name))
        return json.dumps(meta, indent=2)

    @server.add_tool
    async def new_film(name: str) -> str:
        """Create a fresh film folder copied from the starter."""
        return await run(["--new", name])

    @server.add_tool
    async def read_film_source(name: str) -> str:
        """Return the current C++ source of a film."""
        return _film_source(name).read_text(encoding="utf-8")

    @server.add_tool
    async def write_film_source(name: str, content: str) -> str:
        """Overwrite the C++ source of an existing film (keep authoring separate)."""
        source = _film_source(name)
        source.write_text(content, encoding="utf-8")
        return f"Wrote {source.relative_to(ROOT)}"


def main() -> None:
    server = MCPServer(
        name="cpp-motion-guide",
        title="C++ Motion Guide",
        version="0.1.0",
        description="Render camera moves and cuts as silent 1080p MP4s on the "
                    "desktop CPU or GPU through this project's native launchers.",
    )
    register_tools(server)
    server.run()


if __name__ == "__main__":
    main()
