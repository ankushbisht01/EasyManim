"""Generate the LLM prompt pack: a compact, always-current API card.

EasyManim is too new to have a footprint in any model's training data, so an
LLM writing EasyManim knows only what we put in its context. This module
builds that context *from the code itself*: the curated core verbs are
introspected from ``Scene``, and everything registered with ``@element``,
``@action``, or ``@template`` — including user plugins and pip-installed
packs — is documented automatically. Register an element in the morning and
it is in the afternoon's prompt with zero extra work.

Usage::

    easy prompt          # Markdown card; pipe into a system prompt or llms.txt
    easy prompt --json   # machine-readable form for structured generation
"""

from __future__ import annotations

import inspect
from collections.abc import Callable
from importlib import metadata
from typing import Any

from . import (
    components,  # noqa: F401 - importing registers components.
    domains,  # noqa: F401 - importing registers domain packs.
)
from .registry import registry
from .scene import Scene

_HEADER = """\
# EasyManim — API card

EasyManim is an intent-first layer over Manim Community Edition. The core
idea: **an element is a stable identity**. You create `eq` once and keep
talking to it — `morph`, `highlight`, `dim` — for the whole scene; the
framework does the placement, timing, and bookkeeping raw Manim makes you do
by hand.

A scene subclasses `easymanim.Scene` and implements `build(self)`. Everything
below is called as a method on the scene. Every element also exposes `.raw`
(the underlying Manim mobject) and the scene exposes `.manim`, so raw Manim
stays one attribute away.
"""

#: Author rules. Hand-written: these are the judgement calls that make output
#: good, which no amount of introspection can produce.
_RULES: tuple[str, ...] = (
    "An element is a stable identity: create it once, keep calling verbs on "
    "the same variable. `morph` changes it in place — never rebind or "
    "recreate it.",
    "Never compute coordinates. Place with `below=`, `beside=`, `at=` and "
    'anchors (`el.at("right")`); spacing comes from `buff=` presets, not '
    "hand-tuned floats.",
    "One idea per beat, and give every beat a `say=` line — visuals then "
    "hold for at least as long as the narration automatically.",
    'Colours are theme names — "accent", "success", "warning", "muted" — '
    "never hex values.",
    "Prefer a domain element (`array`, `tree`, `flow`, `axes`, `matrix`, …) "
    "over hand-assembled rectangles. For a domain nothing covers, model it as "
    "`self.diagram(nodes, edges)` — labelled things plus relationships, laid "
    "out automatically — before considering anything lower-level.",
    "Validate cheaply, render once: `easy check file.py SceneName --strict --json`, "
    "then `easy storyboard` for one PNG per beat, then `easy render`.",
    "No element fits? Extend instead of degrading: scaffold with "
    "`easy new element <name>`, put the raw Manim inside the plugin, and keep "
    "the scene intent-first. Registered plugins appear in this card "
    "automatically.",
)

#: The curated core: the verbs an author should reach for first, grouped the
#: way a human learns them. One-liners are hand-written (quality beats
#: introspection here); signatures are introspected so they can never drift.
_CORE_API: dict[str, list[tuple[str, str]]] = {
    "Create": [
        ("title", "Large heading, auto-placed at the top."),
        (
            "text",
            "Styled prose; `t2c={'word': 'accent'}` colours words, `gradient=` paints a preset.",
        ),
        ("math", "LaTeX equation; `isolate=[...]` marks substrings that morph independently."),
        ("label", "Small annotation for pointing at things."),
        ("caption", "One-line commentary; the previous caption clears automatically."),
        ("group", "Bundle elements; children stay individually addressable."),
        ("row", "Auto-layout children left-to-right; cascades in as it enters."),
        ("column", "Auto-layout children top-to-bottom; cascades in as it enters."),
    ],
    "Animate": [
        ("write", "Standard entrance for text and math."),
        (
            "show",
            "Generic entrance; placement kwargs `at=`, `below=`, `beside=`, `align=`, `buff=`.",
        ),
        ("draw_on", "Trace on tip-first — the entrance for lines and arrows."),
        ("pop", "Scale in from the centre — livelier than a fade."),
        ("typewriter", "Letter-at-a-time reveal for text."),
        (
            "morph",
            "Transform in place; the element keeps its identity. `match='tex'` for equations.",
        ),
        ("swap", "Replace one element with another in the same slot."),
        ("highlight", "Draw attention (`mode='box'`, or a colour flash via `color=`)."),
        ("emphasize", "Stronger, scaled emphasis."),
        ("pulse", "Brief attention pulse with no permanent change."),
        ("dim", "Push targets into the background."),
        ("dim_except", "Dim everything except the targets."),
        ("focus", "Dim the world and centre attention on one element."),
        ("hide", "Remove elements from the stage."),
        ("count_to", "Animate a number to a new value."),
        ("connect", "Arrow or line between two elements that places itself."),
    ],
    "Camera": [
        ("zoom", "Fly the camera in on targets; the scene continues in close-up."),
        ("pan_to", "Glide the camera to centre a target without changing zoom."),
        ("pull_back", "Return to the full default frame after `zoom`/`pan_to`."),
    ],
    "Narrate & structure": [
        (
            "beat",
            "`with self.beat(say='…'):` — visuals inside hold at least as long as the line.",
        ),
        ("narrate", "Timed caption: shows the line and holds for exactly its spoken length."),
        (
            "sync",
            "Attach word-level audio timestamps (Whisper JSON); beats then follow the real "
            "audio clock.",
        ),
        ("section", "Clears the stage and opens a titled chapter."),
        ("wait", "Hold; accepts seconds, 'read', or 'beat'. Scales with `theme.timing.pace`."),
    ],
    "Escape hatch": [
        ("play_raw", "Play raw Manim animations when no verb fits."),
        ("use_template", "Invoke a registered template by name."),
    ],
}

#: Human-readable titles for the registry's built-in modules. Anything not
#: listed here is a third-party or user plugin and is labelled as such.
_MODULE_TITLES = {
    "easymanim.diagram": "The universal diagram (any domain as nodes + edges)",
    "easymanim.moves": "Cinematic moves",
    "easymanim.components": "Diagram & code components",
    "easymanim.domains.ada": "Algorithms & data structures (ada)",
    "easymanim.domains.calculus": "Calculus",
    "easymanim.domains.data_structures": "Data structures",
    "easymanim.domains.linear_algebra": "Linear algebra",
    "easymanim.domains.probability": "Probability",
    "easymanim.domains.sequences": "Sequences",
}

#: The exemplary scene shipped inside the card. LLMs imitate what they are
#: shown, so this example leans on domain elements and narration beats — the
#: habits we want generated scenes to have. A unit test builds it under the
#: dry-run adapter, so the card can never carry a broken example.
PROMPT_EXAMPLE = '''\
from easymanim import Scene


class BinarySearch(Scene):
    def build(self):
        with self.beat(say="Binary search keeps halving the space."):
            title = self.title("Binary search")
            self.write(title)
            arr = self.array([1, 3, 7, 9, 12, 15], indices=True)
            self.show(arr, below=title)

        with self.beat(say="Two pointers frame the half that can still hold the answer."):
            lo = self.pointer(arr[0], label="lo", direction=(0, -1, 0))
            hi = self.pointer(arr[5], label="hi", direction=(0, -1, 0))
            self.show(lo, hi)

        with self.beat(say="One comparison against the middle discards half the array."):
            self.highlight(arr[2], mode="box")
            self.dim(arr[3], arr[4], arr[5])
'''


def _format_params(fn: Callable[..., Any]) -> str:
    """Render a compact call signature: names and short defaults, no types."""
    try:
        sig = inspect.signature(fn)
    except (TypeError, ValueError):
        return "(…)"
    params = list(sig.parameters.values())
    if params and params[0].name in ("self", "scene"):
        params = params[1:]
    parts: list[str] = []
    saw_star = False
    for param in params:
        if param.name.startswith("_"):
            continue
        if param.kind is inspect.Parameter.VAR_POSITIONAL:
            parts.append(f"*{param.name}")
            saw_star = True
            continue
        if param.kind is inspect.Parameter.VAR_KEYWORD:
            parts.append(f"**{param.name}")
            continue
        if param.kind is inspect.Parameter.KEYWORD_ONLY and not saw_star:
            parts.append("*")
            saw_star = True
        if param.default is inspect.Parameter.empty:
            parts.append(param.name)
        else:
            default = repr(param.default)
            if len(default) > 14:
                default = "…"
            parts.append(f"{param.name}={default}")
    return f"({', '.join(parts)})"


def _doc_line(fn: Callable[..., Any]) -> str:
    doc = inspect.getdoc(fn)
    return doc.strip().splitlines()[0] if doc else ""


def _version() -> str:
    try:
        return metadata.version("easymanim")
    except metadata.PackageNotFoundError:  # pragma: no cover - source checkout.
        return "unknown"


def _module_sort_key(module: str) -> tuple[int, str]:
    if module == "easymanim.diagram":
        return (0, module)  # The universal fallback leads: it covers any domain.
    if module in ("easymanim.components", "easymanim.moves"):
        return (1, module)
    if module.startswith("easymanim.domains"):
        return (2, module)
    return (3, module)  # Plugins come last, clearly labelled.


def _grouped_registry() -> dict[str, list[tuple[str, str, Callable[..., Any]]]]:
    """Registry entries as {module: [(kind, name, fn)]}, plugins included."""
    registry.load_entry_points()
    grouped: dict[str, list[tuple[str, str, Callable[..., Any]]]] = {}
    for kind, bucket in (("element", registry.elements), ("action", registry.actions)):
        for name, fn in sorted(bucket.items()):
            module = getattr(fn, "__module__", "unknown")
            grouped.setdefault(module, []).append((kind, name, fn))
    return grouped


def build_prompt() -> str:
    """The Markdown API card: header, rules, core verbs, registry, example."""
    lines: list[str] = [_HEADER]

    lines.append("## Rules\n")
    lines.extend(f"{i}. {rule}" for i, rule in enumerate(_RULES, start=1))
    lines.append("")

    lines.append("## Core scene API\n")
    for category, entries in _CORE_API.items():
        lines.append(f"### {category}\n")
        for name, blurb in entries:
            method = getattr(Scene, name, None)
            signature = _format_params(method) if callable(method) else "(…)"
            lines.append(f"- `self.{name}{signature}` — {blurb}")
        lines.append("")

    lines.append("## Element & action library\n")
    lines.append(
        "Generated from the live registry: anything registered with `@element`,\n"
        "`@action`, or `@template` — including your own plugins — appears here\n"
        "automatically and is called as `self.<name>(...)`.\n"
    )
    grouped = _grouped_registry()
    for module in sorted(grouped, key=_module_sort_key):
        title = _MODULE_TITLES.get(module, f"Plugin: `{module}`")
        lines.append(f"### {title}\n")
        for kind, name, fn in grouped[module]:
            doc = _doc_line(fn)
            suffix = f" — {doc}" if doc else ""
            lines.append(f"- `self.{name}{_format_params(fn)}`{suffix} [{kind}]")
        lines.append("")

    templates = sorted(registry.templates)
    if templates:
        lines.append("## Templates\n")
        lines.extend(f"- `self.use_template({name!r}, ...)`" for name in templates)
        lines.append("")

    lines.append("## Extending: when no element fits\n")
    lines.append(
        "Do not fall back to raw Manim inside a scene — write a plugin once and\n"
        "keep the scene intent-first. Scaffold with `easy new element <name>`:\n"
        "\n"
        "```python\n"
        "from easymanim import Element, Scene, element\n"
        "\n"
        '@element("orbit")\n'
        "def orbit_element(scene: Scene, *, name: str | None = None) -> Element:\n"
        '    """A body circling a centre."""\n'
        "    ...  # raw Manim lives here, via scene.adapter or scene.manim\n"
        '    return Element(raw=..., kind="orbit", name=name)\n'
        "```\n"
        "\n"
        "Import the module and `self.orbit(...)` works everywhere; this card\n"
        "documents it automatically on the next `easy prompt`.\n"
    )

    lines.append("## Example\n")
    lines.append("```python")
    lines.append(PROMPT_EXAMPLE.rstrip())
    lines.append("```")
    return "\n".join(lines) + "\n"


def build_prompt_json() -> dict[str, Any]:
    """The same card as structured data, for schema-guided generation."""
    core = []
    for category, entries in _CORE_API.items():
        for name, blurb in entries:
            method = getattr(Scene, name, None)
            signature = _format_params(method) if callable(method) else "(…)"
            core.append(
                {
                    "name": name,
                    "category": category,
                    "signature": f"self.{name}{signature}",
                    "doc": blurb,
                }
            )
    library = []
    for module, items in _grouped_registry().items():
        for kind, name, fn in items:
            library.append(
                {
                    "name": name,
                    "kind": kind,
                    "module": module,
                    "signature": f"self.{name}{_format_params(fn)}",
                    "doc": _doc_line(fn),
                }
            )
    return {
        "library": "easymanim",
        "version": _version(),
        "rules": list(_RULES),
        "core": core,
        "elements": [entry for entry in library if entry["kind"] == "element"],
        "actions": [entry for entry in library if entry["kind"] == "action"],
        "templates": sorted(registry.templates),
        "example": PROMPT_EXAMPLE,
    }
