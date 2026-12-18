# Expose C++ Motion Guide as an MCP server

The render loop ships as a [Model Context Protocol](https://modelcontextprotocol.io)
server so Claude Code, Codex and other MCP hosts can build, inspect and render a
motion guide by calling tools instead of hand-running shell commands.

Everything is local: the server drives this repository's own launcher
(`linux_guide.py` / `mac_guide.py` / `guide.py`) for the current OS, so it
reuses the same compiler, build cache, FFmpeg encoder and MP4 validation a
person would use from a terminal.

## What the server exposes

Tools (`motion_guide_mcp/server.py`):

| Tool | What it does |
| --- | --- |
| `check_tools` | Verify the C++ compiler and FFmpeg/libx264 are ready. |
| `list_films` | List film folders under `films/`. |
| `film_info(name)` | Show fps and every shot (name, first frame, length). |
| `render_film(name, ...)` | Render one MP4 and return its JSON metadata + path. |
| `new_film(name)` | Copy the starter into a new `films/<name>/`. |
| `read_film_source(name)` | Return the film's `film.cpp` text. |
| `write_film_source(name, content)` | Overwrite an existing film's `film.cpp`. |

`render_film` accepts `layer` (`guide`/`clean`/`wire`/`depth`/`ids`), `shot`
(beginning at 1), `start`/`frames` frame ranges, and `out` for a custom path. It
returns the same sidecar JSON the CLI writes next to the MP4.

## Install

The SDK dependency is the official `mcp` package (v2):

```sh
python -m venv .venv && source .venv/bin/activate   # optional venv
python -m pip install -r motion_guide_mcp/requirements.txt
```

Or install the bundled console script:

```sh
python -m pip install -e motion_guide_mcp
# now `python -m motion_guide_mcp.server` and the `mcp-motion-guide` command work
```

## Connect a client (stdio)

Claude Code (`~/.claude.json`, `mcpServers`):

```json
{
  "mcpServers": {
    "cpp-motion-guide": {
      "command": "<repo-root>/.venv/bin/python",
      "args": ["-m", "motion_guide_mcp.server"]
    }
  }
}
```

Point `command` at your venv's `python` (or a system Python that has `mcp`
installed). The server must start from the repository root where `guide.py`,
`films/` and `engine/` live.

### Smoke test

```sh
source .venv/bin/activate
PYTHONPATH=motion_guide_mcp python tests/test_mcp.py
```

Expected: lists `alpine`, `boutique_j1`, `starter`; all 7 tools registered;
`film_info`/`read_film_source` return real data.

## Authoring skill

[`skills/cpp-motion-guide/SKILL.md`](../skills/cpp-motion-guide/SKILL.md) is a
self-contained agent skill: copy that folder into an agent's skill directory
(e.g. `~/.claude/skills/`) to teach it the workflow — check tools, pick a film,
edit `film.cpp`, preview the hard shot with `wire`, then render the full film
and report MP4 path, shot timings, renderer, export time and replay command.
