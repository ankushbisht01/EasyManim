from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from ..element import Element
from ..registry import element
from ..scene import Scene


@element("matrix")
def matrix_element(
    scene: Scene, matrix: Sequence[Sequence[Any]], *, name: str | None = None
) -> Element[Any]:
    """Draws a 2D Matrix."""
    # We will use the adapter's matrix
    m_matrix = scene.adapter.make_matrix(
        matrix=list(list(r) for r in matrix), text_color=scene.theme.colors.text
    )

    parts = {}
    if hasattr(m_matrix, "get_entries"):
        for r, row in enumerate(matrix):
            for c, _ in enumerate(row):
                # Manim stores entries flattened in a VGroup
                entry = m_matrix.get_entries()[r * len(row) + c]
                parts[f"[{r}][{c}]"] = entry

    if hasattr(m_matrix, "get_brackets"):
        parts["brackets"] = m_matrix.get_brackets()

    from .sequences import GridElement

    grid_items = {}
    grid_values = {}

    if hasattr(m_matrix, "get_entries"):
        for r, row in enumerate(matrix):
            for c, val in enumerate(row):
                entry = m_matrix.get_entries()[r * len(row) + c]
                child = Element(
                    raw=entry, kind="matrix.cell", name=f"[{r}][{c}]", parts={"text": entry}
                )
                grid_items[(r, c)] = child
                grid_values[(r, c)] = val
    else:
        for r, row in enumerate(matrix):
            for c, val in enumerate(row):
                entry = scene.adapter.make_text(str(val), {"color": scene.theme.colors.text})
                child = Element(
                    raw=entry, kind="matrix.cell", name=f"[{r}][{c}]", parts={"text": entry}
                )
                grid_items[(r, c)] = child
                grid_values[(r, c)] = val

    return GridElement(
        scene=scene,
        raw=m_matrix,
        kind="matrix",
        name=name,
        parts=parts,
        items=grid_items,
        values=grid_values,
    )


@element("vector")
def vector_element(
    scene: Scene,
    direction: Sequence[float],
    *,
    label: str | None = None,
    color: str | None = None,
    name: str | None = None,
) -> Element[Any]:
    """Draws a vector arrow."""
    vec_color = scene.theme.colors.resolve(color) if color else scene.theme.colors.accent
    arrow = scene.adapter.make_vector(list(direction), color=vec_color)

    mob = arrow
    parts = {"arrow": arrow}

    if label:
        lbl_text = scene.adapter.make_text(label, {"color": vec_color, "font_size": 32})
        if hasattr(lbl_text, "next_to") and hasattr(arrow, "get_end"):
            lbl_text.next_to(arrow.get_end(), direction, buff=0.1)
        mob = scene.adapter.make_group([arrow, lbl_text])
        parts["label"] = lbl_text

    return Element(
        raw=mob,
        kind="vector",
        name=name,
        parts=parts,
        metadata={"direction": [float(direction[0]), float(direction[1]), 0.0], "color": vec_color},
    )


@element("vector_plane")
def vector_plane_element(
    scene: Scene,
    *,
    x_range: Sequence[float] = (-5, 5, 1),
    y_range: Sequence[float] = (-5, 5, 1),
    name: str | None = None,
) -> Element[Any]:
    """Draws a 2D coordinate plane."""
    plane = scene.adapter.make_number_plane(
        x_range=list(x_range),
        y_range=list(y_range),
        line_color=scene.theme.colors.muted,
        axis_color=scene.theme.colors.text,
    )

    return Element(raw=plane, kind="vector_plane", name=name)
