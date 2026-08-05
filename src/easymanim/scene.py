"""Scene, beat, and high-level animation verbs."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Any, ClassVar

from .adapter import AnimationOptions, ManimAdapter, default_adapter
from .adapters.dry_run import DryRunAdapter
from .element import Element, as_element
from .errors import EasyManimError, LayoutConflictError, ManimAdapterError
from .layout import Layout
from .registry import registry
from .stage import Stage
from .theme import Theme, resolve_gradient

_MATH_SPAN = re.compile(r"(\$[^$]*\$)")


def _latex_safe(text: str) -> str:
    """Escape ``<`` and ``>`` in LaTeX text mode, leaving ``$...$`` math intact.

    In LaTeX text mode a bare ``<``/``>`` renders as an inverted glyph, so prose
    captions like ``"8 > 4"`` come out wrong. This fixes them without touching
    inline math or LaTeX commands.
    """
    out = []
    for i, segment in enumerate(_MATH_SPAN.split(text)):
        if i % 2 == 1:  # inside a $...$ span
            out.append(segment)
        else:
            out.append(segment.replace("<", r"\textless{}").replace(">", r"\textgreater{}"))
    return "".join(out)


try:  # pragma: no cover - environment-dependent import.
    from manim import MovingCameraScene as _ManimSceneBase
except ImportError:  # pragma: no cover - exercised when Manim is not installed.
    _ManimSceneBase = object  # type: ignore[assignment]


@dataclass(frozen=True)
class PlanEntry:
    index: int
    action: str
    label: str
    duration: float


@dataclass(frozen=True)
class NarrationCue:
    """One spoken line, pinned to the scene's own clock.

    ``start`` and ``duration`` are in seconds from the top of the scene. This
    is the abstraction the external narration tool previously had to
    reconstruct by hand: because the framework owns the clock a drawn thing and
    a spoken word share, an audio pass can read these timings instead of
    reverse-engineering beat durations.
    """

    text: str
    start: float
    duration: float


class Beat:
    """A group of author-level actions, optionally carrying a spoken line.

    Pass ``say=`` and the beat becomes the unit of narration: its visuals hold
    for **at least as long as the line takes to speak**, so alignment is
    structural instead of a hand-tuned ``wait``. The cue is recorded on the
    scene's narration track with an absolute timestamp.

        with self.beat(say="The Skeptic names any tolerance you like."):
            self.show(band)      # on screen for exactly that sentence
    """

    def __init__(
        self, scene: Scene, label: str | None = None, *, say: str | None = None, **defaults: Any
    ) -> None:
        self.scene = scene
        self.label = label
        self.say = say
        self.defaults = defaults
        self._calls: list[tuple[str, Callable[[], Any]]] = []
        self._start_elapsed = 0.0

    def __enter__(self) -> Beat:
        self._start_elapsed = self.scene._elapsed()
        self.scene._push_beat(self)
        return self

    def __exit__(self, exc_type: object, exc: object, traceback: object) -> None:
        self.scene._pop_beat(self)
        if exc_type is None:
            self.flush()
            if self.say is not None:
                self.scene._resolve_beat_narration(self.say, self._start_elapsed)
            self.scene._storyboard_capture(self.label or self.say)

    def add(self, label: str, fn: Callable[[], Any]) -> None:
        self._calls.append((label, fn))

    def flush(self) -> None:
        previous = self.scene._executing_beat
        self.scene._executing_beat = True
        try:
            for _label, fn in self._calls:
                fn()
        finally:
            self.scene._executing_beat = previous

    def show(self, *elements: Element[Any], **opts: Any) -> None:
        self.scene.show(*elements, **{**self.defaults, **opts})

    def write(self, element: Element[Any], **opts: Any) -> None:
        self.scene.write(element, **{**self.defaults, **opts})

    def morph(self, element: Element[Any], into: str | Element[Any], **opts: Any) -> Element[Any]:
        return self.scene.morph(element, into, **{**self.defaults, **opts})

    def highlight(self, target: Element[Any], **opts: Any) -> None:
        self.scene.highlight(target, **{**self.defaults, **opts})

    def dim(self, target: Element[Any], **opts: Any) -> None:
        self.scene.dim(target, **{**self.defaults, **opts})


class Scene(_ManimSceneBase):  # type: ignore[misc, valid-type]
    """Base class for EasyManim scenes."""

    #: The active theme. A subclass sets this to a ``Theme`` (the common case)
    #: or, as a convenience, a registered theme name string — the latter is
    #: resolved to a ``Theme`` during initialisation, so ``self.theme`` is
    #: always a ``Theme`` at runtime.
    theme: Theme = Theme.dark()
    adapter_factory: Callable[[], ManimAdapter] | None = None

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        if _ManimSceneBase is not object:
            super().__init__(*args, **kwargs)  # type: ignore[misc]
        self._em_initialized = False
        self._adapter: ManimAdapter | None = None
        self._stage = Stage()
        self._layout: Layout | None = None
        self._element_counter = 0
        self._plan: list[PlanEntry] = []
        self._beat_stack: list[Beat] = []
        self._executing_beat = False
        self._theme_stack: list[Theme] = []
        self._current_title: Element[Any] | None = None
        self._current_caption: Element[Any] | None = None
        self._narration: list[NarrationCue] = []
        self._alignment: Any = None
        self._storyboard_index = 0

        # Manim's Scene creates an instance-level ``queue`` (the interactive-embed
        # event queue) that would shadow the ``queue()`` data-structure verb. It
        # is unused during rendering, so move it aside for __getattr__ to serve.
        if "queue" in self.__dict__:
            self._manim_event_queue = self.__dict__.pop("queue")

    def build(self) -> None:
        """Override this method in user scenes."""

    def _storyboard_capture(self, label: str | None = None) -> None:
        """Save one frame per finished beat when storyboard mode is active.

        Driven by ``easy storyboard`` through ``EASYMANIM_STORYBOARD_DIR``.
        Only outermost beats capture, so nested beats do not double-shoot.
        """
        import os

        directory = os.environ.get("EASYMANIM_STORYBOARD_DIR")
        if not directory or self._beat_stack:
            return
        self._storyboard_index += 1
        slug = re.sub(r"[^a-z0-9]+", "-", (label or "beat").lower()).strip("-")[:48]
        path = f"{directory}/{self._storyboard_index:02d}-{slug or 'beat'}.png"
        self.adapter.capture_frame(self.manim, path)

    def construct(self) -> None:
        self._ensure_easymanim()
        try:
            self.build()
        except EasyManimError:
            raise
        except Exception as exc:
            import os

            if os.environ.get("EASYMANIM_DEBUG") == "1":
                raise
            raise EasyManimError(
                f"{type(exc).__name__} while building {type(self).__name__}: {exc}",
                hint="Run with --debug-manim to inspect the original renderer traceback.",
            ) from exc
        # A scene without beats still yields one storyboard frame: the finale.
        if self._storyboard_index == 0:
            self._storyboard_capture("final")

    @classmethod
    def dry_run(cls) -> Scene:
        scene = cls()
        scene._adapter = DryRunAdapter()
        scene._ensure_easymanim()
        return scene

    @property
    def manim(self) -> Any:
        return self

    @property
    def adapter(self) -> ManimAdapter:
        self._ensure_easymanim()
        assert self._adapter is not None
        return self._adapter

    @property
    def layout(self) -> Layout:
        self._ensure_easymanim()
        if self._layout is None:
            self._layout = Layout(self)
        return self._layout

    @property
    def plan(self) -> list[PlanEntry]:
        return list(self._plan)

    def _ensure_easymanim(self) -> None:
        if self._em_initialized:
            return
        if self._adapter is None:
            factory = self.adapter_factory or default_adapter
            self._adapter = factory()
        self._adapter.assert_supported()

        # Typed Any so the string-name convenience stays a reachable branch;
        # after this, self.theme is a Theme.
        configured_theme: Any = getattr(type(self), "theme", Theme.dark())
        if isinstance(configured_theme, str):
            configured_theme = registry.resolve("themes", configured_theme)()
        self.theme = configured_theme
        self._theme_stack = [configured_theme]
        self._apply_canvas(configured_theme)
        self._register_and_check_fonts(configured_theme)
        self._em_initialized = True

    def _register_and_check_fonts(self, theme: Theme) -> None:
        """Make bundled fonts resolvable, and warn on a missing named face.

        Only meaningful under the real adapter; a dry run has no Pango, so the
        font module simply can't tell and stays quiet.
        """
        if isinstance(self._adapter, DryRunAdapter):
            return
        try:
            from . import fonts

            fonts.register_bundled_fonts()
            fonts.warn_if_missing(theme.font, theme.mono_font)
        except Exception:  # pragma: no cover - never let font checks break a build
            pass

    def _apply_canvas(self, theme: Theme) -> None:
        camera = getattr(self.manim, "camera", None)
        if camera is not None and hasattr(camera, "background_color"):
            camera.background_color = theme.canvas.background

    def _next_id(self, kind: str) -> str:
        self._element_counter += 1
        return f"{kind}_{self._element_counter}"

    def _wrap(
        self,
        raw: Any,
        *,
        kind: str,
        name: str | None = None,
        parts: Mapping[str, Any] | None = None,
        children: Sequence[Element[Any]] | None = None,
        metadata: Mapping[str, Any] | None = None,
    ) -> Element[Any]:
        return Element(
            raw=raw,
            kind=kind,
            id=self._next_id(kind),
            name=name,
            parts=dict(parts or {}),
            children=list(children or []),
            metadata=dict(metadata or {}),
        )

    def _animation_options(
        self,
        action: str,
        *,
        run_time: float | None = None,
        duration: float | None = None,
        easing: str | None = None,
        stagger: float | None = None,
    ) -> AnimationOptions:
        explicit = run_time if run_time is not None else duration
        return AnimationOptions(
            action=action,
            run_time=self.theme.duration(action, explicit),
            easing=self.theme.easing_name(action, easing),
            stagger=stagger,
        )

    def _record(self, action: str, label: str, duration: float) -> None:
        self._plan.append(PlanEntry(len(self._plan) + 1, action, label, duration))

    def _snippet(self, element: Element[Any]) -> str:
        if element.name:
            return element.name
        content = element.metadata.get("tex") or element.metadata.get("text")
        if content:
            return f"{element.kind}: {content[:20]}{'...' if len(content) > 20 else ''}"
        return element.id or element.kind

    def _push_beat(self, beat: Beat) -> None:
        self._beat_stack.append(beat)

    def _pop_beat(self, beat: Beat) -> None:
        popped = self._beat_stack.pop()
        if popped is not beat:
            raise EasyManimError("Beat stack became unbalanced.")

    def _enqueue_or_run(self, label: str, fn: Callable[[], Any]) -> bool:
        if self._beat_stack and not self._executing_beat:
            self._beat_stack[-1].add(label, fn)
            return True
        return False

    def _normalize_elements(self, elements: Iterable[Any]) -> list[Element[Any]]:
        normalized: list[Element[Any]] = []
        for item in elements:
            if isinstance(item, Element):
                if item.id is None:
                    item.id = self._next_id(item.kind)
                normalized.append(item)
            elif isinstance(item, Sequence) and not isinstance(item, (str, bytes)):
                normalized.extend(self._normalize_elements(item))
            else:
                el = as_element(item)
                if el.id is None:
                    el.id = self._next_id(el.kind)
                normalized.append(el)
        return normalized

    def _place(
        self,
        element: Element[Any],
        *,
        at: str | None = None,
        below: Element[Any] | None = None,
        beside: Element[Any] | None = None,
        align: str | None = None,
        offset: tuple[float, float] | None = None,
        buff: str | float | None = None,
    ) -> None:
        if below is not None and beside is not None:
            raise LayoutConflictError("Use either below= or beside=, not both.")

        resolved_buff = self.theme.spacing.resolve(buff) if buff is not None else None
        self.adapter.place(
            element.raw,
            at=at,
            below=below.raw if below is not None else None,
            beside=beside.raw if beside is not None else None,
            align=align,
            offset=offset,
            buff=resolved_buff,
        )
        if hasattr(self.adapter, "fit_to_frame") and not element.metadata.get("no_fit"):
            self.adapter.fit_to_frame(
                element.raw, self.theme.canvas.frame_width, self.theme.canvas.frame_height
            )

    def _resolve_style(self, style: Mapping[str, Any]) -> dict[str, Any]:
        """Resolve theme color names (e.g. ``color="muted"``) to hex values."""
        resolved = dict(style)
        if "color" in resolved and isinstance(resolved["color"], str):
            resolved["color"] = self.theme.colors.resolve(resolved["color"])
        return resolved

    def text(
        self,
        text: str,
        *,
        name: str | None = None,
        tracking: float | None = None,
        leading: float | None = None,
        t2c: Mapping[str, str] | None = None,
        gradient: str | Sequence[str] | None = None,
        **style: Any,
    ) -> Element[Any]:
        style.setdefault("font", self.theme.font)
        if "font_size" in style:
            style["font_size"] = self.theme.type.resolve(style["font_size"])
        # Typographic spacing lives in the theme so a scene reads evenly by
        # default; a call can still override either knob locally.
        style["tracking"] = self.theme.type.tracking if tracking is None else tracking
        style["leading"] = self.theme.type.leading if leading is None else leading
        # Per-word colouring and gradients — theme names resolve to hex here so
        # the adapter only ever sees concrete colours.
        if t2c:
            style["t2c"] = {word: self.theme.colors.resolve(c) for word, c in t2c.items()}
        if gradient is not None:
            style["gradient"] = tuple(self._gradient_colors(gradient))
        raw = self.adapter.make_text(
            text, self._resolve_style({"color": self.theme.colors.text, **style})
        )
        return self._wrap(raw, kind="text", name=name, metadata={"text": text})

    def _gradient_colors(self, spec: str | Sequence[str]) -> list[str]:
        """Expand a gradient spec (preset name or colour list) to hex stops."""
        return [self.theme.colors.resolve(c) for c in resolve_gradient(spec)]

    def rich(self, text: str, *, name: str | None = None, **style: Any) -> Element[Any]:
        raw = self.adapter.make_rich_text(
            _latex_safe(text), self._resolve_style({"color": self.theme.colors.text, **style})
        )
        return self._wrap(raw, kind="rich", name=name, metadata={"tex": text})

    # -- geometry verbs: intent-first shapes that resolve theme color names ---
    @staticmethod
    def _point(p: tuple[float, ...] | Any) -> list[float]:
        return [float(p[0]), float(p[1]), float(p[2]) if len(p) > 2 else 0.0]

    def label(
        self,
        text: str,
        *,
        at: tuple[float, float] | None = None,
        color: str = "text",
        size: float | str | None = None,
        math: bool = False,
        bold: bool = False,
        mono: bool = False,
        align: str = "center",
        tracking: float | None = None,
        leading: float | None = None,
        spans: Mapping[str, str] | None = None,
        gradient: str | Sequence[str] | None = None,
        name: str | None = None,
    ) -> Element[Any]:
        """A text or math label, optionally positioned at a coordinate.

        ``size`` takes a number or a theme token (``"heading"``, ``"note"``…).
        ``align`` says which part of the label ``at`` pins: ``"center"`` (the
        default), ``"left"`` or ``"right"`` — left alignment is what you want
        when labels stack into a column and their ragged widths would otherwise
        make the column look crooked. ``tracking``/``leading`` override the
        theme's letter- and line-spacing for this one label.

        **Colour, richly.** ``spans`` colours individual words — a mapping of
        substring to colour, e.g. ``spans={"Skeptic": "danger", "Prover":
        "success"}`` — while the rest stays ``color``. ``gradient`` fills the
        whole label with a colour ramp: a preset name (``"rainbow"``, ``"fire"``,
        ``"ocean"``, …) or your own list of colours. Both accept theme names,
        custom palette names, or hex.
        """
        style: dict[str, Any] = {"color": self.theme.colors.resolve(color)}
        if size is not None:
            style["font_size"] = self.theme.type.resolve(size)
        if math:
            # For maths, per-word colouring is per-substring (``colors=``).
            element = self.math(text, name=name, colors=spans, gradient=gradient, **style)
        else:
            if mono:
                style["font"] = self.theme.mono_font
            if bold:
                style["weight"] = "bold"
            element = self.text(
                text,
                name=name,
                tracking=tracking,
                leading=leading,
                t2c=spans,
                gradient=gradient,
                **style,
            )
        if at is not None:
            self._place_aligned(element, at, align)
        return element

    def _place_aligned(self, element: Element[Any], at: tuple[float, float], align: str) -> None:
        """Place ``element`` so that ``align`` edge sits on ``at``."""
        if align == "center":
            self.adapter.place(element.raw, at=at)
            return
        if align not in ("left", "right"):
            raise LayoutConflictError(
                f"Unknown align: {align!r}",
                hint="Use 'center', 'left' or 'right'.",
            )
        width = float(getattr(element.raw, "width", 0.0) or 0.0)
        shift = width / 2 if align == "left" else -width / 2
        self.adapter.place(element.raw, at=(at[0] + shift, at[1]))

    def rect(
        self,
        width: float,
        height: float,
        *,
        at: tuple[float, float] | None = None,
        fill: str | None = "surface",
        stroke: str = "text",
        opacity: float = 0.6,
        stroke_width: float = 2.0,
        label: str | None = None,
        name: str | None = None,
    ) -> Element[Any]:
        """A rectangle, optionally filled, positioned, and captioned."""
        raw = self.adapter.make_rectangle(
            width,
            height,
            fill_color=self.theme.colors.resolve(fill) if fill is not None else None,
            stroke_color=self.theme.colors.resolve(stroke),
            fill_opacity=opacity,
            stroke_width=stroke_width,
        )
        if at is not None:
            self.adapter.place(raw, at=at)
        parts: dict[str, Any] = {"surface": raw}
        if label is not None:
            lbl = self.adapter.make_math(label, {"color": self.theme.colors.text}, [])
            if hasattr(lbl, "move_to") and hasattr(raw, "get_center"):
                lbl.move_to(raw.get_center())
            raw = self.adapter.make_group([raw, lbl])
            parts["label"] = lbl
        return self._wrap(raw, kind="rect", name=name, parts=parts)

    def dot(
        self,
        at: tuple[float, float],
        *,
        color: str = "accent",
        radius: float = 0.08,
        name: str | None = None,
    ) -> Element[Any]:
        raw = self.adapter.make_dot(
            self._point(at), radius=radius, color=self.theme.colors.resolve(color)
        )
        return self._wrap(raw, kind="dot", name=name)

    def line(
        self,
        start: tuple[float, float],
        end: tuple[float, float],
        *,
        color: str = "muted",
        width: float = 2.0,
        name: str | None = None,
    ) -> Element[Any]:
        raw = self.adapter.make_line(
            self._point(start),
            self._point(end),
            color=self.theme.colors.resolve(color),
            width=width,
        )
        return self._wrap(raw, kind="line", name=name)

    def arrow(
        self,
        start: tuple[float, float],
        end: tuple[float, float],
        *,
        color: str = "warning",
        width: float | None = None,
        buff: float | None = None,
        tip_length: float | None = None,
        name: str | None = None,
    ) -> Element[Any]:
        """A free-standing arrow between two points.

        Width, tip size, and buff default to ``theme.arrows`` so every arrow in
        a scene matches — pass an explicit value only to deviate deliberately.
        ``connect`` shares this exact geometry.
        """
        style = self.theme.arrows
        raw = self.adapter.make_arrow(
            self._point(start),
            self._point(end),
            buff=style.buff if buff is None else buff,
            color=self.theme.colors.resolve(color),
            width=style.stroke_width if width is None else width,
            tip_length=style.tip_length if tip_length is None else tip_length,
        )
        return self._wrap(raw, kind="arrow", name=name)

    def title(self, text: str, *, name: str | None = "title", **style: Any) -> Element[Any]:
        raw = self.adapter.make_text(
            text,
            {
                "color": self.theme.colors.text,
                "font": self.theme.font,
                "weight": "bold",
                "font_size": 42,
                **style,
            },
        )
        element = self._wrap(raw, kind="title", name=name)
        self._place(element, at="top", buff="lg")
        self._current_title = element
        return element

    def caption(self, text: str, *, name: str | None = "caption", **style: Any) -> Element[Any]:
        if self._current_caption is not None and self._stage.has(self._current_caption):
            self.hide(self._current_caption)
        element = self.rich(text, name=name, **style)
        self.show(element, at="bottom", buff="lg")
        self._current_caption = element
        return element

    def math(
        self,
        tex: str,
        *,
        name: str | None = None,
        parts: Mapping[str, str] | None = None,
        isolate: Sequence[str] | None = None,
        colors: Mapping[str, str] | None = None,
        gradient: str | Sequence[str] | None = None,
        **style: Any,
    ) -> Element[Any]:
        isolate_list = list(isolate or [])
        if parts:
            isolate_list.extend(value for value in parts.values() if value not in isolate_list)
        if colors:
            isolate_list.extend(key for key in colors if key not in isolate_list)
            resolved_colors = {k: self.theme.colors.resolve(v) for k, v in colors.items()}
            style["tex_to_color_map"] = {**style.get("tex_to_color_map", {}), **resolved_colors}

        raw = self.adapter.make_math(
            tex, self._resolve_style({"color": self.theme.colors.text, **style}), isolate_list
        )
        # A gradient across the equation — applied after build, since MathTex has
        # no gradient constructor the way Text does.
        if gradient is not None:
            self.adapter.apply_gradient(raw, self._gradient_colors(gradient))
        extracted = self.adapter.extract_tex_parts(
            raw, parts or {part: part for part in isolate_list}
        )
        return self._wrap(raw, kind="math", name=name, parts=extracted, metadata={"tex": tex})

    def group(
        self,
        *elements: Element[Any],
        name: str | None = None,
        layout: str | None = None,
    ) -> Element[Any]:
        normalized = self._normalize_elements(elements)
        raw = self.adapter.make_group(element.raw for element in normalized)
        group = self._wrap(raw, kind="group", name=name, children=normalized)
        if layout is not None:
            self.adapter.arrange(raw, direction=layout, gap=self.theme.spacing.lg)
        return group

    # -- auto-layout: containers that place and space their own children ------
    def column(
        self,
        *elements: Element[Any],
        gap: str | float = "sm",
        align: str = "center",
        at: tuple[float, float] | None = None,
        name: str | None = None,
    ) -> Element[Any]:
        """Stack children top-to-bottom, measured and spaced for you.

        Replaces hand-authored ``at=(0, -2.3)``, ``at=(0, -2.85)``, … ladders:
        the column owns every child's position, keeps a shared gap, and reports
        its own bounds. ``align`` is ``"center"`` / ``"left"`` / ``"right"`` —
        left-align a column of ragged-width labels so it does not read crooked.
        """
        return self._stack("column", elements, gap=gap, align=align, at=at, name=name)

    def row(
        self,
        *elements: Element[Any],
        gap: str | float = "md",
        align: str = "center",
        at: tuple[float, float] | None = None,
        name: str | None = None,
    ) -> Element[Any]:
        """Lay children out left-to-right, measured and spaced for you.

        ``align`` is ``"center"`` / ``"top"`` / ``"bottom"``.
        """
        return self._stack("row", elements, gap=gap, align=align, at=at, name=name)

    def stack(self, *elements: Element[Any], **opts: Any) -> Element[Any]:
        """Alias for :meth:`column` — the common case reads well as "stack"."""
        return self.column(*elements, **opts)

    def _stack(
        self,
        direction: str,
        elements: Iterable[Any],
        *,
        gap: str | float,
        align: str,
        at: tuple[float, float] | None,
        name: str | None,
    ) -> Element[Any]:
        normalized = self._normalize_elements(elements)
        g = self.theme.spacing.resolve(gap)
        sizes = [el.size for el in normalized]
        cx, cy = (0.0, 0.0) if at is None else at

        if direction == "column":
            total_h = sum(h for _, h in sizes) + g * max(0, len(sizes) - 1)
            total_w = max((w for w, _ in sizes), default=0.0)
            y = cy + total_h / 2
            for el, (w, h) in zip(normalized, sizes, strict=False):
                if align == "left":
                    x = cx - total_w / 2 + w / 2
                elif align == "right":
                    x = cx + total_w / 2 - w / 2
                elif align == "center":
                    x = cx
                else:
                    raise LayoutConflictError(
                        f"Unknown column align: {align!r}",
                        hint="Use 'center', 'left' or 'right'.",
                    )
                self.adapter.place(el.raw, at=(x, y - h / 2))
                y -= h + g
            box_size = (total_w, total_h)
        else:  # row
            total_w = sum(w for w, _ in sizes) + g * max(0, len(sizes) - 1)
            total_h = max((h for _, h in sizes), default=0.0)
            x = cx - total_w / 2
            for el, (w, h) in zip(normalized, sizes, strict=False):
                if align == "top":
                    yy = cy + total_h / 2 - h / 2
                elif align == "bottom":
                    yy = cy - total_h / 2 + h / 2
                elif align == "center":
                    yy = cy
                else:
                    raise LayoutConflictError(
                        f"Unknown row align: {align!r}",
                        hint="Use 'center', 'top' or 'bottom'.",
                    )
                self.adapter.place(el.raw, at=(x + w / 2, yy))
                x += w + g
            box_size = (total_w, total_h)

        raw = self.adapter.make_group(el.raw for el in normalized)
        container = self._wrap(raw, kind=direction, name=name, children=normalized)
        container.metadata.update(
            {
                "center": (cx, cy),
                "box_size": box_size,
                "layout": direction,
                "gap": g,
                "align": align,
            }
        )
        return container

    # -- measurable geometry: quality that fails a check, not an eyeball ------
    def layout_issues(
        self,
        *,
        bounds: bool = False,
        collisions: bool = False,
    ) -> list[Any]:
        """Layout problems on the current stage, found without rendering.

        Always reports content-overflow (a box smaller than what it holds).
        Pass ``bounds=True`` to also flag anything crossing the frame edge, and
        ``collisions=True`` to flag substantially overlapping elements.
        """
        from .geometry import check_layout

        return check_layout(self, overflow=True, bounds=bounds, collisions=collisions)

    def assert_no_overflow(self, *, bounds: bool = False, collisions: bool = False) -> None:
        """Raise if any container's content does not fit (see :meth:`layout_issues`).

        Drop this at the end of ``build`` — or let ``easy check --strict`` call
        it — to keep the "box does not bound its text" class of defect out of
        the render entirely.
        """
        from .errors import LayoutOverflowError

        issues = self.layout_issues(bounds=bounds, collisions=collisions)
        if issues:
            listing = "\n  ".join(str(i) for i in issues)
            raise LayoutOverflowError(
                f"{len(issues)} layout issue(s) on stage:\n  {listing}",
                hint="Omit width/height to auto-size a panel, or use column()/row() "
                "to let the layout place children.",
            )

    def show(
        self,
        *elements: Any,
        at: str | None = None,
        below: Element[Any] | None = None,
        beside: Element[Any] | None = None,
        align: str | None = None,
        offset: tuple[float, float] | None = None,
        buff: str | float | None = None,
        transition: str = "auto",
        run_time: float | None = None,
        duration: float | None = None,
        easing: str | None = None,
        stagger: float | None = None,
        _action: str = "show",
    ) -> Any:
        normalized = self._normalize_elements(elements)
        if self._enqueue_or_run(
            _action,
            lambda: self.show(
                *normalized,
                at=at,
                below=below,
                beside=beside,
                align=align,
                offset=offset,
                buff=buff,
                transition=transition,
                run_time=run_time,
                duration=duration,
                easing=easing,
                stagger=stagger,
                _action=_action,
            ),
        ):
            return normalized[0] if len(normalized) == 1 else tuple(normalized)

        # Layout containers cascade their children by default, so a stack reads
        # as it assembles rather than popping in all at once. An explicit
        # ``stagger`` sets the lag between children (0 = together but still
        # individually animated).
        cascades = [self._cascade_children(element) for element in normalized]
        effective_stagger = stagger
        if stagger is None and any(cascades):
            effective_stagger = self.theme.timing.stagger

        opts = self._animation_options(
            _action,
            run_time=run_time,
            duration=duration,
            easing=easing,
            stagger=effective_stagger,
        )
        animations = []
        for element, kids in zip(normalized, cascades, strict=False):
            self._place(
                element, at=at, below=below, beside=beside, align=align, offset=offset, buff=buff
            )
            if kids:
                for kid in kids:
                    animations.append(self.adapter.show_animation(kid.raw, transition, opts))
            else:
                animations.append(self.adapter.show_animation(element.raw, transition, opts))

        self.adapter.play(self.manim, animations, opts)
        self._stage.add(*normalized)
        self._record(
            _action, ", ".join(self._snippet(element) for element in normalized), opts.run_time
        )
        return normalized[0] if len(normalized) == 1 else tuple(normalized)

    def write(self, *elements: Any, **opts: Any) -> Any:
        return self.show(*elements, transition="write", _action="write", **opts)

    #: Container kinds whose children cascade when the container is shown. Kept
    #: to the auto-layout verbs (``column``/``row``) so cascade is opt-in by
    #: choice of container and never silently changes existing scenes.
    _CASCADE_KINDS: ClassVar[frozenset[str]] = frozenset({"column", "row"})

    def _cascade_children(self, element: Element[Any]) -> list[Element[Any]] | None:
        if element.kind in self._CASCADE_KINDS and element.children:
            return list(element.children)
        return None

    # -- richer entrances and emphasis: raise the ceiling past fade/write -----
    def draw_on(self, *elements: Any, **opts: Any) -> Any:
        """Trace an element on, tip-first — the right entrance for a line or arrow."""
        return self.show(*elements, transition="create", _action="draw_on", **opts)

    def pop(self, *elements: Any, **opts: Any) -> Any:
        """Scale an element in from its centre — a livelier arrival than a fade."""
        return self.show(*elements, transition="pop", _action="pop", **opts)

    def typewriter(self, *elements: Any, **opts: Any) -> Any:
        """Reveal text one letter at a time — the classic terminal-typing entrance.

        Best for ``label``/``text``; a non-text element falls back to a write.
        """
        return self.show(*elements, transition="typewriter", _action="typewriter", **opts)

    def recolor(
        self,
        *targets: Any,
        color: str | None = None,
        gradient: str | Sequence[str] | None = None,
        run_time: float | None = None,
        duration: float | None = None,
        easing: str | None = None,
    ) -> Any:
        """Animate a colour change on things already on stage.

        Pass ``color`` for a solid recolour, or ``gradient`` (a preset name or a
        list of colours) to sweep a multi-colour fill across each target.
        """
        normalized = self._normalize_elements(targets)
        if self._enqueue_or_run(
            "recolor",
            lambda: self.recolor(
                *normalized,
                color=color,
                gradient=gradient,
                run_time=run_time,
                duration=duration,
                easing=easing,
            ),
        ):
            return normalized[0] if len(normalized) == 1 else tuple(normalized)

        opts = self._animation_options(
            "emphasize", run_time=run_time, duration=duration, easing=easing
        )
        animations = []
        for element in normalized:
            if gradient is not None:
                animations.append(
                    self.adapter.gradient_animation(
                        element.raw, self._gradient_colors(gradient), opts
                    )
                )
            else:
                animations.append(
                    self.adapter.emphasize_animation(
                        element.raw,
                        color=self.theme.colors.resolve(color or "accent"),
                        opts=opts,
                    )
                )
        self.adapter.play(self.manim, animations, opts)
        self._record("recolor", ", ".join(self._snippet(e) for e in normalized), opts.run_time)
        return normalized[0] if len(normalized) == 1 else tuple(normalized)

    def rainbow(self, *targets: Any, **opts: Any) -> Any:
        """Sweep a rainbow across the targets — pure fun, one word."""
        return self.recolor(*targets, gradient="rainbow", **opts)

    def slide_in(
        self,
        *elements: Any,
        from_: str = "left",
        distance: float = 0.8,
        run_time: float | None = None,
        duration: float | None = None,
        easing: str | None = None,
        stagger: float | None = None,
        **place: Any,
    ) -> Any:
        """Enter sliding from an edge (``from_``: left/right/top/bottom)."""
        vectors = {
            "left": (distance, 0.0),
            "right": (-distance, 0.0),
            "bottom": (0.0, distance),
            "top": (0.0, -distance),
        }
        if from_ not in vectors:
            raise LayoutConflictError(
                f"Unknown slide_in direction: {from_!r}",
                hint="Use 'left', 'right', 'top' or 'bottom'.",
            )
        normalized = self._normalize_elements(elements)
        if self._enqueue_or_run(
            "slide_in",
            lambda: self.slide_in(
                *normalized,
                from_=from_,
                distance=distance,
                run_time=run_time,
                duration=duration,
                easing=easing,
                stagger=stagger,
                **place,
            ),
        ):
            return normalized[0] if len(normalized) == 1 else tuple(normalized)

        opts = self._animation_options(
            "show", run_time=run_time, duration=duration, easing=easing, stagger=stagger
        )
        shift = vectors[from_]
        animations = []
        for element in normalized:
            self._place(element, **place)
            animations.append(self.adapter.slide_in_animation(element.raw, shift, opts))
        self.adapter.play(self.manim, animations, opts)
        self._stage.add(*normalized)
        self._record("slide_in", ", ".join(self._snippet(e) for e in normalized), opts.run_time)
        return normalized[0] if len(normalized) == 1 else tuple(normalized)

    def pulse(
        self,
        *targets: Any,
        color: str | None = None,
        scale: float = 1.18,
        run_time: float | None = None,
        duration: float | None = None,
        easing: str | None = None,
    ) -> Any:
        """A quick swell-and-settle — draw the eye to something already on stage."""
        normalized = self._normalize_elements(targets)
        if self._enqueue_or_run(
            "pulse",
            lambda: self.pulse(
                *normalized,
                color=color,
                scale=scale,
                run_time=run_time,
                duration=duration,
                easing=easing,
            ),
        ):
            return normalized[0] if len(normalized) == 1 else tuple(normalized)

        opts = self._animation_options(
            "emphasize", run_time=run_time, duration=duration, easing=easing
        )
        resolved = self.theme.colors.resolve(color) if color is not None else None
        animations = [
            self.adapter.pulse_animation(e.raw, scale=scale, color=resolved, opts=opts)
            for e in normalized
        ]
        self.adapter.play(self.manim, animations, opts)
        self._record("pulse", ", ".join(self._snippet(e) for e in normalized), opts.run_time)
        return normalized[0] if len(normalized) == 1 else tuple(normalized)

    def counter(
        self,
        value: float = 0,
        *,
        decimals: int = 0,
        at: tuple[float, float] | None = None,
        color: str = "text",
        size: float | str | None = None,
        name: str | None = None,
    ) -> Element[Any]:
        """A live number you can animate with :meth:`count_to`.

        A quantity that ticks up reads as something happening; the same number
        written once is inert. Countable claims ("16 cores", "1000 terms") are
        exactly what benefits.
        """
        style: dict[str, Any] = {"color": self.theme.colors.resolve(color)}
        if size is not None:
            style["font_size"] = self.theme.type.resolve(size)
        raw = self.adapter.make_counter(value, decimals=decimals, style=style)
        element = self._wrap(
            raw, kind="counter", name=name, metadata={"value": value, "decimals": decimals}
        )
        if at is not None:
            self.adapter.place(raw, at=at)
        return element

    def count_to(
        self,
        counter: Element[Any],
        value: float,
        *,
        run_time: float | None = None,
        duration: float | None = None,
        easing: str | None = None,
    ) -> Element[Any]:
        """Animate a :meth:`counter` from its current value up (or down) to ``value``."""
        if self._enqueue_or_run(
            "count_to",
            lambda: self.count_to(
                counter, value, run_time=run_time, duration=duration, easing=easing
            ),
        ):
            return counter

        opts = self._animation_options("morph", run_time=run_time, duration=duration, easing=easing)
        animation = self.adapter.count_animation(counter.raw, value, opts)
        self.adapter.play(self.manim, [animation], opts)
        counter.metadata["value"] = value
        self._record("count_to", f"{self._snippet(counter)} -> {value}", opts.run_time)
        return counter

    def hide(
        self,
        *elements: Any,
        transition: str = "fade",
        run_time: float | None = None,
        duration: float | None = None,
        easing: str | None = None,
    ) -> Any:
        normalized = self._normalize_elements(elements)
        if self._enqueue_or_run(
            "hide",
            lambda: self.hide(
                *normalized,
                transition=transition,
                run_time=run_time,
                duration=duration,
                easing=easing,
            ),
        ):
            return normalized[0] if len(normalized) == 1 else tuple(normalized)

        opts = self._animation_options("hide", run_time=run_time, duration=duration, easing=easing)
        animations = [
            self.adapter.hide_animation(element.raw, transition, opts) for element in normalized
        ]
        self.adapter.play(self.manim, animations, opts)
        self._stage.remove(*normalized)
        self._record(
            "hide", ", ".join(self._snippet(element) for element in normalized), opts.run_time
        )
        return normalized[0] if len(normalized) == 1 else tuple(normalized)

    def morph(
        self,
        element: Element[Any],
        into: str | Element[Any],
        *,
        match: str = "auto",
        run_time: float | None = None,
        duration: float | None = None,
        easing: str | None = None,
    ) -> Element[Any]:
        if self._enqueue_or_run(
            "morph",
            lambda: self.morph(
                element,
                into,
                match=match,
                run_time=run_time,
                duration=duration,
                easing=easing,
            ),
        ):
            return element

        if isinstance(into, Element):
            new_element = into
        elif element.kind.startswith("math"):
            new_element = self.math(into, name=element.name)
        elif element.kind.startswith("title") or element.kind.startswith("text"):
            new_element = self.text(into, name=element.name)
        else:
            raise EasyManimError(
                f"Cannot morph {element.kind!r} from a string.",
                hint="Pass an Element as into= or use a text/math element.",
            )

        opts = self._animation_options("morph", run_time=run_time, duration=duration, easing=easing)

        if hasattr(element.raw, "get_center") and hasattr(new_element.raw, "move_to"):
            new_element.raw.move_to(element.raw.get_center())

        animation = self.adapter.morph_animation(element.raw, new_element.raw, match, opts)
        self.adapter.play(self.manim, [animation], opts)

        survivor = getattr(self.adapter, "morph_survivor", lambda a, b, m: b)(
            element.raw, new_element.raw, match
        )
        element.update_raw(survivor, parts=new_element.parts)
        element.metadata.update(new_element.metadata)
        self._stage.add(element)
        self._record("morph", self._snippet(element), opts.run_time)
        return element

    def swap(self, old: Element[Any], new: str | Element[Any], **opts: Any) -> Element[Any]:
        return self.morph(old, new, **opts)

    def highlight(
        self,
        *targets: Any,
        color: str = "accent",
        mode: str = "box",
        run_time: float | None = None,
        duration: float | None = None,
        easing: str | None = None,
    ) -> Any:
        normalized = self._normalize_elements(targets)
        if self._enqueue_or_run(
            "highlight",
            lambda: self.highlight(
                *normalized,
                color=color,
                mode=mode,
                run_time=run_time,
                duration=duration,
                easing=easing,
            ),
        ):
            return normalized[0] if len(normalized) == 1 else tuple(normalized)

        opts = self._animation_options(
            "emphasize", run_time=run_time, duration=duration, easing=easing
        )
        animations = [
            self.adapter.highlight_animation(
                element.raw,
                color=self.theme.colors.resolve(color),
                mode=mode,
                opts=opts,
            )
            for element in normalized
        ]
        self.adapter.play(self.manim, animations, opts)
        self._record(
            "highlight", ", ".join(self._snippet(element) for element in normalized), opts.run_time
        )
        return normalized[0] if len(normalized) == 1 else tuple(normalized)

    def emphasize(
        self,
        *targets: Any,
        color: str = "warning",
        run_time: float | None = None,
        duration: float | None = None,
        easing: str | None = None,
    ) -> Any:
        normalized = self._normalize_elements(targets)
        if self._enqueue_or_run(
            "emphasize",
            lambda: self.emphasize(
                *normalized,
                color=color,
                run_time=run_time,
                duration=duration,
                easing=easing,
            ),
        ):
            return normalized[0] if len(normalized) == 1 else tuple(normalized)

        opts = self._animation_options(
            "emphasize", run_time=run_time, duration=duration, easing=easing
        )
        animations = [
            self.adapter.emphasize_animation(
                element.raw,
                color=self.theme.colors.resolve(color),
                opts=opts,
            )
            for element in normalized
        ]
        self.adapter.play(self.manim, animations, opts)
        self._record(
            "emphasize", ", ".join(self._snippet(element) for element in normalized), opts.run_time
        )
        return normalized[0] if len(normalized) == 1 else tuple(normalized)

    def reset(self, *targets: Any, **opts: Any) -> Any:
        """Resets the style of targets by emphasizing them to the default text color."""
        return self.emphasize(*targets, color="text", **opts)

    def reveal(self, target: Any, *, by: str = "row", stagger: float = 0.35, **opts: Any) -> Any:
        """Reveals structured elements progressively."""
        if getattr(target, "kind", None) == "triangle" and by == "row":
            r = 0
            rows = []
            while f"row_{r}" in target.parts:
                rows.append(target.row(r))
                r += 1
            return self.show(*rows, stagger=stagger, **opts)
        return self.show(target, stagger=stagger, **opts)

    # -- motion primitives: the shared verbs data-structure ops compose from --
    def swap_slots(
        self,
        a: Element[Any],
        b: Element[Any],
        *,
        run_time: float | None = None,
        easing: str | None = None,
    ) -> None:
        """Two elements exchange positions along arcs."""
        opts = self._animation_options("morph", run_time=run_time, easing=easing)
        anims = self.adapter.swap_animations(a.raw, b.raw, opts)
        self.adapter.play(self.manim, anims, opts)
        self._record("swap", f"{self._snippet(a)} <-> {self._snippet(b)}", opts.run_time)

    def open_gap(
        self,
        elements: Any,
        vector: Any,
        *,
        run_time: float | None = None,
        easing: str | None = None,
    ) -> None:
        """Shift one or more elements by ``vector`` (to make or close room)."""
        targets = elements if isinstance(elements, (list, tuple)) else [elements]
        opts = self._animation_options("show", run_time=run_time, easing=easing)
        anims = [self.adapter.shift_animation(el.raw, vector, opts) for el in targets]
        if anims:
            self.adapter.play(self.manim, anims, opts)
        self._record("shift", f"{len(anims)} element(s)", opts.run_time)

    def relabel(
        self,
        element: Element[Any],
        text: Any,
        *,
        run_time: float | None = None,
        easing: str | None = None,
    ) -> Element[Any]:
        """Morph an element's text to a new value in place."""
        opts = self._animation_options("morph", run_time=run_time, easing=easing)
        anim = self.adapter.relabel_animation(element.raw, str(text), self.theme.colors.text, opts)
        self.adapter.play(self.manim, [anim], opts)
        element.metadata["text"] = str(text)
        self._record("relabel", str(text), opts.run_time)
        return element

    def connect(
        self,
        source: Element[Any],
        target: Element[Any],
        *,
        color: str = "muted",
        width: float | None = None,
        buff: float | None = None,
        tip_length: float | None = None,
        name: str | None = None,
    ) -> Element[Any]:
        """The primary join: an arrow anchored to two elements' boundaries.

        Shares ``theme.arrows`` — and the very same constructor — with
        ``arrow``, so a connected arrow and a free one are indistinguishable.
        Prefer this over hand-computing endpoints with ``.at()``; the boundary
        is found for you and stays correct if either element moves.
        """
        style = self.theme.arrows
        raw = self.adapter.make_connector(
            source.raw,
            target.raw,
            color=self.theme.colors.resolve(color),
            width=style.stroke_width if width is None else width,
            buff=style.buff if buff is None else buff,
            tip_length=style.tip_length if tip_length is None else tip_length,
        )
        return self._wrap(
            raw, kind="connector", name=name, metadata={"source": source, "target": target}
        )

    # -- linear-algebra verbs -----------------------------------------------
    def plane(
        self,
        *,
        x_range: Sequence[float] = (-8, 8, 1),
        y_range: Sequence[float] = (-5, 5, 1),
        name: str | None = "plane",
    ) -> Element[Any]:
        """A coordinate grid that fills the frame (not scaled to fit)."""
        raw = self.adapter.make_number_plane(
            list(x_range),
            list(y_range),
            line_color=self.theme.colors.muted,
            axis_color=self.theme.colors.text,
        )
        return self._wrap(raw, kind="plane", name=name, metadata={"no_fit": True})

    def basis(
        self, *, i_color: str = "success", j_color: str = "danger"
    ) -> tuple[Element[Any], Element[Any]]:
        """The two basis vectors i-hat (right) and j-hat (up)."""
        i_hat = self.vector([1, 0], color=i_color, name="i_hat")
        j_hat = self.vector([0, 1], color=j_color, name="j_hat")
        return i_hat, j_hat

    def transform_space(
        self,
        matrix: Sequence[Sequence[float]],
        *elements: Element[Any],
        run_time: float = 2.5,
        easing: str = "camera",
    ) -> None:
        """Warp space (grid + vectors) under a 2x2 matrix.

        Vectors keep crisp arrowheads by morphing to their image; the grid and
        anything else is warped point-wise with the matrix.
        """
        (a, b), (c, d) = matrix
        opts = self._animation_options("show", run_time=run_time, easing=easing)
        anims: list[Any] = []
        updates: list[tuple[Element[Any], Any, list[float]]] = []
        for el in elements:
            direction = el.metadata.get("direction")
            if direction is not None:
                x, y = direction[0], direction[1]
                new_dir = [a * x + b * y, c * x + d * y, 0]
                new_raw = self.adapter.make_vector(
                    new_dir, color=el.metadata.get("color", self.theme.colors.accent)
                )
                anims.append(self.adapter.morph_animation(el.raw, new_raw, "replace", opts))
                updates.append((el, new_raw, new_dir))
            else:
                anims.append(self.adapter.apply_matrix_animation(el.raw, matrix, opts))
        self.adapter.play(self.manim, anims, opts)
        for el, new_raw, new_dir in updates:
            el.update_raw(new_raw)
            el.metadata["direction"] = new_dir
        self._record("transform_space", f"det={a * d - b * c:.2f}", opts.run_time)

    def dim(
        self,
        *targets: Any,
        amount: float = 0.45,
        run_time: float | None = None,
        duration: float | None = None,
        easing: str | None = None,
    ) -> Any:
        normalized = self._normalize_elements(targets)
        if self._enqueue_or_run(
            "dim",
            lambda: self.dim(
                *normalized, amount=amount, run_time=run_time, duration=duration, easing=easing
            ),
        ):
            return normalized[0] if len(normalized) == 1 else tuple(normalized)

        opts = self._animation_options(
            "emphasize", run_time=run_time, duration=duration, easing=easing
        )
        animations = [
            self.adapter.dim_animation(element.raw, amount=amount, opts=opts)
            for element in normalized
        ]
        self.adapter.play(self.manim, animations, opts)
        self._record(
            "dim", ", ".join(self._snippet(element) for element in normalized), opts.run_time
        )
        return normalized[0] if len(normalized) == 1 else tuple(normalized)

    @staticmethod
    def _holds(container: Element[Any], target: Element[Any]) -> bool:
        """Whether ``target`` is ``container`` or lives somewhere inside it.

        Identity is the raw mobject, not the element id: indexing a container
        (``diagram["cache"]``) hands back a freshly wrapped part whose id is
        its own, while the mobject underneath is shared with the child.
        """
        if container.raw is target.raw:
            return True
        if container.id is not None and container.id == target.id:
            return True
        return any(Scene._holds(child, target) for child in container.children)

    def dim_except(
        self,
        targets: Element[Any] | Sequence[Element[Any]],
        *,
        amount: float = 0.55,
        **opts: Any,
    ) -> None:
        kept = self._normalize_elements([targets])
        keep_raws = {id(target.raw) for target in kept}

        def dim_tree(element: Element[Any]) -> None:
            if id(element.raw) in keep_raws:
                return
            # Keeping one node of a staged group means dimming that group's
            # *other* children — dimming the group wholesale would darken the
            # very thing being spotlit, which is what a container-level id
            # comparison does.
            if element.children and any(self._holds(element, target) for target in kept):
                for child in element.children:
                    dim_tree(child)
                return
            self.dim(element, amount=amount, **opts)

        for element in self._stage.all():
            dim_tree(element)

    def focus(
        self,
        *targets: Any,
        margin: float | None = None,
        run_time: float | None = None,
        duration: float | None = None,
        easing: str | None = None,
    ) -> Any:
        normalized = self._normalize_elements(targets)
        if self._enqueue_or_run(
            "focus",
            lambda: self.focus(
                *normalized,
                margin=margin,
                run_time=run_time,
                duration=duration,
                easing=easing,
            ),
        ):
            return normalized[0] if len(normalized) == 1 else tuple(normalized)
        opts = self._animation_options("show", run_time=run_time, duration=duration, easing=easing)
        animations = [
            self.adapter.focus_animation(
                self.manim,
                element.raw,
                margin=self.theme.spacing.md if margin is None else margin,
                opts=opts,
            )
            for element in normalized
        ]
        self.adapter.play(self.manim, animations, opts)
        self._record(
            "focus", ", ".join(self._snippet(element) for element in normalized), opts.run_time
        )
        return normalized[0] if len(normalized) == 1 else tuple(normalized)

    # -- camera verbs: the difference between a slide deck and a film ---------
    def zoom(self, *targets: Any, margin: float | None = None, **opts: Any) -> Any:
        """Fly the camera in on targets. Pair with ``pull_back`` to return.

        A tighter cousin of ``focus``: same camera move, framed closer, and
        named for what authors reach for. Camera state persists until
        ``pull_back`` — everything animated meanwhile happens in close-up.
        """
        return self.focus(
            *targets, margin=self.theme.spacing.sm if margin is None else margin, **opts
        )

    def pan_to(
        self,
        target: Any,
        *,
        run_time: float | None = None,
        duration: float | None = None,
        easing: str | None = None,
    ) -> Any:
        """Glide the camera to centre on a target without changing zoom."""
        normalized = self._normalize_elements([target])
        if self._enqueue_or_run(
            "pan_to",
            lambda: self.pan_to(
                normalized[0], run_time=run_time, duration=duration, easing=easing
            ),
        ):
            return normalized[0]
        opts = self._animation_options("show", run_time=run_time, duration=duration, easing=easing)
        animation = self.adapter.camera_pan_animation(self.manim, normalized[0].raw, opts)
        self.adapter.play(self.manim, [animation], opts)
        self._record("pan_to", self._snippet(normalized[0]), opts.run_time)
        return normalized[0]

    def pull_back(
        self,
        *,
        run_time: float | None = None,
        duration: float | None = None,
        easing: str | None = None,
    ) -> None:
        """Return the camera to the full default frame after ``zoom``/``pan_to``."""
        if self._enqueue_or_run(
            "pull_back",
            lambda: self.pull_back(run_time=run_time, duration=duration, easing=easing),
        ):
            return
        opts = self._animation_options("show", run_time=run_time, duration=duration, easing=easing)
        animation = self.adapter.camera_reset_animation(self.manim, opts)
        if animation is not None:
            self.adapter.play(self.manim, [animation], opts)
        self._record("pull_back", "camera reset", opts.run_time)

    def clear_stage(
        self,
        *,
        keep: Sequence[Element[Any] | str] = (),
        transition: str = "fade",
        **opts: Any,
    ) -> None:
        targets = self._stage.without(keep)
        if targets:
            self.hide(*targets, transition=transition, **opts)

    def wait(self, duration: float | str | None = None) -> None:
        if duration is None:
            resolved = self.theme.timing.wait
        elif isinstance(duration, str):
            if duration == "read":
                if self._current_caption is not None and self._current_caption.metadata.get("tex"):
                    resolved = self.estimate_speech(self._current_caption.metadata["tex"])
                else:
                    resolved = 2.0
            else:
                named = {"beat": self.theme.timing.wait, "pause": 0.8}
                resolved = named.get(duration, self.theme.timing.wait)
        else:
            resolved = float(duration)
        # Holds are relative: one theme knob retimes a whole film for narration.
        resolved *= self.theme.timing.pace
        self.adapter.wait(self.manim, resolved)
        self._record("wait", "wait", resolved)

    # -- narration: the framework owns the clock speech and visuals share -----
    def estimate_speech(self, text: str) -> float:
        """Seconds a narration line takes to speak, from its word count.

        The same estimate feeds ``beat(say=...)``, ``narrate`` and
        ``wait("read")``, so 'hold as long as the sentence' means one thing
        everywhere. Tune globally with ``theme.timing.speech_rate``.
        """
        words = len(text.split())
        rate = max(0.5, self.theme.timing.speech_rate)
        return max(1.2, words / rate)

    def _elapsed(self) -> float:
        """Seconds of scene elapsed so far — the running narration clock."""
        return sum(entry.duration for entry in self._plan)

    def _hold(self, seconds: float) -> None:
        if seconds <= 0:
            return
        self.adapter.wait(self.manim, seconds)
        self._record("wait", "narration hold", seconds)

    def _add_cue(self, text: str, start: float, duration: float) -> None:
        self._narration.append(NarrationCue(text=text, start=start, duration=duration))

    def sync(self, alignment: Any) -> None:
        """Attach word-level audio timings so ``beat(say=...)`` uses real time.

        ``alignment`` is a path to a word-timestamp JSON (Whisper verbose
        output, or a flat ``[{"word", "start", "end"}, ...]`` list) or the
        already-parsed data. From this call on, every beat with a matched
        ``say=`` line holds until that line *actually ends in the audio* —
        including any leading silence — instead of using the word-count
        estimate. Unmatched lines fall back to the estimate, so a partial
        transcript degrades gracefully.
        """
        from .alignment import NarrationAlignment

        self._alignment = NarrationAlignment.load(alignment)

    def _resolve_beat_narration(self, text: str, start: float) -> None:
        """Ensure a ``beat(say=...)`` lasts at least as long as its spoken line."""
        if self._alignment is not None:
            span = self._alignment.span_for(text)
            if span is not None:
                # Hold until the line ends on the *audio* clock: real duration,
                # and any silence before the line is absorbed automatically.
                self._hold(span.end - self._elapsed())
                self._add_cue(text, span.start, span.duration)
                return
        spoken = self.estimate_speech(text)
        elapsed_in_beat = self._elapsed() - start
        self._hold(spoken - elapsed_in_beat)
        self._add_cue(text, start, spoken)

    @property
    def narration(self) -> list[NarrationCue]:
        """Every spoken cue with an absolute timestamp, in scene order.

        An audio pass reads this instead of reconstructing beat timings by hand:
        the visuals and the voice already agree on the clock.
        """
        return list(self._narration)

    def narrate(
        self,
        text: str,
        *,
        at: str = "bottom",
        buff: str | float = "lg",
        **style: Any,
    ) -> Element[Any]:
        """Show one managed caption, backed by a timed narration cue.

        The single-caption discipline (previous line auto-cleared) plus the
        spoken-length hold, in one call — so on-screen prose is a caption with a
        voice behind it, not a wall of labels. The visual holds for exactly as
        long as the line takes to say.
        """
        caption = self.caption(text, **style)
        start = self._elapsed()
        if self._alignment is not None:
            span = self._alignment.span_for(text)
            if span is not None:
                self._hold(span.end - self._elapsed())
                self._add_cue(text, span.start, span.duration)
                return caption
        spoken = self.estimate_speech(text)
        self._hold(spoken)
        self._add_cue(text, start, spoken)
        return caption

    def _manim_wait(self, duration: float) -> None:
        """Call Manim's wait method if available."""
        if _ManimSceneBase is not object:
            super().wait(duration)

    def beat(self, label: str | None = None, *, say: str | None = None, **defaults: Any) -> Beat:
        return Beat(self, label, say=say, **defaults)

    @contextmanager
    def section(
        self,
        title: str | None = None,
        *,
        clear: bool = True,
        keep: Sequence[Element[Any] | str] = (),
    ) -> Iterator[None]:
        section_title: Element[Any] | None = None
        if clear:
            self.clear_stage()
        if title:
            section_title = self.title(title)
        try:
            yield
        finally:
            if clear:
                final_keep: tuple[Element[Any] | str, ...]
                final_keep = tuple(keep) if section_title is None else (*keep, section_title)
                self.clear_stage(keep=final_keep)
                self._current_title = None

    @contextmanager
    def theme_scope(self, theme: Theme | None = None, **updates: Any) -> Iterator[Theme]:
        original = self.theme
        derived = theme if theme is not None else self.theme.with_(**updates)
        if updates and theme is not None:
            derived = derived.with_(**updates)
        self.theme = derived
        self._theme_stack.append(derived)
        self._apply_canvas(derived)
        try:
            yield derived
        finally:
            self._theme_stack.pop()
            self.theme = original
            self._apply_canvas(original)

    def play_raw(self, *animations: Any, run_time: float | None = None, **opts: Any) -> None:
        play = getattr(self.manim, "play", None)
        if not callable(play):
            raise ManimAdapterError("Raw Manim play is unavailable in dry-run mode.")
        if run_time is not None:
            opts["run_time"] = run_time
        play(*animations, **opts)
        self._record("raw", "raw Manim animation", run_time or self.theme.timing.show)

    def use_template(self, name: str, **kwargs: Any) -> Any:
        template_fn = registry.resolve("templates", name)
        return template_fn(self, **kwargs)

    def __getattr__(self, name: str) -> Any:
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(name)
        registry.load_entry_points()
        if name in registry.elements:
            return lambda *args, **kwargs: registry.elements[name](self, *args, **kwargs)
        if name in registry.actions:
            return lambda *args, **kwargs: registry.actions[name](self, *args, **kwargs)
        # Leading-underscore lookups are internal probes (Manim and our own
        # machinery); only author-facing names earn the suggestion treatment.
        if name.startswith("_"):
            raise AttributeError(name)
        import difflib

        from .errors import UnknownActionError

        candidates = sorted(
            {attr for attr in dir(type(self)) if not attr.startswith("_")}
            | set(registry.elements)
            | set(registry.actions)
        )
        raise UnknownActionError(
            f"Unknown scene verb or element: {name!r}",
            did_you_mean=difflib.get_close_matches(name, candidates, n=3),
            hint="Run `easy prompt` for the full API card.",
        )
