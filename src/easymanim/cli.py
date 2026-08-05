"""Command line tools for EasyManim."""

from __future__ import annotations

import argparse
import importlib.util
import subprocess
import sys
from pathlib import Path
from types import ModuleType

from .errors import EasyManimError
from .scene import Scene


def _load_module(path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(path.stem, path)
    if spec is None or spec.loader is None:
        raise EasyManimError(f"Could not import scene file: {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[path.stem] = module
    spec.loader.exec_module(module)
    return module


def _load_scene(path: Path, name: str) -> type[Scene]:
    module = _load_module(path)
    obj = getattr(module, name, None)
    if obj is None:
        raise EasyManimError(f"Scene {name!r} was not found in {path}.")
    if not isinstance(obj, type) or not issubclass(obj, Scene):
        raise EasyManimError(f"{name!r} is not an EasyManim Scene subclass.")
    return obj


def _cmd_check(args: argparse.Namespace) -> int:
    as_json = getattr(args, "as_json", False)
    mode = "real" if getattr(args, "real", False) else "dry-run"

    def emit(ok: bool, issues: list[dict[str, object]]) -> int:
        if as_json:
            import json

            payload = {"ok": ok, "scene": args.scene, "mode": mode, "issues": issues}
            print(json.dumps(payload, indent=2))
        return 0 if ok else 1

    try:
        scene_cls = _load_scene(Path(args.file), args.scene)
        scene = scene_cls() if getattr(args, "real", False) else scene_cls.dry_run()
        scene.build()
    except EasyManimError as exc:
        if not as_json:
            raise
        return emit(False, [exc.to_dict()])
    except Exception as exc:  # noqa: BLE001 - a check must report, not crash.
        if not as_json:
            raise
        # A plain Python error in the user's scene, reported in the same
        # structured shape so a generation loop can self-correct from it.
        return emit(False, [{"error": type(exc).__name__, "message": str(exc)}])

    if getattr(args, "strict", False) or args.bounds or args.collisions:
        issues = scene.layout_issues(bounds=args.bounds, collisions=args.collisions)
        if issues:
            if as_json:
                return emit(False, [{"error": "LayoutIssue", "message": str(i)} for i in issues])
            print(f"FAIL: {args.scene} has {len(issues)} layout issue(s):", file=sys.stderr)
            for issue in issues:
                print(f"  {issue}", file=sys.stderr)
            return 1

    if as_json:
        return emit(True, [])
    print(f"OK: {args.scene} builds with EasyManim {mode} adapter.")
    return 0


def _cmd_plan(args: argparse.Namespace) -> int:
    scene_cls = _load_scene(Path(args.file), args.scene)
    scene = scene_cls.dry_run()
    scene.build()
    print(args.scene)
    total = 0.0
    for entry in scene.plan:
        minutes = int(total // 60)
        seconds = total % 60
        timestamp = f"{minutes:02d}:{seconds:04.1f}"
        line = (
            f"  {entry.index:02d} {timestamp}"
            f" {entry.action:<10} {entry.label:<30}"
            f" {entry.duration:>5.2f}s"
        )
        print(line)
        total += entry.duration
    print(f"\nTOTAL ≈ {total:.1f}s")
    return 0


def _cmd_prompt(args: argparse.Namespace) -> int:
    # Imported here so `easy prompt` failures surface as normal errors rather
    # than breaking every other subcommand at import time.
    from .prompt import build_prompt, build_prompt_json

    if getattr(args, "as_json", False):
        import json

        print(json.dumps(build_prompt_json(), indent=2))
    else:
        print(build_prompt(), end="")
    return 0


def _cmd_render(args: argparse.Namespace) -> int:
    quality_flags = {
        "low": "-ql",
        "medium": "-qm",
        "high": "-qh",
        "production": "-qp",
    }
    command = ["manim", quality_flags[args.quality], args.file, args.scene]
    if args.open:
        command.append("--preview")
    return subprocess.run(command, check=False).returncode


_ELEMENT_TEMPLATE = '''"""A custom EasyManim element: `self.{name}(...)` wherever this is imported.

Raw Manim lives HERE, once, behind a name — scenes stay intent-first. After
importing this module, `easy prompt` documents the element automatically.
"""

from __future__ import annotations

from typing import Any

from easymanim import Element, Scene, element


@element("{name}")
def {name}_element(
    scene: Scene,
    *,
    name: str | None = None,
) -> Element[Any]:
    """One line saying what this element shows. Shown by `easy prompt`."""
    # Build raw mobjects through scene.adapter (theme-aware, dry-run safe):
    box = scene.adapter.make_rectangle(
        width=2.0,
        height=1.0,
        fill_color=scene.theme.colors.surface,
        stroke_color=scene.theme.colors.accent,
        fill_opacity=0.4,
        stroke_width=2.0,
    )
    # Or drop to raw Manim directly when the adapter has no helper:
    #     circle = scene.manim.Circle(radius=1.0)
    parts = {{"box": box}}
    return Element(
        raw=scene.adapter.make_group([box]),
        kind="{name}",
        name=name,
        parts=parts,
    )
'''

_ACTION_TEMPLATE = '''"""A custom EasyManim action: `self.{name}(...)` wherever this is imported."""

from __future__ import annotations

from typing import Any

from easymanim import Element, Scene, action


@action("{name}")
def {name}_action(
    scene: Scene,
    target: Element[Any],
    **opts: Any,
) -> Element[Any]:
    """One line saying what this action does. Shown by `easy prompt`."""
    # Compose existing verbs — they are beat-safe and theme-aware:
    scene.pulse(target, **opts)
    return target
'''


def _cmd_new(args: argparse.Namespace) -> int:
    name = args.name
    if not name.isidentifier():
        raise EasyManimError(
            f"{name!r} is not a valid element name.",
            hint="Use a Python identifier, e.g. `easy new element orbit`.",
        )
    template = _ELEMENT_TEMPLATE if args.kind == "element" else _ACTION_TEMPLATE
    path = Path(args.out or f"{name}_{args.kind}.py")
    if path.exists():
        raise EasyManimError(
            f"{path} already exists.",
            hint="Pass --out to choose another file.",
        )
    path.write_text(template.format(name=name))
    print(f"Created {path}.")
    print(f"  1. Implement the body, then `import {path.stem}` in your scene file.")
    print(f"  2. Use it: self.{name}(...)")
    print("  3. `easy prompt` now documents it — regenerate context for your LLM.")
    return 0


def _cmd_storyboard(args: argparse.Namespace) -> int:
    import os

    out = Path(args.out or f"storyboard/{args.scene}")
    out.mkdir(parents=True, exist_ok=True)
    quality_flags = {"low": "-ql", "medium": "-qm", "high": "-qh"}
    command = ["manim", quality_flags[args.quality], "--disable_caching", args.file, args.scene]
    env = dict(os.environ, EASYMANIM_STORYBOARD_DIR=str(out))
    code = subprocess.run(command, env=env, check=False).returncode
    if code == 0:
        frames = sorted(out.glob("*.png"))
        print(f"{len(frames)} storyboard frame(s) in {out}/")
        for frame in frames:
            print(f"  {frame}")
    return code


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="easy", description="EasyManim command line tools.")
    parser.add_argument(
        "--debug-manim", action="store_true", help="Print original Manim tracebacks."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    check = subparsers.add_parser("check", help="Validate a scene without rendering.")
    check.add_argument("file")
    check.add_argument("scene")
    check.add_argument(
        "--real", action="store_true", help="Instantiate real Manim objects to validate kwargs."
    )
    check.add_argument(
        "--strict", action="store_true", help="Fail if any container's content overflows its box."
    )
    check.add_argument(
        "--bounds", action="store_true", help="Also fail on anything crossing the frame edge."
    )
    check.add_argument(
        "--collisions", action="store_true", help="Also fail on substantially overlapping elements."
    )
    check.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="Report structured JSON (for editors and LLM self-correction loops).",
    )
    check.set_defaults(func=_cmd_check)

    plan = subparsers.add_parser("plan", help="Print the EasyManim action plan.")
    plan.add_argument("file")
    plan.add_argument("scene")
    plan.set_defaults(func=_cmd_plan)

    prompt = subparsers.add_parser(
        "prompt",
        help="Print the API card (prompt pack) for LLM context or quick reference.",
    )
    prompt.add_argument(
        "--json",
        dest="as_json",
        action="store_true",
        help="Emit machine-readable JSON instead of Markdown.",
    )
    prompt.set_defaults(func=_cmd_prompt)

    new = subparsers.add_parser(
        "new", help="Scaffold an extension: a custom element or action plugin file."
    )
    new.add_argument("kind", choices=["element", "action"])
    new.add_argument("name", help="Verb name, e.g. `orbit` becomes self.orbit(...).")
    new.add_argument("--out", help="Target file (default: <name>_<kind>.py).")
    new.set_defaults(func=_cmd_new)

    storyboard = subparsers.add_parser(
        "storyboard",
        help="Render one PNG per beat — fast visual feedback for humans and multimodal LLMs.",
    )
    storyboard.add_argument("file")
    storyboard.add_argument("scene")
    storyboard.add_argument("--out", help="Output directory (default: storyboard/<Scene>).")
    storyboard.add_argument(
        "--quality", choices=["low", "medium", "high"], default="low"
    )
    storyboard.set_defaults(func=_cmd_storyboard)

    render = subparsers.add_parser("render", help="Render through the Manim CLI.")
    render.add_argument("file")
    render.add_argument("scene")
    render.add_argument("--quality", choices=["low", "medium", "high", "production"], default="low")
    render.add_argument("--open", action="store_true", help="Ask Manim to open the result.")
    render.set_defaults(func=_cmd_render)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    if getattr(args, "debug_manim", False):
        import os

        os.environ["EASYMANIM_DEBUG"] = "1"
    try:
        return int(args.func(args))
    except EasyManimError as exc:
        print(exc, file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
