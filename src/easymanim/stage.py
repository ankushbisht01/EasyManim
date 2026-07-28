"""Stage state for currently visible EasyManim elements."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Any

from .element import Element


@dataclass
class Stage:
    _items: dict[str, Element[Any]] = field(default_factory=dict)

    def add(self, *elements: Element[Any]) -> None:
        for element in elements:
            if element.id is not None:
                self._items[element.id] = element

    def remove(self, *elements: Element[Any]) -> None:
        for element in elements:
            if element.id is not None:
                self._items.pop(element.id, None)

    def all(self) -> list[Element[Any]]:
        return list(self._items.values())

    def clear(self) -> None:
        self._items.clear()

    def has(self, element: Element[Any]) -> bool:
        """Return True if the element is currently on stage."""
        return element.id is not None and element.id in self._items

    def without(self, keep: Iterable[Element[Any] | str]) -> list[Element[Any]]:
        keep_ids = {
            item.id if isinstance(item, Element) else item
            for item in keep
            if (item.id if isinstance(item, Element) else item) is not None
        }
        return [element for key, element in self._items.items() if key not in keep_ids]

