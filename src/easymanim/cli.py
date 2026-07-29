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
    scene_cls = _load_scene(Path(args.file), args.scene)
    scene = scene_cls() if getattr(args, "real", False) else scene_cls.dry_run()
    scene.build()
    mode = "real" if getattr(args, "real", False) else "dry-run"

    if getattr(args, "strict", False) or args.bounds or args.collisions:
        issues = scene.layout_issues(bounds=args.bounds, collisions=args.collisions)
        if issues:
            print(f"FAIL: {args.scene} has {len(issues)} layout issue(s):", file=sys.stderr)
            for issue in issues:
                print(f"  {issue}", file=sys.stderr)
            return 1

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
    check.set_defaults(func=_cmd_check)

    plan = subparsers.add_parser("plan", help="Print the EasyManim action plan.")
    plan.add_argument("file")
    plan.add_argument("scene")
    plan.set_defaults(func=_cmd_plan)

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
