"""Adapter protocol isolating EasyManim from Manim CE details."""

from __future__ import annotations

from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol, runtime_checkable


@dataclass(frozen=True)
class AnimationOptions:
    action: str
    run_time: float
    easing: str
    stagger: float | None = None


@runtime_checkable
class ManimAdapter(Protocol):
    version: str

    def assert_supported(self) -> None: ...

    def make_text(self, text: str, style: Mapping[str, Any]) -> Any: ...

    def make_rich_text(self, text: str, style: Mapping[str, Any]) -> Any: ...

    def make_math(self, tex: str, style: Mapping[str, Any], isolate: list[str]) -> Any: ...

    def make_group(self, raw_items: Iterable[Any]) -> Any: ...

    def extract_tex_parts(self, raw: Any, parts: Mapping[str, str]) -> dict[str, Any]: ...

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
    ) -> None: ...

    def arrange(self, raw: Any, *, direction: str, gap: float) -> None: ...

    def make_code(self, source: str, language: str, style: Mapping[str, Any]) -> Any: ...

    def make_table(
        self, data: list[list[str]], include_outer_lines: bool, line_color: str, text_color: str
    ) -> Any: ...

    def make_bar_chart(
        self,
        values: list[float],
        bar_names: list[str] | None,
        y_range: list[float],
        bar_colors: list[str],
    ) -> Any: ...

    def make_circle(self, radius: float, fill_color: str, stroke_color: str) -> Any: ...

    def make_square(self, side_length: float, fill_color: str, stroke_color: str) -> Any: ...

    def make_rectangle(
        self,
        width: float,
        height: float,
        fill_color: str | None,
        stroke_color: str,
        fill_opacity: float,
        stroke_width: float,
    ) -> Any: ...

    def make_rounded_rectangle(
        self, width: float, height: float, corner_radius: float, fill_color: str, stroke_color: str
    ) -> Any: ...

    def make_line(self, start: Any, end: Any, color: str, width: float) -> Any: ...

    def make_arrow(
        self,
        start: Any,
        end: Any,
        buff: float,
        color: str,
        width: float = 4.0,
        tip_length: float = 0.24,
    ) -> Any: ...

    def make_connector(
        self,
        start_raw: Any,
        end_raw: Any,
        color: str,
        width: float = 4.0,
        buff: float = 0.1,
        tip_length: float = 0.24,
    ) -> Any: ...

    def make_dot(self, point: Any, radius: float, color: str) -> Any: ...

    def make_matrix(self, matrix: list[list[Any]], text_color: str) -> Any: ...

    def make_vector(self, direction: list[float], color: str) -> Any: ...

    def make_number_plane(
        self, x_range: list[float], y_range: list[float], line_color: str, axis_color: str
    ) -> Any: ...

    def make_axes(
        self,
        x_range: list[float],
        y_range: list[float],
        axis_color: str,
        x_length: float = 9.0,
        y_length: float = 5.0,
        include_numbers: bool = True,
    ) -> Any: ...

    def plot_on_axes(
        self, axes: Any, func: Any, color: str, area_opacity: float
    ) -> tuple[Any, Any]: ...

    # -- calculus / plotting helpers ----------------------------------------

    def axes_point(self, axes: Any, x: float, y: float) -> Any: ...

    def axes_plot(self, axes: Any, func: Any, color: str, x_range: list[float] | None) -> Any: ...

    def axes_area(
        self, axes: Any, func: Any, x_range: list[float], color: str, opacity: float
    ) -> Any: ...

    def axes_riemann(
        self, axes: Any, func: Any, x_range: list[float], n: int, color: str
    ) -> Any: ...

    def axes_tangent(self, axes: Any, func: Any, x0: float, color: str, length: float) -> Any: ...

    def fit_to_frame(
        self, raw: Any, frame_width: float, frame_height: float, pad: float = 0.3
    ) -> None: ...

    def morph_survivor(self, old_raw: Any, new_raw: Any, match: str) -> Any: ...

    def show_animation(self, raw: Any, transition: str, opts: AnimationOptions) -> Any: ...

    def hide_animation(self, raw: Any, transition: str, opts: AnimationOptions) -> Any: ...

    def morph_animation(
        self, old_raw: Any, new_raw: Any, match: str, opts: AnimationOptions
    ) -> Any: ...

    def highlight_animation(
        self,
        raw: Any,
        *,
        color: str,
        mode: str,
        opts: AnimationOptions,
    ) -> Any: ...

    def emphasize_animation(self, raw: Any, *, color: str, opts: AnimationOptions) -> Any: ...

    def slide_in_animation(self, raw: Any, shift: Any, opts: AnimationOptions) -> Any: ...

    def apply_gradient(self, raw: Any, colors: Sequence[str]) -> Any: ...

    def gradient_animation(
        self, raw: Any, colors: Sequence[str], opts: AnimationOptions
    ) -> Any: ...

    def pulse_animation(
        self, raw: Any, *, scale: float, color: str | None, opts: AnimationOptions
    ) -> Any: ...

    def make_counter(self, value: float, *, decimals: int, style: Mapping[str, Any]) -> Any: ...

    def count_animation(self, raw: Any, value: float, opts: AnimationOptions) -> Any: ...

    def dim_animation(self, raw: Any, *, amount: float, opts: AnimationOptions) -> Any: ...

    def focus_animation(
        self, scene: Any, raw: Any, *, margin: float, opts: AnimationOptions
    ) -> Any: ...

    def camera_pan_animation(self, scene: Any, raw: Any, opts: AnimationOptions) -> Any: ...

    def camera_reset_animation(self, scene: Any, opts: AnimationOptions) -> Any: ...

    def capture_frame(self, scene: Any, path: str) -> bool: ...

    def apply_matrix_animation(self, raw: Any, matrix: Any, opts: AnimationOptions) -> Any: ...

    def shift_animation(self, raw: Any, vector: Any, opts: AnimationOptions) -> Any: ...

    def swap_animations(self, raw_a: Any, raw_b: Any, opts: AnimationOptions) -> list[Any]: ...

    def relabel_animation(
        self, old_raw: Any, text: str, color: str, opts: AnimationOptions
    ) -> Any: ...

    def apply_function_animation(self, raw: Any, func: Any, opts: AnimationOptions) -> Any: ...

    def play(self, scene: Any, animations: Iterable[Any], opts: AnimationOptions) -> None: ...

    def wait(self, scene: Any, duration: float) -> None: ...

    def _rate_func(self, name: str) -> Any: ...


def default_adapter() -> ManimAdapter:
    from .adapters.manim_ce import ManimCE020Adapter

    return ManimCE020Adapter()
