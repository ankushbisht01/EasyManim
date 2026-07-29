from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from ..element import Element
from ..registry import element
from ..scene import Scene


@element("array")
def array_element(
    scene: Scene, 
    values: Sequence[Any], 
    *, 
    indices: bool = False, 
    name: str | None = None,
    cell_size: float = 0.8,
    gap: float = 0.05
) -> Element[Any]:
    """Creates a 1D sequence of cells with optional indices."""
    cells = []
    parts = {}
    children = []
    
    for i, value in enumerate(values):
        square = scene.adapter.make_square(side_length=cell_size, fill_color=scene.theme.colors.surface, stroke_color=scene.theme.colors.text)
        
        val_text = scene.adapter.make_text(str(value), {"color": scene.theme.colors.text, "font_size": 32})
        if hasattr(val_text, "move_to") and hasattr(square, "get_center"):
            val_text.move_to(square.get_center())
        
        cell_group = scene.adapter.make_group([square, val_text])
        
        if indices:
            idx_text = scene.adapter.make_text(str(i), {"color": scene.theme.colors.muted, "font_size": 24})
            if hasattr(idx_text, "next_to") and hasattr(scene.manim, "DOWN"):
                idx_text.next_to(cell_group, scene.manim.DOWN, buff=0.15)
            if hasattr(cell_group, "add"):
                cell_group.add(idx_text)
            
        cells.append(cell_group)
        
    array_group = scene.adapter.make_group(cells)
    scene.adapter.arrange(array_group, direction="row", gap=gap)
    
    for i, cell in enumerate(cells):
        part_name = f"[{i}]"
        
        surface_mob = cell.submobjects[0] if hasattr(cell, "submobjects") and len(cell.submobjects) > 0 else cell
        text_mob = cell.submobjects[1] if hasattr(cell, "submobjects") and len(cell.submobjects) > 1 else None
        
        child_parts = {"surface": surface_mob}
        if text_mob is not None:
            child_parts["text"] = text_mob
            
        child = Element(raw=cell, kind="array.cell", name=str(i), parts=child_parts)
        parts[part_name] = child
        children.append(child)
        
    from .sequences import SequenceElement
    
    return SequenceElement(
        scene=scene,
        raw=array_group, 
        kind="array", 
        name=name,
        parts=parts,
        children=children,
        items=children,
        values=list(values),
        metadata={
            "length": len(values),
            "cell_size": cell_size,
            "gap": gap,
            "gap_vector": [cell_size + gap, 0, 0]
        }
    )

@element("nodes")
def nodes_element(
    scene: Scene,
    *labels: str,
    layout: str = "row",
    name: str | None = None
) -> Element[Any]:
    """Creates a collection of labeled node objects."""
    nodes_mobs = []
    parts = {}
    children = []
    
    for label in labels:
        shape = scene.adapter.make_rounded_rectangle(width=2.0, height=1.0, corner_radius=0.2, fill_color=scene.theme.colors.surface, stroke_color=scene.theme.colors.text)
        
        text = scene.adapter.make_text(label, {"color": scene.theme.colors.text, "font_size": 28})
        if hasattr(text, "move_to") and hasattr(shape, "get_center"):
            text.move_to(shape.get_center())
        
        node = scene.adapter.make_group([shape, text])
        nodes_mobs.append(node)
        
        child = Element(raw=node, kind="node", name=label, parts={"surface": shape})
        parts[label] = child
        children.append(child)
        
    group = scene.adapter.make_group(nodes_mobs)
    if layout == "row":
        scene.adapter.arrange(group, direction="row", gap=1.0)
    elif layout == "column":
        scene.adapter.arrange(group, direction="column", gap=0.8)
        
    from .sequences import SequenceElement
    
    return SequenceElement(
        scene=scene,
        raw=group,
        kind="nodes",
        name=name,
        parts=parts,
        children=children,
        items=children,
        values=list(labels)
    )

@element("flow")
def flow_element(
    scene: Scene,
    source: Element[Any],
    target: Element[Any],
    *,
    label: str | None = None,
    name: str | None = None
) -> Element[Any]:
    """Draws a directed arrow between two elements."""
    # M6: Link to edge boundaries instead of centers
    start_pt = getattr(source.raw, "get_edge_center", getattr(source.raw, "get_center", lambda: [0,0,0]))
    end_pt = getattr(target.raw, "get_edge_center", getattr(target.raw, "get_center", lambda: [0,0,0]))
    
    # We will assume get_center for both if get_edge_center requires arguments.
    # Manim's get_edge_center requires a direction. Let's compute direction vector and get the appropriate edges.
    import numpy as np
    c1 = np.array(getattr(source.raw, "get_center", lambda: [0,0,0])())
    c2 = np.array(getattr(target.raw, "get_center", lambda: [0,0,0])())
    d_vec = c2 - c1
    dist = np.linalg.norm(d_vec)
    d_norm = d_vec / dist if dist > 0 else np.array([0,0,0])
    
    s_edge = start_pt(d_norm) if hasattr(source.raw, "get_edge_center") else c1
    t_edge = end_pt(-d_norm) if hasattr(target.raw, "get_edge_center") else c2
    
    arrow = scene.adapter.make_arrow(
        start=s_edge,
        end=t_edge,
        buff=0.1,
        color=scene.theme.colors.text
    )
    
    mob = arrow
    parts = {"arrow": arrow}
    
    if label:
        lbl_text = scene.adapter.make_text(label, {"color": scene.theme.colors.text, "font_size": 24})
        if hasattr(lbl_text, "next_to") and hasattr(scene.manim, "UP"):
            lbl_text.next_to(arrow, scene.manim.UP, buff=0.1)
        mob = scene.adapter.make_group([arrow, lbl_text])
        parts["label"] = lbl_text
        
    return Element(
        raw=mob,
        kind="flow",
        name=name,
        parts=parts
    )

@element("pointer")
def pointer_element(
    scene: Scene,
    target: Element[Any],
    *,
    label: str | None = None,
    direction: Sequence[float] | None = None,
    name: str | None = None
) -> Element[Any]:
    """Creates a pointer (arrow) directed at an element, with an optional label."""
    import numpy as np
    if direction is None:
        direction = np.array([0, 1, 0]) # UP
    else:
        direction = np.array(direction)
        
    t_center = getattr(target.raw, "get_center", lambda: [0,0,0])()
    end_point = getattr(target.raw, "get_edge_center", lambda d: t_center)(direction)
    start_point = np.array(t_center) + direction * 1.5
    
    arrow = scene.adapter.make_arrow(
        start=start_point,
        end=end_point,
        buff=0.1,
        color=scene.theme.colors.accent
    )
    
    mob = arrow
    parts = {"arrow": arrow}
    
    if label:
        lbl_text = scene.adapter.make_text(label, {"color": scene.theme.colors.accent, "font_size": 28, "weight": "bold"})
        if hasattr(lbl_text, "next_to") and hasattr(arrow, "get_start"):
            lbl_text.next_to(arrow.get_start(), direction, buff=0.1)
        mob = scene.adapter.make_group([arrow, lbl_text])
        parts["label"] = lbl_text
        
    return Element(
        raw=mob,
        kind="pointer",
        name=name,
        parts=parts
    )

@element("tree")
def tree_element(
    scene: Scene,
    edges: Sequence[tuple[str, str]],
    *,
    name: str | None = None
) -> Element[Any]:
    """Draws a simple directed tree graph from a list of edges."""
    import networkx as nx
    G = nx.DiGraph()
    G.add_edges_from(edges)
    
    # Simple pos calculation
    pos = nx.spring_layout(G, seed=42)
    
    parts = {}
    mobs = []
    
    # Draw nodes
    for node in G.nodes():
        x, y = pos[node]
        circle = scene.adapter.make_circle(radius=0.4, fill_color=scene.theme.colors.surface, stroke_color=scene.theme.colors.accent)
        if hasattr(circle, "move_to"):
            import numpy as np
            circle.move_to(np.array([x * 3, y * 3, 0]))
        label = scene.adapter.make_text(str(node), {"color": scene.theme.colors.text, "font_size": 24})
        if hasattr(label, "move_to") and hasattr(circle, "get_center"):
            label.move_to(circle.get_center())
        node_mob = scene.adapter.make_group([circle, label])
        mobs.append(node_mob)
        child = Element(raw=node_mob, kind="tree.node", name=str(node), parts={"surface": circle})
        parts[f"node_{node}"] = child
        
    # Draw edges
    for u, v in G.edges():
        u_mob = parts[f"node_{u}"]
        v_mob = parts[f"node_{v}"]
        
        c1 = getattr(u_mob.raw, "get_center", lambda: [0,0,0])()
        c2 = getattr(v_mob.raw, "get_center", lambda: [0,0,0])()
        
        arrow = scene.adapter.make_arrow(start=c1, end=c2, buff=0.4, color=scene.theme.colors.muted)
        mobs.insert(0, arrow) # Put arrows behind nodes
        parts[f"edge_{u}_{v}"] = arrow
        
    group = scene.adapter.make_group(mobs)
    
    from .sequences import GraphElement
    graph_items = {str(node): parts[f"node_{node}"] for node in G.nodes()}
    graph_values = {str(node): str(node) for node in G.nodes()}
    
    return GraphElement(
        scene=scene,
        raw=group,
        kind="tree",
        name=name,
        parts=parts,
        items=graph_items,
        values=graph_values
    )
