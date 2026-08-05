"""Cinematic moves: named, one-call patterns explainer films reach for.

Each move composes existing verbs (dim, zoom, connect, pulse) into a single
author-level intent. They are registered through ``@action`` — the very same
plugin mechanism user extensions use — so they dispatch as
``self.spotlight(...)`` and appear in ``easy prompt`` automatically.
"""

from __future__ import annotations

from typing import Any

from .element import Element
from .registry import action
from .scene import Scene

#: Manim's default frame, with a margin. Callouts are kept inside it.
_FRAME_WIDTH = 14.22
_FRAME_HEIGHT = 8.0
_MARGIN = 0.35


def _clamp_to_frame(raw: Any) -> None:
    """Nudge a mobject back inside the frame if placement pushed it out."""
    try:
        center = raw.get_center()
        half_w, half_h = float(raw.width) / 2, float(raw.height) / 2
    except Exception:  # pragma: no cover - dry-run mobjects without geometry.
        return
    limit_x = _FRAME_WIDTH / 2 - _MARGIN - half_w
    limit_y = _FRAME_HEIGHT / 2 - _MARGIN - half_h
    x = min(max(float(center[0]), -limit_x), limit_x) if limit_x > 0 else 0.0
    y = min(max(float(center[1]), -limit_y), limit_y) if limit_y > 0 else 0.0
    if hasattr(raw, "move_to"):
        raw.move_to((x, y, 0))


@action("spotlight")
def spotlight_action(
    scene: Scene,
    *targets: Element[Any],
    amount: float = 0.75,
    zoom: bool = False,
    **opts: Any,
) -> Any:
    """Dim the world so only the targets stay lit; ``zoom=True`` also flies in.

    The theatre move: everything else recedes, the subject holds the light.
    Undo with ``reset`` on the dimmed elements and ``pull_back`` for the camera.
    """
    scene.dim_except(list(targets), amount=amount, **opts)
    if zoom:
        scene.zoom(*targets)
    return targets[0] if len(targets) == 1 else targets


@action("annotate")
def annotate_action(
    scene: Scene,
    target: Element[Any],
    text: str,
    *,
    side: str = "right",
    color: str = "accent",
    **opts: Any,
) -> Element[Any]:
    """A placed label plus an arrow onto the target — a callout in one call.

    ``side`` is ``"right"`` (default) or ``"below"``; the arrow finds the
    target's boundary itself, so the callout stays correct if the target moves.
    """
    note = scene.label(text, color=color)
    # Place first, then clamp, then animate: a callout on an element near the
    # frame edge would otherwise be drawn half off-screen, and the arrow would
    # be aimed at wherever it landed.
    scene.adapter.place(
        note.raw,
        below=target.raw if side == "below" else None,
        beside=target.raw if side != "below" else None,
        # `lg`, not `md`: a callout needs room for a readable arrow between it
        # and its subject, or the connector renders as a stubby tip.
        buff=scene.theme.spacing.lg,
    )
    _clamp_to_frame(note.raw)
    scene.show(note, **opts)
    link = scene.connect(note, target, color=color)
    scene.draw_on(link)
    return scene.group(note, link, name="annotation")


@action("ripple")
def ripple_action(
    scene: Scene,
    target: Element[Any],
    *,
    scale: float = 1.15,
    stagger: float = 0.12,
    color: str | None = None,
    run_time: float | None = None,
    duration: float | None = None,
    easing: str | None = None,
) -> Element[Any]:
    """Pulse a container's children one after another — motion that scans.

    On an ``array``, ``row``, or ``units`` group this reads as a wave passing
    through; on a childless element it degrades to a single pulse.
    """
    if scene._enqueue_or_run(
        "ripple",
        lambda: ripple_action(
            scene,
            target,
            scale=scale,
            stagger=stagger,
            color=color,
            run_time=run_time,
            duration=duration,
            easing=easing,
        ),
    ):
        return target
    children = list(target.children) or [target]
    resolved = scene.theme.colors.resolve(color) if color is not None else None
    options = scene._animation_options(
        "emphasize", run_time=run_time, duration=duration, easing=easing, stagger=stagger
    )
    animations = [
        scene.adapter.pulse_animation(child.raw, scale=scale, color=resolved, opts=options)
        for child in children
    ]
    scene.adapter.play(scene.manim, animations, options)
    scene._record("ripple", scene._snippet(target), options.run_time)
    return target
