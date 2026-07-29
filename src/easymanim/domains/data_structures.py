"""Data structures domain module for EasyManim."""

from typing import Any

from ..element import Element
from ..registry import element
from ..scene import Scene
from .sequences import GridElement, QueueElement, StackElement


@element("stack")
def stack_element(
    scene: Scene,
    values: Any = (),
    *,
    name: str | None = None,
    cell_size: float = 0.7,
    gap: float = 0.12,
    base_pos: tuple[float, float, float] = (0.0, -2.5, 0.0),
) -> StackElement:
    """A LIFO stack (vertical column). Verbs: push / pop / peek / is_empty."""
    from .ada import array_element

    values = list(values)
    step = cell_size + gap
    items = []
    for i, v in enumerate(values):
        cell = array_element(scene, [v], cell_size=cell_size, gap=gap).items[0]
        if hasattr(cell.raw, "move_to"):
            cell.raw.move_to([base_pos[0], base_pos[1] + i * step, base_pos[2]])
        items.append(cell)

    group = scene.adapter.make_group([c.raw for c in items])
    return StackElement(
        scene=scene,
        raw=group,
        kind="stack",
        name=name,
        items=items,
        values=list(values),
        metadata={
            "cell_size": cell_size,
            "gap": gap,
            "base_pos": list(base_pos),
            "gap_vector": [0, step, 0],
        },
    )


@element("queue")
def queue_element(
    scene: Scene,
    values: Any = (),
    *,
    name: str | None = None,
    cell_size: float = 0.7,
    gap: float = 0.1,
) -> QueueElement:
    """A FIFO queue (horizontal row). Verbs: enqueue / dequeue / front / back."""
    from .ada import array_element

    arr = array_element(scene, list(values), cell_size=cell_size, gap=gap, name=name)
    return QueueElement(
        scene=scene,
        raw=arr.raw,
        kind="queue",
        name=name,
        parts=arr.parts,
        items=arr.items,
        values=arr.values,
        metadata=arr.metadata,
    )


class TriangleElement(GridElement):
    """An element representing a triangle (staggered grid) of text elements."""

    def cell(self, r: int, i: int) -> Element[Any]:
        """Get a specific cell element at row r, index i."""
        return self.part(f"({r},{i})")

    def row(self, r: int) -> Element[Any]:
        """Get an entire row element."""
        return self.part(f"row_{r}")


@element("triangle")
def triangle_element(
    scene: Scene,
    data: list[list[Any]],
    *,
    name: str | None = None,
    color: str = "text",
    cell_buff: float = 0.5,
    row_buff: float = 0.5,
) -> TriangleElement:
    """Renders a triangle of text elements (e.g., Pascal's Triangle)."""
    resolved_color = scene.theme.colors.resolve(color)

    parts = {}
    row_mobs = []

    # We will build it manually using adapter's group, text, and place/arrange
    for r, row_data in enumerate(data):
        cell_mobs = []
        for i, val in enumerate(row_data):
            # Create a text mobject for the value
            # Actually, to make it robust we could use text or math. Let's use text.
            cell_raw = scene.adapter.make_text(str(val), style={"color": resolved_color})
            cell_mobs.append(cell_raw)
            parts[f"({r},{i})"] = cell_raw

        row_raw = scene.adapter.make_group(cell_mobs)
        scene.adapter.arrange(row_raw, direction="row", gap=cell_buff)
        row_mobs.append(row_raw)
        parts[f"row_{r}"] = row_raw

    # Now arrange the rows vertically
    triangle_raw = scene.adapter.make_group(row_mobs)
    scene.adapter.arrange(triangle_raw, direction="column", gap=row_buff)
    grid_items = {}
    grid_values = {}
    for r, row_data in enumerate(data):
        for i, val in enumerate(row_data):
            # The part text is under parts[f"({r},{i})"]
            entry = parts[f"({r},{i})"]
            child = Element(
                raw=entry, kind="triangle.cell", name=f"({r},{i})", parts={"text": entry}
            )
            grid_items[(r, i)] = child
            grid_values[(r, i)] = val

    return TriangleElement(
        scene=scene,
        raw=triangle_raw,
        kind="triangle",
        name=name,
        parts=parts,
        items=grid_items,
        values=grid_values,
    )
