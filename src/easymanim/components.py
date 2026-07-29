"""Algorithmic elements and actions for EasyManim."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from .element import Element
from .registry import action, element
from .scene import Scene

#: Used when a snippet is too short for Pygments to identify. EasyManim is a
#: Python-first teaching framework, so Python is the least surprising guess.
DEFAULT_CODE_LANGUAGE = "python"


def _resolve_language(source: str, language: str | None) -> str:
    """Settle on a lexer name for ``source``.

    Passing ``language=None`` straight through to Manim looks like it works:
    Manim calls Pygments' ``guess_lexer``, which for anything shorter than a
    few lines returns the null "Text only" lexer and renders the snippet
    entirely unhighlighted — silently, with no error. Guess first, and fall
    back to a real language when the guess admits it has no idea.
    """
    if language:
        return language
    try:
        from pygments.lexers import guess_lexer

        guessed = guess_lexer(source)
        aliases = getattr(guessed, "aliases", None) or []
        if aliases and aliases[0] != "text":
            return str(aliases[0])
    except Exception:  # pragma: no cover - pygments missing or unhappy
        pass
    return DEFAULT_CODE_LANGUAGE


@element("code")
def code_element(
    scene: Scene,
    source: str,
    *,
    language: str | None = None,
    name: str | None = None,
    scale: float = 0.6,
    **style: Any,
) -> Element[Any]:
    """Renders formatted source code."""
    import textwrap

    clean_source = textwrap.dedent(source).strip()
    language = _resolve_language(clean_source, language)

    code_mob = scene.adapter.make_code(source=clean_source, language=language, style=style)

    if hasattr(code_mob, "scale"):
        code_mob.scale(scale)

    parts = {}
    children = []

    if hasattr(code_mob, "code") and hasattr(code_mob.code, "submobjects"):
        for i, line in enumerate(code_mob.code.submobjects):
            line_idx = str(i + 1)
            parts[line_idx] = line
            child = Element(raw=line, kind="code.line", name=line_idx)
            children.append(child)

    return Element(
        raw=code_mob,
        kind="code",
        name=name,
        parts=parts,
        children=children,
        metadata={"language": language, "source": clean_source},
    )


@action("cross_out")
def cross_out_action(
    scene: Scene,
    target: Element[Any],
    *,
    color: str = "danger",
    run_time: float | None = None,
    duration: float | None = None,
    easing: str | None = None,
) -> Element[Any] | None:
    """Draw an X over the target, and hand back the mark.

    The returned element matters: without a handle the X cannot be hidden
    again, so it survives every partial clear and strands itself on later
    beats.
    """
    if scene._enqueue_or_run(
        "cross_out",
        lambda: cross_out_action(
            scene,
            target,
            color=color,
            run_time=run_time,
            duration=duration,
            easing=easing,
        ),
    ):
        return None

    opts = scene._animation_options(
        "emphasize", run_time=run_time, duration=duration, easing=easing
    )

    resolved_color = scene.theme.colors.resolve(color)

    # We will use the adapter's make_line
    # We need corners from the target. If not available, we use dummy lists
    top_left = getattr(target.raw, "get_corner", lambda d: [-1, 1, 0])([-1, 1, 0])
    bottom_right = getattr(target.raw, "get_corner", lambda d: [1, -1, 0])([1, -1, 0])
    top_right = getattr(target.raw, "get_corner", lambda d: [1, 1, 0])([1, 1, 0])
    bottom_left = getattr(target.raw, "get_corner", lambda d: [-1, -1, 0])([-1, -1, 0])

    # Simple copy since lists
    top_left = list(top_left)
    bottom_right = list(bottom_right)
    top_right = list(top_right)
    bottom_left = list(bottom_left)

    pad = 0.1
    top_left[0] -= pad
    top_left[1] += pad
    bottom_right[0] += pad
    bottom_right[1] -= pad
    top_right[0] += pad
    top_right[1] += pad
    bottom_left[0] -= pad
    bottom_left[1] -= pad

    line1 = scene.adapter.make_line(top_left, bottom_right, color=resolved_color, width=4)
    line2 = scene.adapter.make_line(top_right, bottom_left, color=resolved_color, width=4)
    cross = scene.adapter.make_group([line1, line2])

    # Render it
    cross_element = scene._wrap(cross, kind="cross")
    scene.show(
        cross_element,
        transition="create",
        run_time=opts.run_time,
        easing=opts.easing,
        _action="cross_out",
    )
    return cross_element


@action("mark")
def mark_action(
    scene: Scene,
    target: Element[Any],
    *,
    color: str = "success",
    run_time: float | None = None,
    duration: float | None = None,
    easing: str | None = None,
) -> None:
    """Marks an element by changing its color and highlighting it."""
    if scene._enqueue_or_run(
        "mark",
        lambda: mark_action(
            scene,
            target,
            color=color,
            run_time=run_time,
            duration=duration,
            easing=easing,
        ),
    ):
        return

    opts = scene._animation_options(
        "emphasize", run_time=run_time, duration=duration, easing=easing
    )

    resolved_color = scene.theme.colors.resolve(color)
    surface = target.parts.get("surface", target.raw)

    if hasattr(surface, "animate") and hasattr(surface.animate, "set_fill"):
        anim = surface.animate.set_fill(resolved_color)
        scene.adapter.play(scene.manim, [anim], opts)
    elif hasattr(surface, "animate") and hasattr(surface.animate, "set_color"):
        anim = surface.animate.set_color(resolved_color)
        scene.adapter.play(scene.manim, [anim], opts)

    scene._record("mark", target.label, opts.run_time)


@action("highlight_line")
def highlight_line_action(
    scene: Scene,
    target: Element[Any],
    line: int | str,
    *,
    run_time: float | None = None,
    duration: float | None = None,
    easing: str | None = None,
) -> None:
    """Brightens a specific line in a code block and dims others."""
    if scene._enqueue_or_run(
        "highlight_line",
        lambda: highlight_line_action(
            scene,
            target,
            line,
            run_time=run_time,
            duration=duration,
            easing=easing,
        ),
    ):
        return

    opts = scene._animation_options(
        "emphasize", run_time=run_time, duration=duration, easing=easing
    )

    if target.kind != "code":
        scene.highlight(target, run_time=opts.run_time, easing=opts.easing)
        return

    line_str = str(line)

    anims = []
    if hasattr(target.raw, "code") and hasattr(target.raw.code, "submobjects"):
        for i, raw_line in enumerate(target.raw.code.submobjects):
            if str(i + 1) == line_str:
                anims.append(raw_line.animate.set_opacity(1.0))
            else:
                anims.append(raw_line.animate.set_opacity(0.3))

    if anims:
        scene.adapter.play(scene.manim, anims, opts)
    scene._record("highlight_line", f"{target.label} line {line_str}", opts.run_time)


@element("table")
def table_element(
    scene: Scene,
    data: Sequence[Sequence[Any]],
    *,
    name: str | None = None,
    include_outer_lines: bool = True,
) -> Element[Any]:
    """Renders a grid-based table mapped to the current theme."""
    str_data = [[str(val) for val in row] for row in data]

    table_mob = scene.adapter.make_table(
        data=str_data,
        include_outer_lines=include_outer_lines,
        line_color=scene.theme.colors.muted,
        text_color=scene.theme.colors.text,
    )

    parts = {}
    if hasattr(table_mob, "get_entries"):
        for i, row in enumerate(data):
            for j, _val in enumerate(row):
                parts[f"({i},{j})"] = table_mob.get_entries((i + 1, j + 1))

    return Element(
        raw=table_mob,
        kind="table",
        name=name,
        parts=parts,
    )


@element("bar_chart")
def bar_chart_element(
    scene: Scene,
    values: Sequence[float],
    *,
    bar_names: Sequence[str] | None = None,
    name: str | None = None,
    y_range: Sequence[float] | None = None,
) -> Element[Any]:
    """Renders a themed Bar Chart component for data visualization."""
    max_val = max(values) if values else 10
    if y_range is None:
        y_range = [0, max(1, max_val * 1.2), max(1, max_val / 4)]

    chart_mob = scene.adapter.make_bar_chart(
        values=list(values),
        bar_names=list(bar_names) if bar_names else None,
        y_range=list(y_range),
        bar_colors=[scene.theme.colors.accent for _ in values],
    )

    parts = {}
    if hasattr(chart_mob, "bars"):
        for i, _val in enumerate(values):
            parts[f"[{i}]"] = chart_mob.bars[i]
            if bar_names and i < len(bar_names):
                parts[bar_names[i]] = chart_mob.bars[i]

    return Element(
        raw=chart_mob,
        kind="bar_chart",
        name=name,
        parts=parts,
    )


@element("rect")
def rect_element(
    scene: Scene,
    width: float = 2.0,
    height: float = 2.0,
    *,
    name: str | None = None,
    fill: str | None = None,
    stroke: str = "text",
) -> Element[Any]:
    """Renders a themed rectangle."""
    resolved_fill = scene.theme.colors.resolve(fill) if fill else None
    resolved_stroke = scene.theme.colors.resolve(stroke)

    # We use rounded rectangle with 0 corner radius to match make_square style if needed,
    # but the adapter has make_square and make_rounded_rectangle.
    # ManimCE has Rectangle, but our adapter has make_square. Wait, we don't have make_rectangle?
    # I'll just use make_rounded_rectangle with 0 radius.
    raw = scene.adapter.make_rounded_rectangle(
        width=width,
        height=height,
        corner_radius=0.0,
        fill_color=resolved_fill or resolved_stroke,
        stroke_color=resolved_stroke,
    )
    if not fill and hasattr(raw, "set_fill"):
        raw.set_fill(opacity=0)

    return Element(raw=raw, kind="rect", name=name)


@element("circle")
def circle_element(
    scene: Scene,
    radius: float = 1.0,
    *,
    name: str | None = None,
    fill: str | None = None,
    stroke: str = "text",
) -> Element[Any]:
    """Renders a themed circle."""
    resolved_fill = scene.theme.colors.resolve(fill) if fill else None
    resolved_stroke = scene.theme.colors.resolve(stroke)

    raw = scene.adapter.make_circle(
        radius=radius, fill_color=resolved_fill or resolved_stroke, stroke_color=resolved_stroke
    )
    if not fill and hasattr(raw, "set_fill"):
        raw.set_fill(opacity=0)

    return Element(raw=raw, kind="circle", name=name)


@element("line")
def line_element(
    scene: Scene,
    start: Any,
    end: Any,
    *,
    name: str | None = None,
    color: str = "text",
    width: float = 4.0,
) -> Element[Any]:
    """Renders a themed line."""
    resolved_color = scene.theme.colors.resolve(color)
    raw = scene.adapter.make_line(start=start, end=end, color=resolved_color, width=width)
    return Element(raw=raw, kind="line", name=name)


@element("arrow")
def arrow_element(
    scene: Scene,
    start: Any,
    end: Any,
    *,
    name: str | None = None,
    buff: float | None = None,
    color: str = "text",
) -> Element[Any]:
    """Renders a themed arrow with the scene's shared tip geometry."""
    resolved_color = scene.theme.colors.resolve(color)
    style = scene.theme.arrows
    raw = scene.adapter.make_arrow(
        start=start,
        end=end,
        buff=style.buff if buff is None else buff,
        color=resolved_color,
        width=style.stroke_width,
        tip_length=style.tip_length,
    )
    return Element(raw=raw, kind="arrow", name=name)


@element("dot")
def dot_element(
    scene: Scene, point: Any, *, name: str | None = None, radius: float = 0.08, color: str = "text"
) -> Element[Any]:
    """Renders a themed dot."""
    resolved_color = scene.theme.colors.resolve(color)
    raw = scene.adapter.make_dot(point=point, radius=radius, color=resolved_color)
    return Element(raw=raw, kind="dot", name=name)


@action("connect")
def connect_action(
    scene: Scene,
    start_element: Element[Any],
    end_element: Element[Any],
    *,
    color: str = "warning",
    run_time: float | None = None,
    duration: float | None = None,
    easing: str | None = None,
) -> None:
    """Connects two elements with a themed arrow."""
    if scene._enqueue_or_run(
        "connect",
        lambda: connect_action(
            scene,
            start_element,
            end_element,
            color=color,
            run_time=run_time,
            duration=duration,
            easing=easing,
        ),
    ):
        return

    opts = scene._animation_options("show", run_time=run_time, duration=duration, easing=easing)
    resolved_color = scene.theme.colors.resolve(color)
    style = scene.theme.arrows

    raw_connector = scene.adapter.make_connector(
        start_element.raw,
        end_element.raw,
        color=resolved_color,
        width=style.stroke_width,
        buff=style.buff,
        tip_length=style.tip_length,
    )
    connector = scene._wrap(raw_connector, kind="connector")
    # Add to stage to be cleared by hide later automatically? No, show will add it to the stage!
    scene.show(
        connector,
        transition="create",
        run_time=opts.run_time,
        easing=opts.easing,
        _action="connect",
    )


@action("swap_slots")
def swap_slots_action(
    scene: Scene,
    a: Element[Any],
    b: Element[Any],
    *,
    run_time: float | None = None,
    duration: float | None = None,
    easing: str | None = None,
) -> None:
    """Exchanges positions of two elements using an arc path."""
    if scene._enqueue_or_run(
        "swap_slots",
        lambda: swap_slots_action(scene, a, b, run_time=run_time, duration=duration, easing=easing),
    ):
        return

    opts = scene._animation_options("show", run_time=run_time, duration=duration, easing=easing)

    import math

    c_a = getattr(a.raw, "get_center", lambda: [0, 0, 0])()
    c_b = getattr(b.raw, "get_center", lambda: [0, 0, 0])()

    if hasattr(a.raw, "animate") and hasattr(b.raw, "animate"):
        anim_a = a.raw.animate(path_arc=math.pi / 2).move_to(c_b)
        anim_b = b.raw.animate(path_arc=math.pi / 2).move_to(c_a)
        scene.adapter.play(scene.manim, [anim_a, anim_b], opts)


@action("relabel")
def relabel_action(
    scene: Scene,
    target: Element[Any],
    value: str,
    *,
    run_time: float | None = None,
    duration: float | None = None,
    easing: str | None = None,
) -> None:
    """Morphs a text label to a new value."""
    if scene._enqueue_or_run(
        "relabel",
        lambda: relabel_action(
            scene, target, value, run_time=run_time, duration=duration, easing=easing
        ),
    ):
        return

    opts = scene._animation_options("morph", run_time=run_time, duration=duration, easing=easing)

    color = getattr(target.raw, "color", scene.theme.colors.text)
    if hasattr(target.raw, "fill_color"):
        color = target.raw.fill_color
    new_text = scene.adapter.make_text(str(value), {"color": color, "font_size": 32})

    if hasattr(target.raw, "get_center") and hasattr(new_text, "move_to"):
        new_text.move_to(target.raw.get_center())

    anim = scene.adapter.morph_animation(target.raw, new_text, "auto", opts)
    scene.adapter.play(scene.manim, [anim], opts)

    survivor = getattr(scene.adapter, "morph_survivor", lambda a, b, m: b)(
        target.raw, new_text, "auto"
    )
    target.update_raw(survivor, parts=target.parts)


@action("open_gap")
def open_gap_action(
    scene: Scene,
    elements: Sequence[Element[Any]],
    shift_vector: Any,
    *,
    run_time: float | None = None,
    duration: float | None = None,
    easing: str | None = None,
) -> None:
    """Shifts a sequence of elements to open a gap."""
    if not elements:
        return
    if scene._enqueue_or_run(
        "open_gap",
        lambda: open_gap_action(
            scene, elements, shift_vector, run_time=run_time, duration=duration, easing=easing
        ),
    ):
        return

    opts = scene._animation_options("show", run_time=run_time, duration=duration, easing=easing)
    anims = [e.raw.animate.shift(shift_vector) for e in elements if hasattr(e.raw, "animate")]
    if anims:
        scene.adapter.play(scene.manim, anims, opts)


@action("apply_matrix")
def apply_matrix_action(
    scene: Scene,
    target: Element[Any],
    matrix: Sequence[Sequence[float]],
    *,
    run_time: float | None = None,
    duration: float | None = None,
    easing: str | None = None,
) -> None:
    """Applies a linear transformation matrix to an element (like a vector_plane)."""
    if scene._enqueue_or_run(
        "apply_matrix",
        lambda: apply_matrix_action(
            scene, target, matrix, run_time=run_time, duration=duration, easing=easing
        ),
    ):
        return

    opts = scene._animation_options("morph", run_time=run_time, duration=duration, easing=easing)
    anim = scene.adapter.apply_matrix_animation(target.raw, matrix, opts)
    scene.adapter.play(scene.manim, [anim], opts)


@action("apply_function")
def apply_function_action(
    scene: Scene,
    target: Element[Any],
    func: Any,
    *,
    run_time: float | None = None,
    duration: float | None = None,
    easing: str | None = None,
) -> None:
    """Applies a non-linear pointwise function transformation to an element."""
    if scene._enqueue_or_run(
        "apply_function",
        lambda: apply_function_action(
            scene, target, func, run_time=run_time, duration=duration, easing=easing
        ),
    ):
        return

    opts = scene._animation_options("morph", run_time=run_time, duration=duration, easing=easing)
    anim = scene.adapter.apply_function_animation(target.raw, func, opts)
    scene.adapter.play(scene.manim, [anim], opts)


@action("highlight_path")
def highlight_path_action(
    scene: Scene,
    graph: Element[Any],
    path: Sequence[str],
    *,
    color: str = "success",
    run_time: float | None = None,
    duration: float | None = None,
    easing: str | None = None,
) -> None:
    """Sequentially highlights nodes and edges along a path in a graph."""
    if len(path) == 0:
        return

    if scene._enqueue_or_run(
        "highlight_path",
        lambda: highlight_path_action(
            scene, graph, path, color=color, run_time=run_time, duration=duration, easing=easing
        ),
    ):
        return

    opts = scene._animation_options("show", run_time=run_time, duration=duration, easing=easing)
    resolved_color = scene.theme.colors.resolve(color)

    anims = []

    for i in range(len(path)):
        node = path[i]
        node_part = graph.parts.get(f"node_{node}")
        if node_part and hasattr(node_part.raw, "animate"):
            anims.append(node_part.raw.animate.set_color(resolved_color))

        if i < len(path) - 1:
            u, v = path[i], path[i + 1]
            edge_part = graph.part(f"edge_{u}_{v}", required=False)
            if edge_part.kind.endswith(".missing"):
                edge_part = graph.part(f"edge_{v}_{u}", required=False)

            if not edge_part.kind.endswith(".missing"):
                anims.append(
                    edge_part.raw.animate(
                        run_time=opts.run_time, rate_func=scene.adapter._rate_func(opts.easing)
                    ).set_color(resolved_color)
                )

    from dataclasses import replace

    staggered_opts = replace(opts, stagger=0.5)
    scene.adapter.play(scene.manim, anims, staggered_opts)


@action("rearrange")
def rearrange_action(
    scene: Scene,
    sequence: Element[Any],
    new_order: Sequence[int],
    *,
    run_time: float | None = None,
    duration: float | None = None,
    easing: str | None = None,
) -> None:
    """Applies a permutation to a sequence element.

    Smoothly animates all cells to their new positions simultaneously.
    """
    if scene._enqueue_or_run(
        "rearrange",
        lambda: rearrange_action(
            scene, sequence, new_order, run_time=run_time, duration=duration, easing=easing
        ),
    ):
        return

    opts = scene._animation_options("show", run_time=run_time, duration=duration, easing=easing)

    # We must animate each item to its new target position.
    if not hasattr(sequence, "items") or not sequence.items:
        from easymanim.errors import EasyManimError

        raise EasyManimError(
            f"Cannot rearrange a {sequence.kind!r} element.",
            hint="Use rearrange on array/sequence elements that have .items.",
        )
    items = list(sequence.items)
    n = len(items)
    if len(new_order) != n:
        raise ValueError(f"new_order length {len(new_order)} does not match sequence length {n}")

    # Get all current centers
    centers = [getattr(items[i].raw, "get_center", lambda: [0, 0, 0])() for i in range(n)]

    import math

    anims = []

    for i in range(n):
        target_idx = new_order[i]
        if i == target_idx:
            continue

        # Animate item i to center of target_idx
        item_raw = items[i].raw
        target_center = centers[target_idx]

        if hasattr(item_raw, "animate"):
            # Move along arc
            anims.append(item_raw.animate(path_arc=math.pi / 2).move_to(target_center))

    if anims:
        scene.adapter.play(scene.manim, anims, opts)

    # Re-order the logical sequence structure if it supports it
    if hasattr(sequence, "values") and hasattr(sequence, "items"):
        # We need to map new_order to indices
        # new_order[i] means the element currently at index i goes to new_order[i]?
        # Or does new_order[i] mean the element AT new_order[i] goes to i?
        # Usually, permutation means: the element at new index i comes from old index new_order[i]
        old_items = sequence.items.copy()
        old_values = sequence.values.copy()

        sequence.items = [old_items[new_order[i]] for i in range(n)]
        sequence.values = [old_values[new_order[i]] for i in range(n)]


@action("slide")
def slide_action(
    scene: Scene,
    target: Element[Any],
    to: Any,
    *,
    run_time: float | None = None,
    duration: float | None = None,
    easing: str | None = None,
) -> None:
    """Animates an element sliding to a new coordinate."""
    if scene._enqueue_or_run(
        "slide",
        lambda: slide_action(
            scene, target, to, run_time=run_time, duration=duration, easing=easing
        ),
    ):
        return

    opts = scene._animation_options("show", run_time=run_time, duration=duration, easing=easing)

    # "to" can be a slot, an element, or coordinates. For now, assume it's coordinates.
    point = [to[0], to[1], to[2] if len(to) > 2 else 0]

    if hasattr(target.raw, "animate"):
        # The run_time has to be attached to the animation itself. Scene.play is
        # called without one, so a bare `.animate` silently falls back to
        # Manim's 1.0s default and ignores whatever the caller asked for.
        try:
            animate = target.raw.animate(
                run_time=opts.run_time,
                rate_func=scene.adapter._rate_func(opts.easing),
            )
        except TypeError:  # pragma: no cover - backends without configurable animate
            animate = target.raw.animate
        scene.adapter.play(scene.manim, [animate.move_to(point)], opts)
    elif hasattr(target.raw, "move_to"):
        target.raw.move_to(point)

    # Recorded either way: a plan that omits slides under-reports the timeline.
    scene._record("slide", scene._snippet(target), opts.run_time)


# ==========================================================================
# Diagram primitives
#
# The vocabulary explainer videos reach for over and over: a labelled box, a
# stack of layers, a grid of countable things, a capacity bar, a terminal, and
# a two-sided comparison. Each returns a group whose pieces stay addressable,
# so a later beat can recolour one layer or highlight one line of output.
# ==========================================================================


@element("panel")
def panel_element(
    scene: Scene,
    width: float | None = None,
    height: float | None = None,
    *,
    at: tuple[float, float] | None = None,
    text: str | None = None,
    sub: str | None = None,
    fill: str | None = "surface",
    stroke: str = "muted",
    opacity: float = 0.45,
    stroke_width: float = 2.0,
    size: float | str = "body",
    sub_size: float | str = "small",
    text_color: str = "text",
    sub_color: str = "muted",
    pad: float | str = "md",
    name: str | None = None,
) -> Element[Any]:
    """A labelled box: a machine, a component, a layer.

    Omit ``width``/``height`` and the box **measures its label and grows to fit**
    (plus ``pad`` on every side), so a label can never spill outside its frame.
    Pass explicit dimensions to fix the size — the overflow check then flags the
    box if the text does not fit, instead of a reviewer noticing after render.

    Parts: ``box``, ``label``, ``sub``. Emphasize ``panel["box"]`` to recolour
    the frame without dimming its text.
    """
    at = (0.0, 0.0) if at is None else at

    # Build the text first so an auto-sized box has something to measure, and
    # so the fixed-size case can record how big the content actually is.
    lbl = scene.label(text, color=text_color, size=size) if text is not None else None
    sub_lbl = scene.label(sub, color=sub_color, size=sub_size) if sub is not None else None

    contents = [e for e in (lbl, sub_lbl) if e is not None]
    inner_gap = scene.theme.spacing.resolve("xs") if len(contents) > 1 else 0.0
    content_w = max((e.size[0] for e in contents), default=0.0)
    content_h = sum(e.size[1] for e in contents) + inner_gap

    pad_v = scene.theme.spacing.resolve(pad)
    box_w = content_w + 2 * pad_v if width is None else width
    box_h = content_h + 2 * pad_v if height is None else height

    box = scene.rect(
        box_w, box_h, at=at, fill=fill, stroke=stroke, opacity=opacity, stroke_width=stroke_width
    )
    pieces = [box]
    parts: dict[str, Any] = {"box": box}

    # Stack the label block centred on the box, using measured heights.
    y = at[1] + content_h / 2
    if lbl is not None:
        scene.adapter.place(lbl.raw, at=(at[0], y - lbl.size[1] / 2))
        y -= lbl.size[1] + inner_gap
        pieces.append(lbl)
        parts["label"] = lbl
    if sub_lbl is not None:
        scene.adapter.place(sub_lbl.raw, at=(at[0], y - sub_lbl.size[1] / 2))
        pieces.append(sub_lbl)
        parts["sub"] = sub_lbl

    group = scene.group(*pieces, name=name)
    group.parts = parts
    group.metadata.update(
        {
            "center": at,
            "box_size": (box_w, box_h),
            "content_size": (content_w, content_h),
            "pad": pad_v,
        }
    )
    return group


@element("frame")
def frame_element(
    scene: Scene,
    child: Element[Any],
    *,
    pad: float | str = "md",
    fill: str | None = None,
    stroke: str = "muted",
    opacity: float = 0.0,
    stroke_width: float = 2.0,
    name: str | None = None,
) -> Element[Any]:
    """Wrap any element in a box sized to it — the general auto-fit container.

    Where ``panel`` grows to fit its own text, ``frame`` grows to fit whatever
    you already built (a stack, a chart, a group), so 'put a box around this'
    never requires guessing dimensions. Parts: ``box``, ``child``.
    """
    w, h = child.size
    p = scene.theme.spacing.resolve(pad)
    center = getattr(child.raw, "get_center", lambda: (0.0, 0.0, 0.0))()
    cx, cy = float(center[0]), float(center[1])

    box = scene.rect(
        w + 2 * p,
        h + 2 * p,
        at=(cx, cy),
        fill=fill,
        stroke=stroke,
        opacity=opacity,
        stroke_width=stroke_width,
    )
    group = scene.group(box, child, name=name)
    group.parts = {"box": box, "child": child}
    group.metadata.update(
        {
            "center": (cx, cy),
            "box_size": (w + 2 * p, h + 2 * p),
            "content_size": (w, h),
            "pad": p,
        }
    )
    return group


@element("layers")
def layers_element(
    scene: Scene,
    layers: Sequence[str | tuple[str, str]],
    *,
    at: tuple[float, float] = (0.0, 0.0),
    width: float = 4.2,
    height: float = 0.62,
    gap: float = 0.10,
    size: float | str = "note",
    subs: Sequence[str | None] | None = None,
    stroke: str = "muted",
    opacity: float = 0.35,
    name: str | None = None,
) -> Element[Any]:
    """A layer cake, built bottom-up — a stack, a pipeline, an OSI model.

    ``at`` is the centre of the **bottom** layer, and the children come back
    bottom-up, so walking ``layers[0] … layers[-1]`` follows the direction data
    actually travels. Each entry is a label, or ``(label, stroke_colour)``.
    """
    x, y0 = at
    built = []
    for i, entry in enumerate(layers):
        text, color = entry if isinstance(entry, tuple) else (entry, stroke)
        sub = subs[i] if subs and i < len(subs) else None
        built.append(
            panel_element(
                scene,
                width,
                height,
                at=(x, y0 + i * (height + gap)),
                text=text,
                sub=sub,
                stroke=color,
                size=size,
                opacity=opacity,
            )
        )

    group = scene.group(*built, name=name)
    group.children = built
    group.parts = {str(i): p for i, p in enumerate(built)}
    group.metadata.update({"center": at, "count": len(built)})
    return group


@element("units")
def units_element(
    scene: Scene,
    count: int,
    *,
    cols: int = 8,
    at: tuple[float, float] = (0.0, 0.0),
    cell: float = 0.26,
    gap: float = 0.07,
    fill: str | None = "surface",
    stroke: str = "muted",
    opacity: float = 0.5,
    name: str | None = None,
) -> Element[Any]:
    """``count`` small squares in a grid — cores, gigabytes, servers, seats.

    Countable quantities read far better as things you can count than as a
    number. Children are indexable, so ``units[0:4]`` is "the four this
    workload took".
    """
    rows = (count + cols - 1) // cols
    step = cell + gap
    x0 = at[0] - (cols - 1) * step / 2
    y0 = at[1] + (rows - 1) * step / 2

    cells = []
    for i in range(count):
        r, c = divmod(i, cols)
        cells.append(
            scene.rect(
                cell,
                cell,
                at=(x0 + c * step, y0 - r * step),
                fill=fill,
                stroke=stroke,
                opacity=opacity,
                stroke_width=1.2,
            )
        )
    group = scene.group(*cells, name=name)
    group.children = cells
    group.metadata.update({"center": at, "count": count, "cols": cols})
    return group


@element("meter")
def meter_element(
    scene: Scene,
    slots: int,
    *,
    filled: int | None = None,
    at: tuple[float, float] = (0.0, 0.0),
    width: float = 3.0,
    height: float = 0.30,
    stroke: str = "muted",
    color: str = "success",
    name: str | None = None,
) -> Element[Any]:
    """A capacity bar: an outline, and the slot cells that fill it.

    Parts: ``frame``, plus each cell by index. ``filled`` pre-fills that many
    (default: all), so the cells can be revealed one at a time to show a
    resource being consumed — and recoloured when it overflows.
    """
    filled = slots if filled is None else filled
    frame = scene.rect(
        width, height, at=at, fill=None, stroke=stroke, opacity=0.0, stroke_width=1.8
    )
    inner = width - 0.10
    cw = inner / max(slots, 1)
    x0 = at[0] - inner / 2 + cw / 2

    cells = [
        scene.rect(
            cw * 0.82,
            height * 0.62,
            at=(x0 + i * cw, at[1]),
            fill=color,
            stroke=color,
            opacity=0.85,
            stroke_width=0.0,
        )
        for i in range(filled)
    ]
    group = scene.group(frame, *cells, name=name)
    group.children = cells
    group.parts = {"frame": frame, **{str(i): c for i, c in enumerate(cells)}}
    group.metadata.update({"center": at, "slots": slots, "filled": filled})
    return group


@element("terminal")
def terminal_element(
    scene: Scene,
    lines: Sequence[str | tuple[str, str]],
    *,
    at: tuple[float, float] = (0.0, 0.0),
    width: float = 6.4,
    line_height: float = 0.40,
    size: float | str = "note",
    title: str | None = None,
    background: str = "#0B0D0F",
    name: str | None = None,
) -> Element[Any]:
    """A terminal window with left-aligned monospaced output.

    Each entry is a line, or ``(line, colour)`` — colour the command one way
    and its output another. Lines are addressable by index, so a later beat can
    highlight exactly the line that matters.
    """
    rows = [(ln, "text") if isinstance(ln, str) else ln for ln in lines]
    height = len(rows) * line_height + 0.75
    box = scene.rect(
        width, height, at=at, fill=background, stroke="muted", opacity=1.0, stroke_width=1.6
    )
    bar_y = at[1] + height / 2 - 0.34
    bar = scene.line(
        (at[0] - width / 2, bar_y), (at[0] + width / 2, bar_y), color="muted", width=1.2
    )

    pieces = [box, bar]
    parts: dict[str, Any] = {"box": box}
    if title:
        cap = scene.label(title, at=(at[0], bar_y + 0.17), color="muted", size="small", mono=True)
        pieces.append(cap)
        parts["title"] = cap

    inset = 0.3
    top = bar_y - 0.42
    max_line_w = 0.0
    for i, (text, color) in enumerate(rows):
        ln = scene.label(
            text,
            at=(at[0] - width / 2 + inset, top - i * line_height),
            color=color,
            size=size,
            mono=True,
            align="left",
        )
        max_line_w = max(max_line_w, ln.size[0])
        pieces.append(ln)
        parts[str(i)] = ln

    group = scene.group(*pieces, name=name)
    group.parts = parts
    group.metadata.update(
        {
            "center": at,
            "box_size": (width, height),
            # A monospaced line that runs past the window is the terminal's version
            # of text overflow; give the check the numbers to catch it.
            "content_size": (max_line_w + 2 * inset, len(rows) * line_height + 0.75),
        }
    )
    return group


@element("comparison")
def comparison_element(
    scene: Scene,
    rows: Sequence[tuple[str, float, float]],
    *,
    at: tuple[float, float] = (0.0, 0.0),
    gutter: float = 1.5,
    max_width: float = 2.6,
    row_height: float = 0.62,
    thickness: float = 0.28,
    left_color: str = "accent",
    right_color: str = "warning",
    size: float | str = "note",
    name: str | None = None,
) -> Element[Any]:
    """Back-to-back bars: two things measured on the same criteria.

    ``rows`` is ``[(criterion, left_fraction, right_fraction), …]`` with
    fractions in 0..1. Labels sit in a clear centre gutter and bars grow
    outward from it, so lengths are compared against a shared spine rather than
    a shared baseline. Parts: ``left_0``/``right_0``/``label_0``, …
    """
    x, y0 = at
    pieces, parts = [], {}
    for i, (text, lf, rf) in enumerate(rows):
        yy = y0 - i * row_height
        lbl = scene.label(text, at=(x, yy), color="text", size=size)
        lw, rw = max_width * lf, max_width * rf
        left = scene.rect(
            lw,
            thickness,
            at=(x - gutter - lw / 2, yy),
            fill=left_color,
            stroke=left_color,
            opacity=0.85,
            stroke_width=0.0,
        )
        right = scene.rect(
            rw,
            thickness,
            at=(x + gutter + rw / 2, yy),
            fill=right_color,
            stroke=right_color,
            opacity=0.85,
            stroke_width=0.0,
        )
        pieces += [lbl, left, right]
        parts |= {f"label_{i}": lbl, f"left_{i}": left, f"right_{i}": right}

    group = scene.group(*pieces, name=name)
    group.parts = parts
    group.metadata.update({"center": at, "rows": len(rows)})
    return group


@action("travel")
def travel_action(
    scene: Scene,
    target: Element[Any],
    waypoints: Sequence[tuple[float, float]],
    *,
    run_time: float | None = None,
    easing: str | None = None,
) -> Element[Any]:
    """Move an element through a list of points, one hop at a time.

    The workhorse for showing a request cross a stack: give it the anchors of
    the layers it passes through and each hop reads as a distinct step, rather
    than one slide that glides past everything in between.
    """
    for point in waypoints:
        slide_action(scene, target, point, run_time=run_time, easing=easing)
    return target
