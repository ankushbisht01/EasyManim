"""Manim Community Edition adapter for EasyManim."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from importlib import metadata
from typing import Any

from ..adapter import AnimationOptions
from ..errors import ManimAdapterError


def _version_tuple(version: str) -> tuple[int, int, int]:
    head = version.split("+", 1)[0]
    parts = head.split(".")
    major, minor, patch = (parts + ["0", "0", "0"])[:3]
    return int(major), int(minor), int(patch)


class ManimCE020Adapter:
    """Adapter for Manim CE 0.20.x."""

    version = "0.20"

    def __init__(self) -> None:
        try:
            import manim as manim_module
        except Exception as exc:  # pragma: no cover - depends on environment.
            raise ManimAdapterError(
                "Manim Community Edition is not installed.",
                hint='Install with: pip install "manim>=0.20.1,<0.21"',
            ) from exc
        self.m = manim_module

    def assert_supported(self) -> None:
        try:
            installed = metadata.version("manim")
        except metadata.PackageNotFoundError as exc:  # pragma: no cover.
            raise ManimAdapterError(
                "Could not determine installed Manim version.",
                hint='Install with: pip install "manim>=0.20.1,<0.21"',
            ) from exc

        parsed = _version_tuple(installed)
        if parsed < (0, 20, 1) or parsed >= (0, 21, 0):
            raise ManimAdapterError(
                "Unsupported Manim Community Edition version.",
                context=f"installed={installed}, supported=>=0.20.1,<0.21",
                hint='Use: pip install "manim>=0.20.1,<0.21"',
            )

    def _rate_func(self, name: str) -> Any:
        mapping = {
            "ease_out_cubic": getattr(self.m, "ease_out_cubic", self.m.smooth),
            "ease_in_out_cubic": getattr(self.m, "ease_in_out_cubic", self.m.smooth),
            "ease_in_out_sine": getattr(self.m, "ease_in_out_sine", self.m.smooth),
        }
        return mapping.get(name, self.m.smooth)

    def make_text(self, text: str, style: Mapping[str, Any]) -> Any:
        # Manim's Text only accepts "bold" for weight, not numeric values or "normal".
        # We handle weight explicitly if it's "bold" but let others pass through if supported.
        kwargs = {key: value for key, value in style.items() if value is not None}
        weight = kwargs.pop("weight", None)
        if weight == "bold":
            kwargs["weight"] = getattr(self.m, "BOLD", "BOLD")
        elif weight is not None:
            # Re-add it if the user passed something specific,
            # in case they're using a custom font that supports it.
            kwargs["weight"] = weight

        # Typographic spacing. `leading` maps to Manim's line_spacing (multi-line
        # only); `tracking` is applied glyph-by-glyph afterwards because Manim's
        # Text exposes no letter-spacing. Both are no-ops at their defaults, so
        # existing text is byte-for-byte unchanged.
        tracking = kwargs.pop("tracking", 0.0) or 0.0
        leading = kwargs.pop("leading", 1.0)
        if leading is not None and leading != 1.0:
            kwargs["line_spacing"] = leading

        try:
            mob = self.m.Text(text, **kwargs)
        except TypeError:
            kwargs.pop("line_spacing", None)  # older Text without the kwarg
            mob = self.m.Text(text, **kwargs)

        if tracking:
            self._apply_tracking(mob, tracking)
        return mob

    def _apply_tracking(self, mob: Any, tracking: float) -> Any:
        """Open (or tighten) the space between glyphs by ``tracking`` units.

        Manim has no letter-spacing, so we nudge each glyph after the first by a
        cumulative offset. Recentre afterwards so the caller's later placement
        still pins the intended point.
        """
        glyphs = getattr(mob, "submobjects", None)
        if not glyphs or len(glyphs) < 2:
            return mob
        center_before = mob.get_center()
        for i in range(1, len(glyphs)):
            glyphs[i].shift(self.m.RIGHT * tracking * i)
        mob.move_to(center_before)
        return mob

    def make_rich_text(self, text: str, style: Mapping[str, Any]) -> Any:
        kwargs = {key: value for key, value in style.items() if value is not None}
        return self.m.Tex(text, **kwargs)

    def make_math(self, tex: str, style: Mapping[str, Any], isolate: list[str]) -> Any:
        kwargs = {key: value for key, value in style.items() if value is not None}
        if isolate:
            kwargs["substrings_to_isolate"] = isolate
        return self.m.MathTex(tex, **kwargs)

    def make_group(self, raw_items: Iterable[Any]) -> Any:
        return self.m.VGroup(*list(raw_items))

    def extract_tex_parts(self, raw: Any, parts: Mapping[str, str]) -> dict[str, Any]:
        extracted: dict[str, Any] = {}
        for name, tex in parts.items():
            getter = getattr(raw, "get_part_by_tex", None)
            part = getter(tex) if callable(getter) else None
            if part is not None:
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
        buff_value = 0.4 if buff is None else buff
        if isinstance(at, (tuple, list)):
            point = [at[0], at[1], at[2] if len(at) > 2 else 0]
            raw.move_to(point)
        elif at == "center":
            raw.move_to(self.m.ORIGIN)
        elif at == "top":
            raw.to_edge(self.m.UP, buff=buff_value)
        elif at == "bottom":
            raw.to_edge(self.m.DOWN, buff=buff_value)
        elif at == "left":
            raw.to_edge(self.m.LEFT, buff=buff_value)
        elif at == "right":
            raw.to_edge(self.m.RIGHT, buff=buff_value)

        if below is not None:
            raw.next_to(below, self.m.DOWN, buff=buff_value)
        if beside is not None:
            raw.next_to(beside, self.m.RIGHT, buff=buff_value)

        align_target = below or beside
        if align == "left" and align_target is not None:
            raw.align_to(align_target, self.m.LEFT)
        elif align == "right" and align_target is not None:
            raw.align_to(align_target, self.m.RIGHT)
        elif align == "center" and align_target is not None:
            raw.move_to(align_target)
        elif align == "left":
            raw.to_edge(self.m.LEFT, buff=buff_value)
        elif align == "right":
            raw.to_edge(self.m.RIGHT, buff=buff_value)

        if offset is not None:
            raw.shift(self.m.RIGHT * offset[0] + self.m.UP * offset[1])

    def arrange(self, raw: Any, *, direction: str, gap: float) -> None:
        if direction == "row":
            raw.arrange(self.m.RIGHT, buff=gap)
        elif direction == "column":
            raw.arrange(self.m.DOWN, buff=gap)
        elif direction.startswith("grid:"):
            columns = int(direction.split(":", 1)[1])
            raw.arrange_in_grid(cols=columns, buff=gap)
        else:
            raw.arrange(self.m.RIGHT, buff=gap)

    def fit_to_frame(
        self, raw: Any, frame_width: float, frame_height: float, pad: float = 0.3
    ) -> None:
        if (
            not hasattr(raw, "width")
            or not hasattr(raw, "height")
            or not hasattr(raw, "scale")
            or not hasattr(raw, "move_to")
        ):
            return
        fw, fh = frame_width, frame_height
        if raw.width > fw - 2 * pad:
            raw.scale((fw - 2 * pad) / raw.width)
            raw.move_to(self.m.ORIGIN)
        if raw.height > fh - 2 * pad:
            raw.scale((fh - 2 * pad) / raw.height)
            raw.move_to(self.m.ORIGIN)

    def make_code(self, source: str, language: str, style: Mapping[str, Any]) -> Any:
        font = style.get("font", "monospace")
        kwargs = dict(style)
        kwargs.pop("font", None)
        try:
            return self.m.Code(
                code_string=source,
                language=language,
                add_line_numbers=True,
                formatter_style="monokai",
                background="window",
                paragraph_config={"font": font},
                **kwargs,
            )
        except TypeError:
            return self.m.Code(
                code_string=source,
                language=language,
                add_line_numbers=True,
                formatter_style="monokai",
                background="window",
                font=font,
                **kwargs,
            )

    def make_table(
        self, data: list[list[str]], include_outer_lines: bool, line_color: str, text_color: str
    ) -> Any:
        table = self.m.Table(
            table=data,
            include_outer_lines=include_outer_lines,
            line_config={"color": line_color},
        )
        for entry in table.get_entries():
            entry.set_color(text_color)
        return table

    def make_bar_chart(
        self,
        values: list[float],
        bar_names: list[str] | None,
        y_range: list[float],
        bar_colors: list[str],
    ) -> Any:
        return self.m.BarChart(
            values=values,
            bar_names=bar_names,
            y_range=y_range,
            y_length=5,
            x_length=7,
            bar_colors=bar_colors,
        )

    def make_circle(self, radius: float, fill_color: str, stroke_color: str) -> Any:
        circle = self.m.Circle(
            radius=radius, color=stroke_color, fill_color=fill_color, fill_opacity=1
        )
        return circle

    def make_square(self, side_length: float, fill_color: str, stroke_color: str) -> Any:
        square = self.m.Square(
            side_length=side_length, color=stroke_color, fill_color=fill_color, fill_opacity=1
        )
        return square

    def make_rectangle(
        self,
        width: float,
        height: float,
        fill_color: str | None,
        stroke_color: str,
        fill_opacity: float,
        stroke_width: float,
    ) -> Any:
        rect = self.m.Rectangle(width=width, height=height)
        rect.set_stroke(stroke_color, width=stroke_width)
        if fill_color is not None:
            rect.set_fill(fill_color, opacity=fill_opacity)
        return rect

    def make_rounded_rectangle(
        self, width: float, height: float, corner_radius: float, fill_color: str, stroke_color: str
    ) -> Any:
        rect = self.m.RoundedRectangle(
            width=width,
            height=height,
            corner_radius=corner_radius,
            color=stroke_color,
            fill_color=fill_color,
            fill_opacity=1,
        )
        return rect

    def make_line(self, start: Any, end: Any, color: str, width: float) -> Any:
        return self.m.Line(start, end, color=color, stroke_width=width)

    def _arrow(
        self, start: Any, end: Any, *, buff: float, color: str, width: float, tip_length: float
    ) -> Any:
        """The single arrow constructor every arrow-like verb funnels through.

        ``tip_length`` is honoured as an absolute size: Manim would otherwise
        clamp the head to a fraction of the arrow's length
        (``max_tip_length_to_length_ratio``) and shrink the stroke on short
        arrows (``max_stroke_width_to_length_ratio``), so two arrows of
        different lengths grow different heads. Relaxing both caps and passing
        an explicit ``tip_length`` makes every arrow render identically.
        """
        return self.m.Arrow(
            start,
            end,
            buff=buff,
            color=color,
            stroke_width=width,
            tip_length=tip_length,
            max_tip_length_to_length_ratio=1.0,
            max_stroke_width_to_length_ratio=999.0,
        )

    def make_arrow(
        self,
        start: Any,
        end: Any,
        buff: float,
        color: str,
        width: float = 4.0,
        tip_length: float = 0.24,
    ) -> Any:
        return self._arrow(start, end, buff=buff, color=color, width=width, tip_length=tip_length)

    @staticmethod
    def _edge_point(raw: Any, toward: Any) -> Any:
        """Where the line to ``toward`` leaves ``raw``'s bounding box.

        Manim's own ``get_boundary_point`` returns the extreme *vertex* in a
        direction, which for a rectangle (or a group holding one) is a corner
        — so two vertically stacked boxes get an arrow that starts at one
        corner and ends at another, leaning across the drawing. Intersecting
        the centre-to-centre ray with the box instead lands the arrow on the
        face, centred, which is what an author means by "connect these".
        """
        import numpy as np

        center = np.array(raw.get_center(), dtype=float)
        delta = np.array(toward, dtype=float)[:3] - center
        half_w, half_h = float(raw.width) / 2, float(raw.height) / 2
        dx, dy = float(delta[0]), float(delta[1])
        if abs(dx) < 1e-9 and abs(dy) < 1e-9:
            return center
        scales = []
        if abs(dx) > 1e-9 and half_w > 0:
            scales.append(half_w / abs(dx))
        if abs(dy) > 1e-9 and half_h > 0:
            scales.append(half_h / abs(dy))
        if not scales:
            return center
        return center + delta * min(scales)

    def make_connector(
        self,
        start_raw: Any,
        end_raw: Any,
        color: str,
        width: float = 4.0,
        buff: float = 0.1,
        tip_length: float = 0.24,
    ) -> Any:
        # Resolve both attachment points from the two bounding boxes, then
        # build the arrow from plain points — the geometry is otherwise
        # identical to make_arrow, so the two share one tip/stroke policy
        # rather than drifting apart.
        try:
            start_center = start_raw.get_center()
            end_center = end_raw.get_center()
            start = self._edge_point(start_raw, end_center)
            end = self._edge_point(end_raw, start_center)
        except Exception:
            start = start_raw.get_center() if hasattr(start_raw, "get_center") else start_raw
            end = end_raw.get_center() if hasattr(end_raw, "get_center") else end_raw
        return self._arrow(start, end, buff=buff, color=color, width=width, tip_length=tip_length)

    def make_dot(self, point: Any, radius: float, color: str) -> Any:
        return self.m.Dot(point=point, radius=radius, color=color)

    def make_matrix(self, matrix: list[list[Any]], text_color: str) -> Any:
        m_matrix = self.m.Matrix(matrix, v_buff=0.8, h_buff=0.8)
        m_matrix.get_brackets().set_color(text_color)
        for entry in m_matrix.get_entries():
            entry.set_color(text_color)
        return m_matrix

    def make_vector(self, direction: list[float], color: str) -> Any:
        return self.m.Vector(direction, color=color)

    def make_number_plane(
        self, x_range: list[float], y_range: list[float], line_color: str, axis_color: str
    ) -> Any:
        return self.m.NumberPlane(
            x_range=x_range,
            y_range=y_range,
            background_line_style={
                "stroke_color": line_color,
                "stroke_width": 2,
                "stroke_opacity": 0.5,
            },
            axis_config={"color": axis_color},
        )

    def make_axes(
        self,
        x_range: list[float],
        y_range: list[float],
        axis_color: str,
        x_length: float = 9.0,
        y_length: float = 5.0,
        include_numbers: bool = True,
    ) -> Any:
        return self.m.Axes(
            x_range=x_range,
            y_range=y_range,
            x_length=x_length,
            y_length=y_length,
            axis_config={"color": axis_color, "include_numbers": include_numbers, "font_size": 20},
            tips=True,
        )

    def plot_on_axes(
        self, axes: Any, func: Any, color: str, area_opacity: float
    ) -> tuple[Any, Any]:
        curve = axes.plot(func, color=color)
        area = axes.get_area(curve, color=color, opacity=area_opacity)
        return curve, area

    # -- calculus / plotting helpers ----------------------------------------
    def axes_point(self, axes: Any, x: float, y: float) -> Any:
        return axes.coords_to_point(x, y)

    def axes_plot(self, axes: Any, func: Any, color: str, x_range: list[float] | None) -> Any:
        if x_range is not None:
            return axes.plot(func, color=color, x_range=x_range)
        return axes.plot(func, color=color)

    def axes_area(
        self, axes: Any, func: Any, x_range: list[float], color: str, opacity: float
    ) -> Any:
        graph = axes.plot(func, x_range=[x_range[0], x_range[1]])
        return axes.get_area(graph, x_range=[x_range[0], x_range[1]], color=color, opacity=opacity)

    def axes_riemann(self, axes: Any, func: Any, x_range: list[float], n: int, color: str) -> Any:
        graph = axes.plot(func, x_range=[x_range[0], x_range[1]])
        a, b = x_range[0], x_range[1]
        dx = (b - a) / max(1, n)
        return axes.get_riemann_rectangles(
            graph,
            x_range=[a, b],
            dx=dx,
            input_sample_type="left",
            stroke_width=0.4,
            stroke_color=self.m.WHITE,
            fill_opacity=0.7,
            color=color,
        )

    def axes_tangent(self, axes: Any, func: Any, x0: float, color: str, length: float) -> Any:
        h = 1e-5
        slope = (func(x0 + h) - func(x0 - h)) / (2 * h)
        y0 = func(x0)
        half = length / 2.0 / max(1.0, (1.0 + slope * slope) ** 0.5)
        p1 = axes.coords_to_point(x0 - half, y0 - slope * half)
        p2 = axes.coords_to_point(x0 + half, y0 + slope * half)
        line = self.m.Line(p1, p2, color=color, stroke_width=4)
        dot = self.m.Dot(axes.coords_to_point(x0, y0), color=color, radius=0.06)
        return self.m.VGroup(line, dot)

    def morph_survivor(self, old_raw: Any, new_raw: Any, match: str) -> Any:
        is_tex_pair = isinstance(old_raw, (self.m.MathTex, self.m.Tex)) and isinstance(
            new_raw,
            (self.m.MathTex, self.m.Tex),
        )
        if match == "replace" or match == "tex" or (match == "auto" and is_tex_pair):
            return new_raw
        return old_raw

    def show_animation(self, raw: Any, transition: str, opts: AnimationOptions) -> Any:
        transition = self._auto_transition(raw) if transition == "auto" else transition
        if transition == "write":
            return self.m.Write(raw, run_time=opts.run_time, rate_func=self._rate_func(opts.easing))
        if transition == "create":
            return self.m.Create(
                raw, run_time=opts.run_time, rate_func=self._rate_func(opts.easing)
            )
        if transition == "grow":
            return self.m.GrowFromEdge(
                raw,
                self.m.DOWN,
                run_time=opts.run_time,
                rate_func=self._rate_func(opts.easing),
            )
        if transition == "pop":
            return self.m.GrowFromCenter(
                raw, run_time=opts.run_time, rate_func=self._rate_func(opts.easing)
            )
        if transition == "typewriter":
            try:
                return self.m.AddTextLetterByLetter(raw, run_time=opts.run_time)
            except Exception:  # non-Text (no per-letter submobjects) → plain write
                return self.m.Write(
                    raw, run_time=opts.run_time, rate_func=self._rate_func(opts.easing)
                )
        return self.m.FadeIn(raw, run_time=opts.run_time, rate_func=self._rate_func(opts.easing))

    def apply_gradient(self, raw: Any, colors: Sequence[str]) -> Any:
        """Fill ``raw`` with a static colour ramp across its glyphs.

        Gradients the leaf glyphs directly rather than calling
        ``set_color_by_gradient``: the latter only spreads over top-level
        submobjects, which for a MathTex (a single group) comes out uniform.
        """
        stops = list(colors)
        if not stops:
            return raw
        leaves = (
            [m for m in raw.family_members_with_points()]
            if hasattr(raw, "family_members_with_points")
            else []
        )
        if len(leaves) > 1 and hasattr(self.m, "color_gradient"):
            ramp = self.m.color_gradient(stops, len(leaves))
            for leaf, col in zip(leaves, ramp, strict=True):
                leaf.set_color(col)
        elif hasattr(raw, "set_color_by_gradient"):
            raw.set_color_by_gradient(*stops)
        return raw

    def gradient_animation(self, raw: Any, colors: Sequence[str], opts: AnimationOptions) -> Any:
        return raw.animate(
            run_time=opts.run_time, rate_func=self._rate_func(opts.easing)
        ).set_color_by_gradient(*colors)

    def slide_in_animation(self, raw: Any, shift: Sequence[float], opts: AnimationOptions) -> Any:
        v = self.m.RIGHT * shift[0] + self.m.UP * shift[1]
        return self.m.FadeIn(
            raw, shift=v, run_time=opts.run_time, rate_func=self._rate_func(opts.easing)
        )

    def pulse_animation(
        self, raw: Any, *, scale: float, color: str | None, opts: AnimationOptions
    ) -> Any:
        kwargs: dict[str, Any] = {
            "scale_factor": scale,
            "run_time": opts.run_time,
            "rate_func": self._rate_func(opts.easing),
        }
        if color is not None:
            kwargs["color"] = color
        return self.m.Indicate(raw, **kwargs)

    def make_counter(self, value: float, *, decimals: int, style: Mapping[str, Any]) -> Any:
        kwargs = {k: v for k, v in style.items() if v is not None}
        cls = self.m.Integer if decimals == 0 else self.m.DecimalNumber
        if cls is self.m.DecimalNumber:
            kwargs["num_decimal_places"] = decimals
        return cls(value, **kwargs)

    def count_animation(self, raw: Any, value: float, opts: AnimationOptions) -> Any:
        return self.m.ChangeDecimalToValue(
            raw, value, run_time=opts.run_time, rate_func=self._rate_func(opts.easing)
        )

    def hide_animation(self, raw: Any, transition: str, opts: AnimationOptions) -> Any:
        if transition == "fade":
            return self.m.FadeOut(
                raw, run_time=opts.run_time, rate_func=self._rate_func(opts.easing)
            )
        return self.m.Uncreate(raw, run_time=opts.run_time, rate_func=self._rate_func(opts.easing))

    def morph_animation(
        self, old_raw: Any, new_raw: Any, match: str, opts: AnimationOptions
    ) -> Any:
        is_tex_pair = isinstance(old_raw, (self.m.MathTex, self.m.Tex)) and isinstance(
            new_raw,
            (self.m.MathTex, self.m.Tex),
        )
        if match == "tex" or (match == "auto" and is_tex_pair):
            return self.m.TransformMatchingTex(
                old_raw,
                new_raw,
                run_time=opts.run_time,
                rate_func=self._rate_func(opts.easing),
            )
        if match == "replace":
            return self.m.ReplacementTransform(
                old_raw,
                new_raw,
                run_time=opts.run_time,
                rate_func=self._rate_func(opts.easing),
            )
        return self.m.Transform(
            old_raw,
            new_raw,
            run_time=opts.run_time,
            rate_func=self._rate_func(opts.easing),
        )

    def highlight_animation(
        self,
        raw: Any,
        *,
        color: str,
        mode: str,
        opts: AnimationOptions,
    ) -> Any:
        if mode == "indicate":
            return self.m.Indicate(
                raw,
                color=color,
                run_time=opts.run_time,
                rate_func=self._rate_func(opts.easing),
            )
        return self.m.Circumscribe(
            raw,
            color=color,
            run_time=opts.run_time,
            rate_func=self._rate_func(opts.easing),
        )

    def dim_animation(self, raw: Any, *, amount: float, opts: AnimationOptions) -> Any:
        opacity = max(0.0, min(1.0, 1.0 - amount))
        return raw.animate(
            run_time=opts.run_time, rate_func=self._rate_func(opts.easing)
        ).set_opacity(opacity)

    def emphasize_animation(self, raw: Any, *, color: str, opts: AnimationOptions) -> Any:
        return raw.animate(
            run_time=opts.run_time, rate_func=self._rate_func(opts.easing)
        ).set_color(color)

    def apply_matrix_animation(
        self, raw: Any, matrix: Sequence[Sequence[float]], opts: AnimationOptions
    ) -> Any:
        # Note: Manim CE ApplyMatrix takes (matrix, mobject) in that order.
        return self.m.ApplyMatrix(
            matrix, raw, run_time=opts.run_time, rate_func=self._rate_func(opts.easing)
        )

    def shift_animation(self, raw: Any, vector: Sequence[float], opts: AnimationOptions) -> Any:
        v = [vector[0], vector[1], vector[2] if len(vector) > 2 else 0]
        return raw.animate(run_time=opts.run_time, rate_func=self._rate_func(opts.easing)).shift(v)

    def swap_animations(self, raw_a: Any, raw_b: Any, opts: AnimationOptions) -> list[Any]:
        pa = raw_a.get_center().copy()
        pb = raw_b.get_center().copy()
        arc = getattr(self.m, "PI", 3.141592653589793) / 2
        return [
            raw_a.animate(
                run_time=opts.run_time, path_arc=arc, rate_func=self._rate_func(opts.easing)
            ).move_to(pb),
            raw_b.animate(
                run_time=opts.run_time, path_arc=-arc, rate_func=self._rate_func(opts.easing)
            ).move_to(pa),
        ]

    def relabel_animation(self, old_raw: Any, text: str, color: str, opts: AnimationOptions) -> Any:
        new = self.m.Text(text, color=color)
        if hasattr(old_raw, "height") and old_raw.height > 0:
            new.scale_to_fit_height(old_raw.height)
        if hasattr(old_raw, "get_center"):
            new.move_to(old_raw.get_center())
        return self.m.Transform(
            old_raw, new, run_time=opts.run_time, rate_func=self._rate_func(opts.easing)
        )

    def apply_function_animation(self, raw: Any, func: Any, opts: AnimationOptions) -> Any:
        return self.m.ApplyPointwiseFunction(
            func, raw, run_time=opts.run_time, rate_func=self._rate_func(opts.easing)
        )

    def focus_animation(
        self, scene: Any, raw: Any, *, margin: float, opts: AnimationOptions
    ) -> Any:
        frame = getattr(getattr(scene, "camera", None), "frame", None)
        if frame is None:
            return self.m.Indicate(
                raw,
                run_time=opts.run_time,
                rate_func=self._rate_func(opts.easing),
            )
        width = getattr(raw, "width", 0) + margin * 2
        height = getattr(raw, "height", 0) + margin * 2

        target_aspect = width / height if height > 0 else 1.0
        frame_aspect = frame.width / frame.height if frame.height > 0 else 1.0

        target_width = width if target_aspect > frame_aspect else height * frame_aspect

        # Prevent over-zooming (e.g. on small elements like equations)
        min_frame_width = frame.width * 0.4
        target_width = max(target_width, min_frame_width)

        return (
            frame.animate(run_time=opts.run_time, rate_func=self._rate_func(opts.easing))
            .move_to(raw)
            .set(width=target_width)
        )

    def camera_pan_animation(self, scene: Any, raw: Any, opts: AnimationOptions) -> Any:
        frame = getattr(getattr(scene, "camera", None), "frame", None)
        if frame is None:
            return self.m.Indicate(
                raw, run_time=opts.run_time, rate_func=self._rate_func(opts.easing)
            )
        return frame.animate(
            run_time=opts.run_time, rate_func=self._rate_func(opts.easing)
        ).move_to(raw)

    def camera_reset_animation(self, scene: Any, opts: AnimationOptions) -> Any:
        frame = getattr(getattr(scene, "camera", None), "frame", None)
        if frame is None:
            return None
        return (
            frame.animate(run_time=opts.run_time, rate_func=self._rate_func(opts.easing))
            .move_to(self.m.ORIGIN)
            .set(width=self.m.config.frame_width)
        )

    def capture_frame(self, scene: Any, path: str) -> bool:
        get_frame = getattr(getattr(scene, "renderer", None), "get_frame", None)
        if not callable(get_frame):
            return False
        try:
            from PIL import Image  # Manim depends on Pillow, so this is safe.

            Image.fromarray(get_frame()).save(path)
        except Exception:  # pragma: no cover - renderer/backend specific.
            return False
        return True

    def play(self, scene: Any, animations: Iterable[Any], opts: AnimationOptions) -> None:
        animation_list = list(animations)
        if animation_list:
            if opts.stagger and len(animation_list) > 1:
                scene.play(self.m.LaggedStart(*animation_list, lag_ratio=opts.stagger))
            else:
                scene.play(*animation_list)

    def wait(self, scene: Any, duration: float) -> None:
        if hasattr(scene, "_manim_wait"):
            scene._manim_wait(duration)
        else:
            scene.wait(duration)

    def _auto_transition(self, raw: Any) -> str:
        if isinstance(raw, (self.m.MathTex, self.m.Tex, self.m.Text)):
            return "write"
        return "fade"
