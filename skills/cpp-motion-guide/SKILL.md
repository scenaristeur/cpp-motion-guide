---
name: cpp-motion-guide
description: Render a C++ motion guide to a silent 1080p MP4 using this repository's own engine. Use when the user asks to create or test a camera move, a shot, a cut or a video preview without spending AI video credits. Drives the project's native launchers through an MCP server.
---

# C++ Motion Guide

Turn a shot list into a silent **1080p MP4** on this machine's CPU or GPU. The
project builds its own C++ renderer (`films/*/film.cpp` + `engine/`) and encodes
with FFmpeg, so there is **no API key, subscription or cloud render**.

Use the **MCP tools** below instead of running shell commands directly: they
call the same launcher the user would run and reuse the build cache.

## Configuration

The MCP server lives at `motion_guide_mcp/server.py`. It requires the
dependency `mcp` (installed in this project's virtual environment when present):

```sh
cd <repo-root>
python -m pip install -r motion_guide_mcp/requirements.txt
```

Example client entry (Claude Code `~/.claude.json` `mcpServers` stanza):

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

To install it as a runnable command instead (`mcp-motion-guide`):

```sh
python -m pip install -e motion_guide_mcp
```

If this repository is already open in the agent, prefer the repo-local skill so
no extra paths are needed; keep the four-step workflow from the README.

## Tools

| Tool | Purpose |
| --- | --- |
| `check_tools` | Verify the C++ compiler and FFmpeg/libx264 are ready. |
| `list_films` | List film folders under `films/`. |
| `film_info(name)` | Show fps and the per-shot list without rendering. |
| `render_film(name, layer, shot, start, frames, out)` | Render one MP4 and return its metadata + path. |
| `new_film(name)` | Create a fresh film folder copied from the starter. |
| `read_film_source(name)` / `write_film_source(name, content)` | Read or overwrite a film's `film.cpp`. |
| `list_films` / `film_info` | Discover which films and shots exist. |

## Workflow

1. `check_tools()` — fail fast if the compiler or FFmpeg is missing. Tell the
   user which tool to install and link its setup step in `docs/SETUP.md`.
2. `list_films()` then `film_info(name)` to confirm the scene and its shots.
3. Edit the film's `film.cpp` (via `read_film_source` / `write_film_source` or
   your file tools) **only** inside the target `films/<name>/` folder.
4. Preview the hardest shot with `render_film(name, shot=<n>, layer="wire")` or
   a few frames (`start=`/`frames=`), then render the full film.
5. Inspect the generated MP4 at the path returned. Fix unclear action and redo.

Return to the user: the MP4 path, per-shot timings, the renderer/adapter, the
export time and the exact replay command. Keep authoring time separate from
export time. **Stop before any cloud job.**

## Conventions

- Film names must match `[a-z0-9][a-z0-9_-]{0,49}`.
- Layers: `guide`, `clean`, `wire`, `depth`, `ids` (default `guide`).
- `shot` starts at 1; `start` is a frame index starting at 0.
- Prefer `guide`/`clean` for final export and `wire`/`ids` for checking action.
