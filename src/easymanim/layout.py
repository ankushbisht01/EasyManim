"""Small layout helpers."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from .element import Element

if TYPE_CHECKING:
    from .scene import Scene


class Layout:
    def __init__(self, scene: "Scene") -> None:
        self._scene = scene

    def row(self, *elements: Element[Any], gap: str | float = "lg") -> Element[Any]:
        return self._arrange("row", *elements, gap=gap)

    def column(self, *elements: Element[Any], gap: str | float = "lg") -> Element[Any]:
        return self._arrange("column", *elements, gap=gap)

    def grid(
        self,
        elements: list[Element[Any]],
        *,
        columns: int,
        gap: str | float = "md",
    ) -> Element[Any]:
        group = self._scene.group(*elements, name="grid")
        group.metadata["columns"] = columns
        self._scene.adapter.arrange(
            group.raw,
            direction=f"grid:{columns}",
            gap=self._scene.theme.spacing.resolve(gap),
        )
        return group

    def _arrange(
        self,
        direction: str,
        *elements: Element[Any],
        gap: str | float,
    ) -> Element[Any]:
        group = self._scene.group(*elements, name=direction)
        self._scene.adapter.arrange(
            group.raw,
            direction=direction,
            gap=self._scene.theme.spacing.resolve(gap),
        )
        return group

