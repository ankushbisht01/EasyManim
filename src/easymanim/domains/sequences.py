from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from ..element import Element
from ..scene import Scene


@dataclass
class StatefulElement(Element[Any]):
    scene: Scene = field(default=None, repr=False)

    def _resolve_index(self, ref: Any) -> Any:
        raise NotImplementedError
        
    def _get_item(self, key: Any) -> Element[Any]:
        return self.items[key]
        
    def _get_value(self, key: Any) -> Any:
        return self.values[key]
        
    def _set_value(self, key: Any, val: Any) -> None:
        self.values[key] = val
        
    def _swap_state(self, k1: Any, k2: Any) -> None:
        self.items[k1], self.items[k2] = self.items[k2], self.items[k1]
        self.values[k1], self.values[k2] = self.values[k2], self.values[k1]

    def value(self, index: Any) -> Any:
        return self._get_value(self._resolve_index(index))
        
    def compare(self, i: Any, j: Any) -> None:
        k1 = self._resolve_index(i)
        k2 = self._resolve_index(j)
        self.scene.emphasize(self._get_item(k1), self._get_item(k2), color="accent")
        
    def swap(self, i: Any, j: Any) -> None:
        k1 = self._resolve_index(i)
        k2 = self._resolve_index(j)
        if k1 == k2:
            return
        self.scene.swap_slots(self._get_item(k1), self._get_item(k2))
        self._swap_state(k1, k2)
        
    def set(self, i: Any, v: Any) -> None:
        k = self._resolve_index(i)
        self._set_value(k, v)
        target = self._get_item(k)
        
        text_part = target.parts.get("text", target.raw)
        if text_part is target.raw:
            self.scene.relabel(target, str(v))
        else:
            from ..element import Element
            part_elem = Element(raw=text_part, kind="part")
            self.scene.relabel(part_elem, str(v))
            target.parts["text"] = part_elem.raw
        
    def mark(self, i: Any, color: str = "success") -> None:
        k = self._resolve_index(i)
        target = self._get_item(k)
        surface = target.parts.get("surface", target)
        self.scene.emphasize(surface, color=color)
        
    def pointer(self, i: Any, label: str = "i", direction: str = "UP") -> Element[Any]:
        k = self._resolve_index(i)
        d_vec = np.array([0, 1, 0]) if direction == "UP" else np.array([0, -1, 0])
        from .ada import pointer_element
        ptr = pointer_element(self.scene, self._get_item(k), label=label, direction=d_vec)
        ptr.metadata["pointer_label"] = label
        ptr.metadata["pointer_direction"] = direction
        self.scene.show(ptr)
        return ptr
        
    def move_pointer(self, ptr: Element[Any], to: Any) -> None:
        k = self._resolve_index(to)
        label = ptr.metadata.get("pointer_label", "i")
        direction = ptr.metadata.get("pointer_direction", "UP")
        d_vec = np.array([0, 1, 0]) if direction == "UP" else np.array([0, -1, 0])
        from .ada import pointer_element
        new_ptr = pointer_element(self.scene, self._get_item(k), label=label, direction=d_vec)
        new_ptr.metadata["pointer_label"] = label
        new_ptr.metadata["pointer_direction"] = direction
        self.scene.morph(ptr, new_ptr)


@dataclass
class SequenceElement(StatefulElement):
    items: list[Element[Any]] = field(default_factory=list)
    values: list[Any] = field(default_factory=list)

    def _resolve_index(self, ref: int | str | Element[Any]) -> int:
        if isinstance(ref, int):
            if ref < 0:
                ref += len(self.items)
            if 0 <= ref < len(self.items):
                return ref
            raise IndexError("Sequence index out of range")
            
        if isinstance(ref, str):
            for i, item in enumerate(self.items):
                if item.name == ref:
                    return i
            raise ValueError(f"Not found: {ref}")
            
        if isinstance(ref, Element):
            for i, item in enumerate(self.items):
                if item is ref or item.id == ref.id:
                    return i
            raise ValueError("Element not found in sequence")
            
        raise TypeError(f"Invalid index type: {type(ref)}")

    def __len__(self) -> int:
        return len(self.items)

    def __getitem__(self, index: int | str) -> Element[Any]:
        return self.items[self._resolve_index(index)]

    def insert(self, i: int, v: Any) -> None:
        if i < 0:
            i += len(self.items)
        if i > len(self.items):
            i = len(self.items)
            
        gap_vec = np.array(self.metadata.get("gap_vector", [1, 0, 0]))
        
        if i < len(self.items):
            to_shift = self.items[i:]
            self.scene.open_gap(to_shift, gap_vec)
            
        from .ada import array_element
        temp_arr = array_element(
            self.scene, 
            [v], 
            cell_size=self.metadata.get("cell_size", 0.8), 
            gap=self.metadata.get("gap", 0.05)
        )
        new_cell = temp_arr.items[0]
        
        if i == len(self.items):
            if len(self.items) > 0:
                self.scene.adapter.place(new_cell.raw, beside=self.items[-1].raw, buff=self.metadata.get("gap", 0.05))
        else:
            c_old = getattr(self.items[i].raw, "get_center", lambda: [0,0,0])()
            target_pos = np.array(c_old) - gap_vec
            if hasattr(new_cell.raw, "move_to"):
                new_cell.raw.move_to(target_pos)
                
        self.scene.show(new_cell, transition="create")
        
        self.items.insert(i, new_cell)
        self.values.insert(i, v)
        
    def delete(self, i: int | str | Element[Any]) -> None:
        idx = self._resolve_index(i)
        target = self.items[idx]
        self.scene.hide(target)
        
        gap_vec = np.array(self.metadata.get("gap_vector", [1, 0, 0]))
        if idx < len(self.items) - 1:
            to_shift = self.items[idx+1:]
            self.scene.open_gap(to_shift, -gap_vec)
            
        self.items.pop(idx)
        self.values.pop(idx)


@dataclass
class GridElement(StatefulElement):
    items: dict[tuple[int, int], Element[Any]] = field(default_factory=dict)
    values: dict[tuple[int, int], Any] = field(default_factory=dict)
    
    def _resolve_index(self, ref: tuple[int, int] | str | Element[Any]) -> tuple[int, int]:
        if isinstance(ref, tuple) and len(ref) == 2:
            if ref in self.items:
                return ref
            raise IndexError("Grid index out of range")
        
        if isinstance(ref, str):
            for k, item in self.items.items():
                if item.name == ref:
                    return k
            raise ValueError(f"Not found: {ref}")
            
        if isinstance(ref, Element):
            for k, item in self.items.items():
                if item is ref or item.id == ref.id:
                    return k
            raise ValueError("Element not found in grid")
            
        raise TypeError(f"Invalid index type: {type(ref)}")


def _raw_center(raw: Any) -> list[float]:
    fn = getattr(raw, "get_center", None)
    return list(fn()) if callable(fn) else [0.0, 0.0, 0.0]


def _raw_move(raw: Any, point: list[float]) -> None:
    if hasattr(raw, "move_to"):
        raw.move_to([point[0], point[1], point[2] if len(point) > 2 else 0.0])


def _single_cell(scene: Scene, value: Any, metadata: dict[str, Any]) -> Element[Any]:
    """Build one array-style cell, reusing the array factory's styling."""
    from .ada import array_element
    temp = array_element(scene, [value],
                         cell_size=metadata.get("cell_size", 0.7),
                         gap=metadata.get("gap", 0.12))
    return temp.items[0]


class StackElement(SequenceElement):
    """A LIFO stack drawn as a vertical column (item 0 at the bottom)."""

    def push(self, value: Any) -> Element[Any]:
        cell = _single_cell(self.scene, value, self.metadata)
        step = self.metadata.get("cell_size", 0.7) + self.metadata.get("gap", 0.12)
        if self.items:
            top = _raw_center(self.items[-1].raw)
            _raw_move(cell.raw, [top[0], top[1] + step, top[2]])
        else:
            _raw_move(cell.raw, list(self.metadata.get("base_pos", [0.0, -2.5, 0.0])))
        self.scene.show(cell, transition="grow")
        self.items.append(cell)
        self.values.append(value)
        return cell

    def pop(self) -> Any:
        if not self.items:
            return None
        cell = self.items.pop()
        value = self.values.pop()
        self.scene.hide(cell)
        return value

    def peek(self) -> Any:
        if not self.items:
            return None
        self.scene.emphasize(self.items[-1], color="accent")
        return self.values[-1]

    def is_empty(self) -> bool:
        return not self.items


class QueueElement(SequenceElement):
    """A FIFO queue drawn as a horizontal row (front on the left)."""

    def enqueue(self, value: Any) -> None:
        self.insert(len(self.items), value)   # add at the back

    def dequeue(self) -> Any:
        if not self.items:
            return None
        value = self.values[0]
        self.delete(0)                         # remove from the front
        return value

    def front(self) -> Any:
        if not self.items:
            return None
        self.scene.emphasize(self.items[0], color="accent")
        return self.values[0]

    def back(self) -> Any:
        if not self.items:
            return None
        self.scene.emphasize(self.items[-1], color="accent")
        return self.values[-1]

    def is_empty(self) -> bool:
        return not self.items


@dataclass
class GraphElement(StatefulElement):
    items: dict[str, Element[Any]] = field(default_factory=dict)
    values: dict[str, Any] = field(default_factory=dict)
    
    def _resolve_index(self, ref: str | Element[Any]) -> str:
        if isinstance(ref, str):
            if ref in self.items:
                return ref
            # also fallback to element name
            for k, item in self.items.items():
                if item.name == ref:
                    return k
            raise KeyError(f"Graph node not found: {ref}")
            
        if isinstance(ref, Element):
            for k, item in self.items.items():
                if item is ref or item.id == ref.id:
                    return k
            raise ValueError("Element not found in graph")
            
        raise TypeError(f"Invalid index type: {type(ref)}")

