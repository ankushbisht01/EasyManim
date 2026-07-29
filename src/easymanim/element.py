"""Element wrappers around Manim mobjects."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any, Generic, TypeVar

from .errors import EquationMatchError, UnknownElementError

RawT = TypeVar("RawT")


@dataclass
class Element(Generic[RawT]):
    """A stable framework handle for a Manim mobject.

    ``raw`` is deliberately public. EasyManim should reduce the need to touch
    Manim directly, not prevent it.
    """

    raw: RawT
    kind: str = "mobject"
    id: str | None = None
    name: str | None = None
    parts: dict[str, Any] = field(default_factory=dict)
    children: list[Element[Any]] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)

    def __getitem__(self, key: str | int | slice) -> Element[Any]:
        if isinstance(key, str):
            return self.part(key)

        if self.children:
            child = self.children[key]  # type: ignore[index]
            if isinstance(child, list):
                return as_element(child, kind=f"{self.kind}.slice")
            return child

        try:
            raw_part = self.raw[key]  # type: ignore[index]
        except (
            IndexError,
            KeyError,
            TypeError,
        ) as exc:  # pragma: no cover - depends on Manim internals.
            raise UnknownElementError(
                f"Element {self.label!r} does not expose index {key!r}.",
                hint="Use a named part, a child element, or the raw Manim mobject.",
            ) from exc
        return Element(
            raw=raw_part, kind=f"{self.kind}.part", name=str(key), metadata={"parent": self}
        )

    @property
    def label(self) -> str:
        return self.name or self.id or self.kind

    # -- anchors ----------------------------------------------------------
    #: Where on the bounding box each name points.
    _ANCHORS = {
        "center": (0, 0),
        "top": (0, 1),
        "bottom": (0, -1),
        "left": (-1, 0),
        "right": (1, 0),
        "top_left": (-1, 1),
        "top_right": (1, 1),
        "bottom_left": (-1, -1),
        "bottom_right": (1, -1),
    }

    def at(self, anchor: str = "center") -> tuple[float, float]:
        """A point on this element's bounding box, as ``(x, y)``.

        Lets one element be positioned against another without the caller
        recomputing half-widths by hand::

            scene.show(arrow, at=box.at("right"))
        """
        if anchor not in self._ANCHORS:
            raise UnknownElementError(
                f"Unknown anchor: {anchor!r}",
                hint=f"Use one of: {', '.join(sorted(self._ANCHORS))}.",
            )
        getter = getattr(self.raw, "get_corner", None)
        if not callable(getter):
            raise UnknownElementError(
                f"Element {self.label!r} has no measurable bounds.",
                hint="Anchors need a Manim mobject underneath.",
            )
        dx, dy = self._ANCHORS[anchor]
        point = getter([dx, dy, 0])
        return (float(point[0]), float(point[1]))

    @property
    def size(self) -> tuple[float, float]:
        """``(width, height)`` in scene units."""
        return (
            float(getattr(self.raw, "width", 0.0) or 0.0),
            float(getattr(self.raw, "height", 0.0) or 0.0),
        )

    def part(self, key: str, *, required: bool = True) -> Element[Any]:
        if key in self.parts:
            part_val = self.parts[key]
            if isinstance(part_val, Element):
                return part_val
            return Element(
                raw=part_val,
                kind=f"{self.kind}.part",
                name=key,
                metadata={"parent": self},
            )

        getter = getattr(self.raw, "get_part_by_tex", None)
        if callable(getter):
            raw_part = getter(key)
            if raw_part is not None:
                return Element(
                    raw=raw_part,
                    kind=f"{self.kind}.part",
                    name=key,
                    metadata={"parent": self},
                )

        if required:
            known = ", ".join(sorted(self.parts)) or "none"
            raise EquationMatchError(
                f"Could not find part {key!r} in element {self.label!r}.",
                hint=f"Declare it with parts={{...}} or isolate=[...]. Known parts: {known}.",
            )

        return Element(raw=None, kind=f"{self.kind}.missing", name=key, metadata={"parent": self})

    def update_raw(self, raw: Any, *, parts: Mapping[str, Any] | None = None) -> Element[Any]:
        """Mutate this handle's underlying raw object and optionally its parts.

        Unlike ``Theme.with_()`` this mutates in-place and returns ``self``
        so that the same id stays valid on the stage.
        """
        self.raw = raw
        if parts is not None:
            self.parts = dict(parts)
        return self

    def named(self, name: str) -> Element[RawT]:
        self.name = name
        return self

    def copy_handle(self, **updates: Any) -> Element[Any]:
        return replace(self, **updates)


def as_element(value: Any, *, kind: str = "mobject", name: str | None = None) -> Element[Any]:
    if isinstance(value, Element):
        return value

    if isinstance(value, Sequence) and not isinstance(value, (str, bytes)):
        children = [as_element(item) for item in value]
        return Element(raw=value, kind=kind, name=name, children=children)

    return Element(raw=value, kind=kind, name=name)
