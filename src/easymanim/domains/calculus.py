"""Calculus / function-graphing domain for EasyManim.

Adds an ``axes`` component whose verbs read like the math they draw:

    ax = self.axes(x_range=(0, 5), y_range=(0, 6))
    self.show(ax)
    curve = ax.plot(lambda x: 0.5 * x**2)          # a function graph
    area  = ax.area(lambda x: 0.5 * x**2, (1, 4))  # shaded integral
    rects = ax.riemann(lambda x: 0.5 * x**2, (1, 4), n=8)
    tan   = ax.tangent(lambda x: 0.5 * x**2, x0=3) # derivative as a slope
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any

from ..element import Element
from ..registry import element
from ..scene import Scene
from .sequences import StatefulElement


class AxesElement(StatefulElement):
    """A coordinate system you can plot functions, areas and tangents on."""

    def _wrap(self, raw: Any, kind: str, name: str | None = None) -> Element[Any]:
        el = self.scene._wrap(raw, kind=kind, name=name)
        el.metadata["no_fit"] = True  # positioned in axes coords; never auto-fit
        return el

    def point(
        self,
        x: float,
        y: float,
        *,
        color: str = "accent",
        radius: float = 0.06,
        name: str | None = None,
    ) -> Element[Any]:
        p = self.scene.adapter.axes_point(self.raw, x, y)
        raw = self.scene.adapter.make_dot(
            p, radius=radius, color=self.scene.theme.colors.resolve(color)
        )
        return self._wrap(raw, "dot", name)

    def plot(
        self,
        fn: Callable[[float], float],
        *,
        color: str = "accent",
        x_range: Sequence[float] | None = None,
        name: str | None = None,
    ) -> Element[Any]:
        raw = self.scene.adapter.axes_plot(
            self.raw,
            fn,
            self.scene.theme.colors.resolve(color),
            list(x_range) if x_range is not None else None,
        )
        return self._wrap(raw, "curve", name)

    def area(
        self,
        fn: Callable[[float], float],
        x_range: Sequence[float],
        *,
        color: str = "accent",
        opacity: float = 0.45,
        name: str | None = None,
    ) -> Element[Any]:
        raw = self.scene.adapter.axes_area(
            self.raw, fn, list(x_range), self.scene.theme.colors.resolve(color), opacity
        )
        return self._wrap(raw, "area", name)

    def riemann(
        self,
        fn: Callable[[float], float],
        x_range: Sequence[float],
        *,
        n: int = 8,
        color: str = "accent",
        name: str | None = None,
    ) -> Element[Any]:
        raw = self.scene.adapter.axes_riemann(
            self.raw, fn, list(x_range), n, self.scene.theme.colors.resolve(color)
        )
        return self._wrap(raw, "riemann", name)

    def tangent(
        self,
        fn: Callable[[float], float],
        x0: float,
        *,
        color: str = "warning",
        length: float = 4.0,
        name: str | None = None,
    ) -> Element[Any]:
        raw = self.scene.adapter.axes_tangent(
            self.raw, fn, x0, self.scene.theme.colors.resolve(color), length
        )
        return self._wrap(raw, "tangent", name)


@element("axes")
def axes_element(
    scene: Scene,
    *,
    x_range: Sequence[float] = (0, 5, 1),
    y_range: Sequence[float] = (0, 5, 1),
    numbers: bool = True,
    name: str | None = None,
) -> AxesElement:
    """A coordinate system. Plot on it with .plot / .area / .riemann / .tangent."""
    raw = scene.adapter.make_axes(
        list(x_range),
        list(y_range),
        axis_color=scene.theme.colors.text,
        include_numbers=numbers,
    )
    return AxesElement(
        scene=scene,
        raw=raw,
        kind="axes",
        name=name,
        metadata={"x_range": list(x_range), "y_range": list(y_range), "no_fit": True},
    )
