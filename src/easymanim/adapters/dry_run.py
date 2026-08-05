"""A Manim-free adapter used for checks, plans, and tests."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any

from ..adapter import AnimationOptions


def _as_point(value: Any, fallback: tuple[float, float, float]) -> tuple[float, float, float]:
    """Coerce a coordinate to ``(x, y, z)``; keep ``fallback`` for a non-point."""
    if isinstance(value, (tuple, list)) and value and not isinstance(value[0], str):
        try:
            x = float(value[0])
            y = float(value[1]) if len(value) > 1 else 0.0
            z = float(value[2]) if len(value) > 2 else 0.0
            return (x, y, z)
        except (TypeError, ValueError):
            return fallback
    return fallback


@dataclass
class DryRunMobject:
    kind: str
    payload: Any
    children: list[Any] = field(default_factory=list)
    placement: dict[str, Any] = field(default_factory=dict)
    opacity: float = 1.0
    #: Tracked scene-space centre. Set whenever the mobject is placed at an
    #: explicit coordinate, so geometry checks (frame bounds, collisions) have
    #: real numbers to reason about under a dry run.
    center: tuple[float, float, float] = (0.0, 0.0, 0.0)

    def __getitem__(self, key: int | slice) -> Any:
        return self.children[key]

    def get_part_by_tex(self, tex: str) -> Any | None:
        for child in self.children:
            if isinstance(child, DryRunMobject) and child.payload == tex:
                return child
        return None

    def scale(self, factor: float) -> DryRunMobject:
        self.placement["scale"] = self.placement.get("scale", 1.0) * factor
        return self

    def shift(self, vector: Any) -> DryRunMobject:
        return self

    def move_to(self, point: Any) -> DryRunMobject:
        self.placement["at"] = "custom"
        self.center = _as_point(point, self.center)
        return self

    def set_color(self, color: Any, family: bool = True) -> DryRunMobject:
        return self

    def set_fill(self, color: Any = None, opacity: float = 1.0, **kwargs: Any) -> DryRunMobject:
        return self

    def set_stroke(self, color: Any = None, opacity: float = 1.0, **kwargs: Any) -> DryRunMobject:
        return self

    def set_opacity(self, opacity: float = 1.0, **kwargs: Any) -> DryRunMobject:
        self.opacity = opacity
        return self

    @property
    def animate(self) -> DryRunAnimateBuilder:
        """Stand in for Manim's ``.animate`` so verbs that build animations by
        chaining still run under a dry run instead of raising."""
        return DryRunAnimateBuilder(self)

    def get_center(self) -> tuple[float, float, float]:
        return self.center

    def get_corner(self, direction: Any) -> list[float]:
        # Offset the tracked centre by half the bounds in the requested
        # direction, so anchors like ``.at("right")`` land where a render would
        # put them instead of collapsing every corner onto the origin.
        cx, cy, cz = self.center
        dx = float(direction[0]) if len(direction) > 0 else 0.0
        dy = float(direction[1]) if len(direction) > 1 else 0.0
        return [cx + dx * self.width / 2, cy + dy * self.height / 2, cz]

    def get_edge_center(self, direction: Any) -> list[float]:
        return self.get_corner(direction)

    # Approximate bounds. Nothing is laid out in a dry run, but verbs that
    # measure before placing (alignment, anchors) must not crash or return
    # zero-width for text — a plan built on zeros hides real overflow.
    @property
    def width(self) -> float:
        payload = self.payload if isinstance(self.payload, dict) else {}
        if "width" in payload:
            return float(payload["width"])
        text = payload.get("text") or payload.get("tex")
        if isinstance(text, str):
            size = float((payload.get("style") or {}).get("font_size") or 24)
            return len(text) * size * 0.023
        if self.children:
            return max((getattr(c, "width", 0.0) for c in self.children), default=0.0)
        return 0.0

    @property
    def height(self) -> float:
        payload = self.payload if isinstance(self.payload, dict) else {}
        if "height" in payload:
            return float(payload["height"])
        text = payload.get("text") or payload.get("tex")
        if isinstance(text, str):
            return float((payload.get("style") or {}).get("font_size") or 24) * 0.035
        if self.children:
            return max((getattr(c, "height", 0.0) for c in self.children), default=0.0)
        return 0.0


@dataclass(frozen=True)
class DryRunAnimation:
    name: str
    target: Any
    options: AnimationOptions
    payload: dict[str, Any] = field(default_factory=dict)


class DryRunAnimateBuilder:
    """Chainable no-op mirroring ``mobject.animate`` and ``mobject.animate(...)``.

    Verbs that build animations by chaining off a mobject would otherwise raise
    under a dry run, which is precisely when ``easy check`` should still work.
    """

    def __init__(self, target: Any, **options: Any) -> None:
        self._target = target
        self._options = options

    def __call__(self, **options: Any) -> DryRunAnimateBuilder:
        return DryRunAnimateBuilder(self._target, **options)

    def __getattr__(self, name: str) -> Any:
        if name.startswith("_"):
            raise AttributeError(name)

        def record(*args: Any, **kwargs: Any) -> DryRunAnimation:
            return DryRunAnimation(
                f"animate:{name}",
                self._target,
                AnimationOptions(
                    action=name,
                    run_time=float(self._options.get("run_time", 0.0) or 0.0),
                    easing=str(self._options.get("rate_func", "default")),
                ),
                {"args": args, "kwargs": kwargs},
            )

        return record


class DryRunAdapter:
    version = "dry-run"

    def __init__(self) -> None:
        self.plays: list[list[DryRunAnimation]] = []
        self.waits: list[float] = []
        self.captures: list[str] = []

    def assert_supported(self) -> None:
        return None

    def make_text(self, text: str, style: Mapping[str, Any]) -> DryRunMobject:
        return DryRunMobject("text", {"text": text, "style": dict(style)})

    def make_rich_text(self, text: str, style: Mapping[str, Any]) -> DryRunMobject:
        return DryRunMobject("rich", {"text": text, "style": dict(style)})

    def make_math(self, tex: str, style: Mapping[str, Any], isolate: list[str]) -> DryRunMobject:
        parts = [DryRunMobject("tex_part", part) for part in isolate]
        return DryRunMobject("math", {"tex": tex, "style": dict(style)}, parts)

    def make_group(self, raw_items: Iterable[Any]) -> DryRunMobject:
        return DryRunMobject("group", "group", list(raw_items))

    def extract_tex_parts(self, raw: Any, parts: Mapping[str, str]) -> dict[str, Any]:
        extracted: dict[str, Any] = {}
        for name, tex in parts.items():
            part = raw.get_part_by_tex(tex) if hasattr(raw, "get_part_by_tex") else None
            if part is None:
                part = DryRunMobject("tex_part", tex)
            extracted[name] = part
        return extracted

    def place(
        self,
        raw: Any,
        *,
        at: str | Sequence[float] | None = None,
        below: Any | None = None,
        beside: Any | None = None,
        align: str | None = None,
        offset: tuple[float, float] | None = None,
        buff: float | None = None,
    ) -> None:
        if hasattr(raw, "placement"):
            raw.placement.update(
                {
                    "at": at,
                    "below": below,
                    "beside": beside,
                    "align": align,
                    "offset": offset,
                    "buff": buff,
                }
            )
        if isinstance(at, (tuple, list)) and hasattr(raw, "center"):
            raw.center = _as_point(at, raw.center)

    def arrange(self, raw: Any, *, direction: str, gap: float) -> None:
        if hasattr(raw, "placement"):
            raw.placement.update({"arrange": direction, "gap": gap})

    def fit_to_frame(
        self, raw: Any, frame_width: float, frame_height: float, pad: float = 0.3
    ) -> None:
        pass

    def make_code(self, source: str, language: str, style: Mapping[str, Any]) -> DryRunMobject:
        return DryRunMobject("code", {"source": source, "language": language, "style": dict(style)})

    # Structured mobjects expose the accessors their element factories probe
    # for (`get_entries`, `bars`, `get_brackets`). Without them the factories
    # take their `hasattr` fallbacks, `parts` comes back empty, and `easy check`
    # both fails on valid scenes and silently accepts invalid part names.
    def make_table(
        self, data: list[list[str]], include_outer_lines: bool, line_color: str, text_color: str
    ) -> DryRunMobject:
        rows = [[DryRunMobject("table.cell", {"text": str(v)}) for v in row] for row in data]
        mob = DryRunMobject("table", {"data": data}, [cell for row in rows for cell in row])
        mob.get_entries = lambda pos=None: (  # type: ignore[attr-defined]
            mob.children if pos is None else rows[pos[0] - 1][pos[1] - 1]
        )
        return mob

    def make_bar_chart(
        self,
        values: list[float],
        bar_names: list[str] | None,
        y_range: list[float],
        bar_colors: list[str],
    ) -> DryRunMobject:
        mob = DryRunMobject(
            "bar_chart", {"values": values}, [DryRunMobject("bar", {"value": v}) for v in values]
        )
        mob.bars = mob.children  # type: ignore[attr-defined]
        return mob

    def make_circle(self, radius: float, fill_color: str, stroke_color: str) -> DryRunMobject:
        return DryRunMobject("circle", {"radius": radius})

    def make_square(self, side_length: float, fill_color: str, stroke_color: str) -> DryRunMobject:
        return DryRunMobject("square", {"side_length": side_length})

    def make_rectangle(
        self,
        width: float,
        height: float,
        fill_color: str | None,
        stroke_color: str,
        fill_opacity: float,
        stroke_width: float,
    ) -> DryRunMobject:
        return DryRunMobject("rectangle", {"width": width, "height": height})

    def make_rounded_rectangle(
        self, width: float, height: float, corner_radius: float, fill_color: str, stroke_color: str
    ) -> DryRunMobject:
        return DryRunMobject("rounded_rectangle", {"width": width, "height": height})

    def make_line(self, start: Any, end: Any, color: str, width: float) -> DryRunMobject:
        return DryRunMobject("line", {"start": start, "end": end})

    def make_arrow(
        self,
        start: Any,
        end: Any,
        buff: float,
        color: str,
        width: float = 4.0,
        tip_length: float = 0.24,
    ) -> Any:
        return DryRunMobject(
            "Arrow",
            payload={
                "start": start,
                "end": end,
                "buff": buff,
                "color": color,
                "stroke_width": width,
                "tip_length": tip_length,
            },
        )

    def make_connector(
        self,
        start_raw: Any,
        end_raw: Any,
        color: str,
        width: float = 4.0,
        buff: float = 0.1,
        tip_length: float = 0.24,
    ) -> Any:
        return DryRunMobject(
            "Connector",
            payload={
                "start_raw": start_raw,
                "end_raw": end_raw,
                "color": color,
                "stroke_width": width,
                "buff": buff,
                "tip_length": tip_length,
            },
        )

    def make_dot(self, point: Any, radius: float, color: str) -> Any:
        return DryRunMobject("Dot", payload={"point": point, "radius": radius, "color": color})

    def make_matrix(self, matrix: list[list[Any]], text_color: str) -> DryRunMobject:
        entries = [DryRunMobject("matrix.entry", {"text": str(v)}) for row in matrix for v in row]
        mob = DryRunMobject("matrix", {"matrix": matrix}, entries)
        mob.get_entries = lambda: entries  # type: ignore[attr-defined]
        mob.get_brackets = lambda: DryRunMobject("brackets", None)  # type: ignore[attr-defined]
        return mob

    def make_vector(self, direction: list[float], color: str) -> DryRunMobject:
        return DryRunMobject("vector", {"direction": direction})

    def make_number_plane(
        self, x_range: list[float], y_range: list[float], line_color: str, axis_color: str
    ) -> DryRunMobject:
        return DryRunMobject("number_plane", {"x": x_range, "y": y_range})

    def make_axes(
        self,
        x_range: list[float],
        y_range: list[float],
        axis_color: str,
        x_length: float = 9.0,
        y_length: float = 5.0,
        include_numbers: bool = True,
    ) -> DryRunMobject:
        return DryRunMobject("axes", {"x": x_range, "y": y_range})

    def plot_on_axes(
        self, axes: Any, func: Any, color: str, area_opacity: float
    ) -> tuple[DryRunMobject, DryRunMobject]:
        return DryRunMobject("curve", {}), DryRunMobject("area", {})

    def axes_point(self, axes: Any, x: float, y: float) -> list[float]:
        return [float(x), float(y), 0.0]

    def axes_plot(self, axes: Any, func: Any, color: str, x_range: Any) -> DryRunMobject:
        return DryRunMobject("curve", {"color": color})

    def axes_area(
        self, axes: Any, func: Any, x_range: Any, color: str, opacity: float
    ) -> DryRunMobject:
        return DryRunMobject("area", {"x_range": x_range})

    def axes_riemann(self, axes: Any, func: Any, x_range: Any, n: int, color: str) -> DryRunMobject:
        return DryRunMobject("riemann", {"n": n})

    def axes_tangent(
        self, axes: Any, func: Any, x0: float, color: str, length: float
    ) -> DryRunMobject:
        return DryRunMobject("tangent", {"x0": x0})

    def morph_survivor(self, old_raw: Any, new_raw: Any, match: str) -> Any:
        return new_raw

    def show_animation(self, raw: Any, transition: str, opts: AnimationOptions) -> DryRunAnimation:
        return DryRunAnimation(f"show:{transition}", raw, opts)

    def hide_animation(self, raw: Any, transition: str, opts: AnimationOptions) -> DryRunAnimation:
        return DryRunAnimation(f"hide:{transition}", raw, opts)

    def morph_animation(
        self, old_raw: Any, new_raw: Any, match: str, opts: AnimationOptions
    ) -> DryRunAnimation:
        return DryRunAnimation("morph", old_raw, opts, {"new": new_raw, "match": match})

    def highlight_animation(
        self,
        raw: Any,
        *,
        color: str,
        mode: str,
        opts: AnimationOptions,
    ) -> DryRunAnimation:
        return DryRunAnimation("highlight", raw, opts, {"color": color, "mode": mode})

    def dim_animation(self, raw: Any, *, amount: float, opts: AnimationOptions) -> DryRunAnimation:
        if hasattr(raw, "opacity"):
            raw.opacity = max(0.0, min(1.0, 1.0 - amount))
        return DryRunAnimation("dim", raw, opts, {"amount": amount})

    def emphasize_animation(
        self, raw: Any, *, color: str, opts: AnimationOptions
    ) -> DryRunAnimation:
        if hasattr(raw, "color"):
            raw.color = color
        return DryRunAnimation("emphasize", raw, opts, {"color": color})

    def slide_in_animation(self, raw: Any, shift: Any, opts: AnimationOptions) -> DryRunAnimation:
        return DryRunAnimation("slide_in", raw, opts, {"shift": shift})

    def apply_gradient(self, raw: Any, colors: Any) -> Any:
        if isinstance(raw, DryRunMobject) and isinstance(raw.payload, dict):
            raw.payload["gradient"] = list(colors)
        return raw

    def gradient_animation(self, raw: Any, colors: Any, opts: AnimationOptions) -> DryRunAnimation:
        return DryRunAnimation("gradient", raw, opts, {"colors": list(colors)})

    def pulse_animation(
        self, raw: Any, *, scale: float, color: str | None, opts: AnimationOptions
    ) -> DryRunAnimation:
        return DryRunAnimation("pulse", raw, opts, {"scale": scale, "color": color})

    def make_counter(
        self, value: float, *, decimals: int, style: Mapping[str, Any]
    ) -> DryRunMobject:
        return DryRunMobject(
            "counter", {"value": value, "decimals": decimals, "style": dict(style)}
        )

    def count_animation(self, raw: Any, value: float, opts: AnimationOptions) -> DryRunAnimation:
        if isinstance(raw, DryRunMobject) and isinstance(raw.payload, dict):
            raw.payload["value"] = value
        return DryRunAnimation("count", raw, opts, {"value": value})

    def apply_matrix_animation(
        self, raw: Any, matrix: Sequence[Sequence[float]], opts: AnimationOptions
    ) -> Any:
        return {"type": "apply_matrix", "target": raw, "matrix": matrix, "opts": opts}

    def shift_animation(self, raw: Any, vector: Any, opts: AnimationOptions) -> DryRunAnimation:
        return DryRunAnimation("shift", raw, opts, {"vector": vector})

    def swap_animations(
        self, raw_a: Any, raw_b: Any, opts: AnimationOptions
    ) -> list[DryRunAnimation]:
        return [DryRunAnimation("swap", raw_a, opts), DryRunAnimation("swap", raw_b, opts)]

    def relabel_animation(
        self, old_raw: Any, text: str, color: str, opts: AnimationOptions
    ) -> DryRunAnimation:
        return DryRunAnimation("relabel", old_raw, opts, {"text": text})

    def apply_function_animation(self, raw: Any, func: Any, opts: AnimationOptions) -> Any:
        return {"type": "apply_function", "target": raw, "func": func, "opts": opts}

    def focus_animation(
        self, scene: Any, raw: Any, *, margin: float, opts: AnimationOptions
    ) -> DryRunAnimation:
        return DryRunAnimation("focus", raw, opts, {"margin": margin})

    def camera_pan_animation(self, scene: Any, raw: Any, opts: AnimationOptions) -> DryRunAnimation:
        return DryRunAnimation("camera_pan", raw, opts)

    def camera_reset_animation(self, scene: Any, opts: AnimationOptions) -> DryRunAnimation:
        return DryRunAnimation("camera_reset", None, opts)

    def capture_frame(self, scene: Any, path: str) -> bool:
        # No pixels under a dry run; record the request so tests can assert
        # per-beat capture without touching the filesystem.
        self.captures.append(path)
        return True

    def _rate_func(self, name: str) -> Any:
        """Easing is meaningless without rendering, but verbs ask every adapter
        for one — so answer, rather than making ``easy check`` fail on scenes
        that render perfectly well."""
        return name

    def play(self, scene: Any, animations: Iterable[Any], opts: AnimationOptions) -> None:
        self.plays.append(list(animations))

    def wait(self, scene: Any, duration: float) -> None:
        self.waits.append(duration)
