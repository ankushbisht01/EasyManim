"""The universal fallback noun: any "things and relationships" picture.

EasyManim cannot ship an element for every domain, and growing the verb list
forever would just rebuild Manim. The way out: most unseen domains — physics
forces, chemical reactions, ML pipelines, OS schedulers, food webs — reduce
to *labelled nodes plus edges*. ``diagram`` renders that shape with automatic
layout, so a brand-new domain costs zero new code, and an LLM can describe it
as plain data (the thing LLMs are best at emitting).

Layout is measured, never assumed. Every box is sized from its own rendered
text, every gap is computed from the neighbouring boxes' real widths, and the
finished diagram is fitted to the frame. A caller supplying long labels gets
a smaller, still-legible diagram rather than text spilling out of its box —
the failure mode a fixed node size guarantees.

Every node stays addressable (``d["cache"]``) and is a child (so ``ripple``
sweeps it), which means the whole verb grammar applies unchanged.
"""

from __future__ import annotations

import difflib
import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from .element import Element
from .errors import EasyManimError
from .registry import element
from .scene import Scene

_LAYOUTS = ("auto", "flow", "grid", "tree", "circle", "spring", "row")

#: Manim's default frame. Diagrams are fitted inside this with a margin, so a
#: dense graph shrinks instead of running off the edge.
_FRAME_WIDTH = 14.22
_FRAME_HEIGHT = 8.0

#: What a diagram is allowed to occupy. Deliberately short of the full frame:
#: nearly every explainer puts a title above the diagram and often a caption
#: below, and a drawing that claims the whole frame collides with both. A
#: slightly smaller diagram is a far better default than an overlapping one.
_FIT_WIDTH = 13.0
_FIT_HEIGHT = 5.9


@dataclass
class _Node:
    """One laid-out node: its measured box and its final centre."""

    key: Any
    label: str
    text_raw: Any
    width: float
    height: float
    x: float = 0.0
    y: float = 0.0


def _measure(raw: Any) -> tuple[float, float]:
    """``(width, height)`` of a raw mobject, tolerant of adapters that estimate."""
    return float(getattr(raw, "width", 0.0) or 0.0), float(getattr(raw, "height", 0.0) or 0.0)


def _build_nodes(
    scene: Scene,
    entries: Sequence[tuple[Any, Any]],
    *,
    font_size: float,
    pad_x: float,
    pad_y: float,
    min_width: float,
    min_height: float,
    max_width: float,
) -> list[_Node]:
    """Create each label and size its box to the text it actually contains."""
    nodes: list[_Node] = []
    for key, label in entries:
        text = scene.adapter.make_text(
            str(label), {"color": scene.theme.colors.text, "font_size": font_size}
        )
        text_w, text_h = _measure(text)
        # A very long label shrinks to the widest box we allow, rather than
        # forcing every other node wide or spilling past its own border.
        budget = max_width - 2 * pad_x
        if text_w > budget > 0:
            scale = budget / text_w
            if hasattr(text, "scale"):
                text.scale(scale)
            text_w, text_h = text_w * scale, text_h * scale
        nodes.append(
            _Node(
                key=key,
                label=str(label),
                text_raw=text,
                width=max(min_width, text_w + 2 * pad_x),
                height=max(min_height, text_h + 2 * pad_y),
            )
        )
    return nodes


def _place_rows(
    rows: list[list[_Node]], *, gap: float, vgap: float, snake: bool = False
) -> None:
    """Stack rows top to bottom, centred — or edge-aligned when snaking.

    A snaked row is laid out in reverse, so aligning it to the *opposite* edge
    puts its first node directly beneath the previous row's last node. Centring
    it instead (the obvious implementation) leaves the wrap arrow crossing the
    whole drawing diagonally.
    """
    heights = [max(node.height for node in row) for row in rows]
    widths = [sum(node.width for node in row) + gap * (len(row) - 1) for row in rows]
    span = max(widths) if widths else 0.0
    total_height = sum(heights) + vgap * (len(rows) - 1)
    y = total_height / 2
    for index, (row, row_height, row_width) in enumerate(
        zip(rows, heights, widths, strict=True)
    ):
        y -= row_height / 2
        if not snake:
            x = -row_width / 2
        elif index % 2 == 0:
            x = -span / 2
        else:
            x = span / 2 - row_width
        for node in row:
            node.x = x + node.width / 2
            node.y = y
            x += node.width + gap
        y -= row_height / 2 + vgap


def _chain_order(graph: Any) -> list[Any] | None:
    """Node order if the graph is one simple chain, else ``None``.

    A chain is the commonest shape an explainer draws — a pipeline, a
    cascade, a reaction — and it deserves reading order rather than the
    arbitrary placement a generic graph layout would give it.
    """
    import networkx as nx

    undirected = graph.to_undirected()
    if graph.number_of_nodes() < 2 or not nx.is_connected(undirected):
        return None
    # A pipeline is a *directed* path: one way in, one way out. Testing the
    # undirected shape instead would call `root -> a, root -> b` a chain and
    # lay it out in a row, with its two arrows pointing away from each other.
    if any(graph.in_degree(key) > 1 or graph.out_degree(key) > 1 for key in graph.nodes):
        return None
    starts = [key for key in graph.nodes if graph.in_degree(key) == 0]
    ends = [key for key in graph.nodes if graph.out_degree(key) == 0]
    if len(starts) != 1 or len(ends) != 1:
        return None
    order = list(nx.shortest_path(graph, starts[0], ends[0]))
    return order if len(order) == graph.number_of_nodes() else None


#: Below this scale factor a single row is too small to read, and wrapping
#: onto a second row beats shrinking further.
_MIN_READABLE_SCALE = 0.62


def _layout_flow(nodes: list[_Node], order: list[Any], *, gap: float, vgap: float) -> None:
    """Reading order: one row when it stays legible, otherwise a snake.

    A single row keeps every arrow short and horizontal, so it is preferred
    even when the row must shrink to fit. Only when shrinking would make the
    text unreadable do we wrap — alternating direction, so the node after a
    row's end sits directly *below* it rather than back across the diagram.
    """
    by_key = {node.key: node for node in nodes}
    sequence = [by_key[key] for key in order]
    single_width = sum(node.width for node in sequence) + gap * (len(sequence) - 1)

    if single_width <= _FIT_WIDTH or _FIT_WIDTH / single_width >= _MIN_READABLE_SCALE:
        _place_rows([sequence], gap=gap, vgap=vgap)
        return

    rows: list[list[_Node]] = [[]]
    width = 0.0
    for node in sequence:
        addition = node.width if not rows[-1] else node.width + gap
        if rows[-1] and width + addition > _FIT_WIDTH:
            rows.append([])
            width = node.width
        else:
            width += addition
        rows[-1].append(node)
    for index in range(1, len(rows), 2):  # snake: every other row reverses
        rows[index].reverse()
    _place_rows(rows, gap=gap, vgap=vgap, snake=True)


def _layout_grid(nodes: list[_Node], *, gap: float, vgap: float) -> None:
    columns = max(1, math.ceil(math.sqrt(len(nodes))))
    rows = [nodes[i : i + columns] for i in range(0, len(nodes), columns)]
    _place_rows(rows, gap=gap, vgap=vgap)


def _layout_tree(nodes: list[_Node], graph: Any, *, gap: float, vgap: float) -> None:
    import networkx as nx

    by_key = {node.key: node for node in nodes}
    roots = [key for key in graph.nodes if graph.in_degree(key) == 0] or [nodes[0].key]
    layers = [list(layer) for layer in nx.bfs_layers(graph.to_undirected(), roots[0])]
    seen = {key for layer in layers for key in layer}
    leftover = [node.key for node in nodes if node.key not in seen]
    if leftover:  # disconnected pieces settle on a final row
        layers.append(leftover)
    _place_rows([[by_key[key] for key in layer] for layer in layers], gap=gap, vgap=vgap)


def _layout_geometric(nodes: list[_Node], graph: Any, layout: str, *, gap: float) -> None:
    """Circle or spring placement, expanded until no two boxes overlap."""
    import networkx as nx

    raw = (
        nx.circular_layout(graph)
        if layout == "circle"
        # Seeded so a diagram lands identically across runs.
        else nx.spring_layout(graph, seed=7)
    )
    by_key = {node.key: node for node in nodes}
    for key, point in raw.items():
        by_key[key].x, by_key[key].y = float(point[0]), float(point[1])

    # Normalised coordinates say nothing about box sizes, so grow the whole
    # arrangement until the tightest pair clears each other.
    scale = 1.0
    for a in nodes:
        for b in nodes:
            if a is b:
                continue
            dx, dy = abs(a.x - b.x), abs(a.y - b.y)
            need_x = (a.width + b.width) / 2 + gap
            need_y = (a.height + b.height) / 2 + gap * 0.6
            if dx > 1e-6 and dy > 1e-6:
                scale = max(scale, min(need_x / dx, need_y / dy))
            elif dx > 1e-6:
                scale = max(scale, need_x / dx)
            elif dy > 1e-6:
                scale = max(scale, need_y / dy)
    for node in nodes:
        node.x *= scale
        node.y *= scale


def _resolve_layout(layout: str, graph: Any, chain: list[Any] | None) -> str:
    if layout != "auto":
        return layout
    import networkx as nx

    if graph.number_of_edges() == 0:
        return "grid"
    if chain is not None:
        return "flow"  # a pipeline reads left-to-right, not top-to-bottom
    if nx.is_tree(graph.to_undirected()):
        return "tree"
    return "spring"


@element("diagram")
def diagram_element(
    scene: Scene,
    nodes: Sequence[Any] | Mapping[Any, Any],
    edges: Sequence[Sequence[Any]] = (),
    *,
    layout: str = "auto",
    font_size: float = 28.0,
    min_width: float = 1.4,
    max_width: float = 3.6,
    gap: float = 0.55,
    name: str | None = None,
) -> Element[Any]:
    """Labelled nodes plus edges, laid out automatically — model any domain as data.

    ``nodes``: labels, ``(key, label)`` pairs, or a ``{key: label}`` mapping.
    ``edges``: ``(a, b)`` or ``(a, b, "label")``. ``layout``: auto, flow,
    grid, tree, circle, spring, or row — ``auto`` reads the graph's shape
    (chains flow in reading order, trees branch downward).

    Boxes are sized from their own text and the finished diagram is fitted to
    the frame, so long labels shrink the drawing instead of overflowing it.
    Nodes are addressable by key and are children, so highlight, annotate,
    and ripple all work on the pieces.
    """
    import networkx as nx

    if layout not in _LAYOUTS:
        raise EasyManimError(
            f"Unknown diagram layout: {layout!r}",
            did_you_mean=difflib.get_close_matches(layout, _LAYOUTS, n=2),
            hint=f"Layouts: {', '.join(_LAYOUTS)}.",
        )
    if isinstance(nodes, Mapping):
        entries = list(nodes.items())
    else:
        entries = [(node, node) if isinstance(node, str) else (node[0], node[1]) for node in nodes]
    if not entries:
        raise EasyManimError("A diagram needs at least one node.")

    graph: Any = nx.DiGraph()
    graph.add_nodes_from(key for key, _ in entries)
    for edge in edges:
        graph.add_edge(edge[0], edge[1])

    pad_x, pad_y = 0.34, 0.26
    built = _build_nodes(
        scene,
        entries,
        font_size=font_size,
        pad_x=pad_x,
        pad_y=pad_y,
        min_width=min_width,
        min_height=0.72,
        max_width=max_width,
    )

    # Edge captions sit in the gap between two nodes, so the gap has to be
    # wide enough to hold the widest of them — otherwise "engulfed" is drawn
    # straight over the boxes it is meant to sit between.
    edge_labels = [
        scene.adapter.make_text(
            str(edge[2]), {"color": scene.theme.colors.muted, "font_size": font_size * 0.72}
        )
        for edge in edges
        if len(edge) > 2 and edge[2]
    ]
    if edge_labels:
        gap = max(gap, max(_measure(label)[0] for label in edge_labels) + 0.42)

    chain = _chain_order(graph)
    resolved = _resolve_layout(layout, graph, chain)
    vgap = gap * 1.3
    if resolved == "flow":
        _layout_flow(built, chain or [node.key for node in built], gap=gap, vgap=vgap)
    elif resolved == "row":
        _place_rows([built], gap=gap, vgap=vgap)
    elif resolved == "grid":
        _layout_grid(built, gap=gap, vgap=vgap)
    elif resolved == "tree":
        _layout_tree(built, graph, gap=gap, vgap=vgap)
    else:
        _layout_geometric(built, graph, resolved, gap=gap)

    node_elements: dict[Any, Element[Any]] = {}
    for node in built:
        box = scene.adapter.make_rounded_rectangle(
            width=node.width,
            height=node.height,
            corner_radius=0.14,
            fill_color=scene.theme.colors.surface,
            stroke_color=scene.theme.colors.accent,
        )
        box.move_to((node.x, node.y, 0))
        if hasattr(node.text_raw, "move_to"):
            node.text_raw.move_to((node.x, node.y, 0))
        raw = scene.adapter.make_group([box, node.text_raw])
        node_elements[node.key] = Element(
            raw=raw,
            kind="diagram.node",
            name=str(node.key),
            parts={"box": box, "label": node.text_raw},
            metadata={"center": (node.x, node.y), "box_size": (node.width, node.height)},
        )

    edge_raws: list[Any] = []
    parts: dict[str, Any] = {}
    for edge in edges:
        a, b = edge[0], edge[1]
        if a not in node_elements or b not in node_elements:
            raise EasyManimError(
                f"Edge references an unknown node: {(a, b)!r}",
                hint="Every edge endpoint must be one of the node keys.",
            )
        connector = scene.adapter.make_connector(
            node_elements[a].raw,
            node_elements[b].raw,
            color=scene.theme.colors.muted,
        )
        parts[f"{a}->{b}"] = connector
        edge_raws.append(connector)
        if len(edge) > 2 and edge[2]:
            caption = scene.adapter.make_text(
                str(edge[2]), {"color": scene.theme.colors.muted, "font_size": font_size * 0.72}
            )
            node_a = next(n for n in built if n.key == a)
            node_b = next(n for n in built if n.key == b)
            mid_x, mid_y = (node_a.x + node_b.x) / 2, (node_a.y + node_b.y) / 2
            caption_w, caption_h = _measure(caption)
            # Clear the arrow's spine: a horizontal hop puts the caption above
            # the line (the gap was widened to hold it), a vertical hop puts it
            # beside the line, clear of both boxes.
            if abs(node_a.x - node_b.x) >= abs(node_a.y - node_b.y):
                mid_y += max(node_a.height, node_b.height) / 2 + caption_h / 2 + 0.1
            else:
                mid_x += max(node_a.width, node_b.width) / 2 - caption_w / 2 - 0.1
            if hasattr(caption, "move_to"):
                caption.move_to((mid_x, mid_y, 0))
            parts[f"{a}->{b}:label"] = caption
            edge_raws.append(caption)

    parts.update({str(key): node.raw for key, node in node_elements.items()})
    # Edges first so nodes draw on top of their connectors.
    group = scene.adapter.make_group(edge_raws + [node.raw for node in node_elements.values()])
    scene.adapter.fit_to_frame(group, _FIT_WIDTH, _FIT_HEIGHT, pad=0.0)
    return Element(
        raw=group,
        kind="diagram",
        name=name,
        parts=parts,
        children=list(node_elements.values()),
    )
