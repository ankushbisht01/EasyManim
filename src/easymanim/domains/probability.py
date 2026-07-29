from __future__ import annotations

from typing import Any

import numpy as np

from ..element import Element
from ..registry import element
from ..scene import Scene


@element("venn_diagram")
def venn_diagram_element(
    scene: Scene,
    *sets: str,
    name: str | None = None
) -> Element[Any]:
    """Draws a 2 or 3 set Venn Diagram."""
    if len(sets) not in (2, 3):
        raise ValueError("Venn diagram currently supports exactly 2 or 3 sets.")
        
    mobs = []
    parts = {}
    
    if len(sets) == 2:
        c1 = scene.adapter.make_circle(radius=1.5, stroke_color=scene.theme.colors.accent, fill_color=scene.theme.colors.accent)
        if hasattr(c1, "shift") and hasattr(c1, "set_fill"):
            c1.set_fill(opacity=0.3).shift(np.array([-1.0, 0.0, 0.0]))
        c2 = scene.adapter.make_circle(radius=1.5, stroke_color=scene.theme.colors.danger, fill_color=scene.theme.colors.danger)
        if hasattr(c2, "shift") and hasattr(c2, "set_fill"):
            c2.set_fill(opacity=0.3).shift(np.array([1.0, 0.0, 0.0]))
        
        l1 = scene.adapter.make_text(sets[0], {"color": scene.theme.colors.text, "font_size": 32})
        if hasattr(l1, "move_to") and hasattr(c1, "get_center"):
            l1.move_to(c1.get_center() + np.array([-1.2, 0.0, 0.0]))
        
        l2 = scene.adapter.make_text(sets[1], {"color": scene.theme.colors.text, "font_size": 32})
        if hasattr(l2, "move_to") and hasattr(c2, "get_center"):
            l2.move_to(c2.get_center() + np.array([1.2, 0.0, 0.0]))
        
        parts[sets[0]] = scene.adapter.make_group([c1, l1])
        parts[sets[1]] = scene.adapter.make_group([c2, l2])
        mobs = [c1, c2, l1, l2]
        
    elif len(sets) == 3:
        c1 = scene.adapter.make_circle(radius=1.5, stroke_color=scene.theme.colors.accent, fill_color=scene.theme.colors.accent)
        if hasattr(c1, "shift") and hasattr(c1, "set_fill"):
            c1.set_fill(opacity=0.3).shift(np.array([-0.8, 0.5, 0.0]))
        c2 = scene.adapter.make_circle(radius=1.5, stroke_color=scene.theme.colors.danger, fill_color=scene.theme.colors.danger)
        if hasattr(c2, "shift") and hasattr(c2, "set_fill"):
            c2.set_fill(opacity=0.3).shift(np.array([0.8, 0.5, 0.0]))
        c3 = scene.adapter.make_circle(radius=1.5, stroke_color=scene.theme.colors.success, fill_color=scene.theme.colors.success)
        if hasattr(c3, "shift") and hasattr(c3, "set_fill"):
            c3.set_fill(opacity=0.3).shift(np.array([0.0, -0.8, 0.0]))
        
        l1 = scene.adapter.make_text(sets[0], {"color": scene.theme.colors.text, "font_size": 32})
        if hasattr(l1, "move_to") and hasattr(c1, "get_center"):
            l1.move_to(c1.get_center() + np.array([-1.2, 1.2, 0.0]))
        l2 = scene.adapter.make_text(sets[1], {"color": scene.theme.colors.text, "font_size": 32})
        if hasattr(l2, "move_to") and hasattr(c2, "get_center"):
            l2.move_to(c2.get_center() + np.array([1.2, 1.2, 0.0]))
        l3 = scene.adapter.make_text(sets[2], {"color": scene.theme.colors.text, "font_size": 32})
        if hasattr(l3, "move_to") and hasattr(c3, "get_center"):
            l3.move_to(c3.get_center() + np.array([0.0, -1.5, 0.0]))
        
        parts[sets[0]] = scene.adapter.make_group([c1, l1])
        parts[sets[1]] = scene.adapter.make_group([c2, l2])
        parts[sets[2]] = scene.adapter.make_group([c3, l3])
        mobs = [c1, c2, c3, l1, l2, l3]
        
    group = scene.adapter.make_group(mobs)
    
    return Element(
        raw=group,
        kind="venn_diagram",
        name=name,
        parts=parts
    )

@element("normal_distribution")
def normal_distribution_element(
    scene: Scene,
    mu: float = 0,
    sigma: float = 1,
    *,
    name: str | None = None
) -> Element[Any]:
    """Draws a normal distribution bell curve."""
    axes = scene.adapter.make_axes(
        x_range=[mu - 4*sigma, mu + 4*sigma, sigma],
        y_range=[0, 1 / (sigma * np.sqrt(2 * np.pi)) + 0.1, 0.1],
        axis_color=scene.theme.colors.text
    )
    
    def func(x):
        return (1 / (sigma * np.sqrt(2 * np.pi))) * np.exp(-0.5 * ((x - mu) / sigma)**2)
        
    curve, area = scene.adapter.plot_on_axes(axes, func, scene.theme.colors.accent, 0.3)
    
    group = scene.adapter.make_group([axes, area, curve])
    
    return Element(
        raw=group,
        kind="normal_distribution",
        name=name,
        parts={"axes": axes, "curve": curve, "area": area}
    )
