"""MCP server: the discovery layer for agents.

``easy agent`` solves discovery for file-reading assistants; this solves it
for tool-calling ones. ``easy mcp`` exposes EasyManim to any MCP-capable
agent (Claude Code, Cursor, Gemini CLI, ...) so the model *finds* the API
card, the validator, and the planner on its own — nobody pastes context by
hand, and the card is always generated from the live registry, plugins
included.

The tool functions are plain and dependency-free; only ``serve`` needs the
optional ``mcp`` package (``pip install "easymanim[mcp]"``).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .errors import EasyManimError


def api_card() -> str:
    """The EasyManim API card: rules, core verbs, and every registered element.

    Call this before writing any EasyManim code.
    """
    from .prompt import build_prompt

    return build_prompt()


def check_scene(file: str, scene: str, strict: bool = True) -> dict[str, Any]:
    """Validate a scene without rendering; returns structured issues.

    Issues carry ``did_you_mean`` suggestions — apply them and re-check.
    """
    from .cli import check_payload

    return check_payload(file, scene, strict=strict)


def plan_scene(file: str, scene: str) -> list[dict[str, Any]]:
    """The scene's action-by-action plan with timings, for review pre-render."""
    from .cli import _load_scene

    scene_cls = _load_scene(Path(file), scene)
    built = scene_cls.dry_run()
    built.build()
    return [
        {
            "index": entry.index,
            "action": entry.action,
            "label": entry.label,
            "duration": entry.duration,
        }
        for entry in built.plan
    ]


def scaffold_plugin(kind: str, name: str) -> str:
    """A plugin template for a new element or action (raw Manim goes inside).

    Use this when no existing element fits the domain, instead of writing
    raw Manim in the scene.
    """
    from .cli import _ACTION_TEMPLATE, _ELEMENT_TEMPLATE

    if kind not in ("element", "action"):
        raise EasyManimError(
            f"Unknown plugin kind: {kind!r}.", hint='Use "element" or "action".'
        )
    if not name.isidentifier():
        raise EasyManimError(
            f"{name!r} is not a valid plugin name.", hint="Use a Python identifier."
        )
    template = _ELEMENT_TEMPLATE if kind == "element" else _ACTION_TEMPLATE
    return template.format(name=name)


#: Everything the server exposes, in the order agents should learn them.
TOOLS = (api_card, check_scene, plan_scene, scaffold_plugin)


def serve() -> int:
    """Run the stdio MCP server (blocks until the client disconnects)."""
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise EasyManimError(
            "The MCP server needs the optional `mcp` package.",
            hint='Install with: pip install "easymanim[mcp]"',
        ) from exc

    app = FastMCP("easymanim")
    for tool in TOOLS:
        app.tool()(tool)
    app.run()
    return 0
