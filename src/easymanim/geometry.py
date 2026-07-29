"""Measurable-geometry checks over a built scene.

The dry-run adapter now measures text and boxes, which lets a whole family of
reviewer complaints — "the box does not bound its text", "text overflows",
"content runs off the frame" — become assertions that fail in ``easy check``
rather than defects a human has to notice in the final render.

Three checks, in order of how load-bearing they are:

* **overflow** — a container whose content is larger than the box drawn
  around it. Needs no coordinates, only the two measured sizes, so it is both
  the most reliable and the one that answers the most feedback. On by default.
* **out_of_frame** — an element whose bounding box crosses the frame edge.
  Needs a known centre, so it is best-effort: elements placed only relatively
  (``below=``/``beside=``) are skipped rather than guessed at.
* **collision** — two elements whose boxes overlap substantially. The most
  false-positive-prone (a label legitimately sits inside its panel), so it is
  opt-in and only ever compares elements that are not each other's kin.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .element import Element


@dataclass(frozen=True)
class LayoutIssue:
    kind: str  # "overflow" | "out_of_frame" | "collision"
    message: str
    elements: tuple[Element[Any], ...] = ()

    def __str__(self) -> str:
        return f"[{self.kind}] {self.message}"


def _bbox(element: Element[Any]) -> tuple[float, float, float, float] | None:
    """``(cx, cy, w, h)`` for an element, or ``None`` if it cannot be located.

    Containers record their own centre and box size in metadata (they were
    placed at a known coordinate), which is authoritative. Everything else
    falls back to a measured size plus the raw mobject's reported centre — and
    is skipped when either is unavailable, so we never invent a position.
    """
    md = element.metadata
    center = md.get("center")
    if "box_size" in md and isinstance(center, (tuple, list)) and len(center) >= 2:
        bw, bh = md["box_size"]
        return (float(center[0]), float(center[1]), float(bw), float(bh))

    w, h = element.size
    if w <= 0.0 and h <= 0.0:
        return None
    getter = getattr(element.raw, "get_center", None)
    if not callable(getter):
        return None
    try:
        c = getter()
        return (float(c[0]), float(c[1]), float(w), float(h))
    except (TypeError, IndexError, ValueError):
        return None


def _find_overflow(element: Element[Any], tol: float) -> LayoutIssue | None:
    md = element.metadata
    if "box_size" not in md or "content_size" not in md:
        return None
    bw, bh = md["box_size"]
    cw, ch = md["content_size"]
    if cw <= 0.0 and ch <= 0.0:
        return None
    if cw > bw + tol or ch > bh + tol:
        return LayoutIssue(
            "overflow",
            f"{element.label!r}: content {cw:.2f}×{ch:.2f} does not fit box {bw:.2f}×{bh:.2f}",
            (element,),
        )
    return None


def _find_out_of_frame(
    element: Element[Any], frame_w: float, frame_h: float, tol: float
) -> LayoutIssue | None:
    box = _bbox(element)
    if box is None:
        return None
    cx, cy, w, h = box
    hw, hh = frame_w / 2.0, frame_h / 2.0
    over_x = max(0.0, (cx + w / 2) - (hw + tol), (-hw - tol) - (cx - w / 2))
    over_y = max(0.0, (cy + h / 2) - (hh + tol), (-hh - tol) - (cy - h / 2))
    if over_x > 0.0 or over_y > 0.0:
        return LayoutIssue(
            "out_of_frame",
            f"{element.label!r} extends past the frame edge (by {max(over_x, over_y):.2f} units)",
            (element,),
        )
    return None


def _overlap_fraction(
    a: tuple[float, float, float, float], b: tuple[float, float, float, float]
) -> float:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    ox = min(ax + aw / 2, bx + bw / 2) - max(ax - aw / 2, bx - bw / 2)
    oy = min(ay + ah / 2, by + bh / 2) - max(ay - ah / 2, by - bh / 2)
    if ox <= 0.0 or oy <= 0.0:
        return 0.0
    smaller = min(aw * ah, bw * bh)
    return (ox * oy) / smaller if smaller > 0.0 else 0.0


def _is_kin(a: Element[Any], b: Element[Any]) -> bool:
    """True if one element contains the other (a label inside its panel).

    Kin overlap is expected, not a defect, so collision detection ignores it.
    """
    return (
        b in a.children
        or a in b.children
        or any(part is b for part in a.parts.values())
        or any(part is a for part in b.parts.values())
    )


def check_layout(
    scene: Any,
    *,
    overflow: bool = True,
    bounds: bool = False,
    collisions: bool = False,
    tol: float = 0.02,
    min_overlap: float = 0.35,
) -> list[LayoutIssue]:
    """Return every layout issue found on ``scene``'s current stage."""
    staged = list(scene._stage.all())
    issues: list[LayoutIssue] = []

    if overflow:
        for el in staged:
            issue = _find_overflow(el, tol)
            if issue is not None:
                issues.append(issue)

    if bounds:
        frame_w = scene.theme.canvas.frame_width
        frame_h = scene.theme.canvas.frame_height
        for el in staged:
            if el.metadata.get("no_fit"):  # planes/grids are meant to fill it
                continue
            issue = _find_out_of_frame(el, frame_w, frame_h, tol=0.05)
            if issue is not None:
                issues.append(issue)

    if collisions:
        boxed: list[tuple[Element[Any], tuple[float, float, float, float]]] = [
            (el, bb) for el in staged if (bb := _bbox(el)) is not None
        ]
        for i in range(len(boxed)):
            for j in range(i + 1, len(boxed)):
                (ea, ba), (eb, bb) = boxed[i], boxed[j]
                if _is_kin(ea, eb):
                    continue
                if _overlap_fraction(ba, bb) >= min_overlap:
                    issues.append(
                        LayoutIssue(
                            "collision",
                            f"{ea.label!r} and {eb.label!r} overlap",
                            (ea, eb),
                        )
                    )
    return issues
