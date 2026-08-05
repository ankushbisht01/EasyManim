"""Typed theme defaults for EasyManim."""

from __future__ import annotations

from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field, replace
from typing import TYPE_CHECKING, Any

from .errors import UnknownElementError

if TYPE_CHECKING:
    # `Self` lands in typing only on 3.11+. Every use here is an annotation,
    # which `from __future__ import annotations` keeps as a string at runtime,
    # so importing it under TYPE_CHECKING keeps 3.10 working with no extra dep.
    from typing import Self


def _merge_dataclass(instance: Any, updates: Mapping[str, Any] | None) -> Any:
    if not updates:
        return instance

    allowed = set(instance.__dataclass_fields__)  # type: ignore[attr-defined]
    unknown = set(updates) - allowed
    if unknown:
        names = ", ".join(sorted(unknown))
        raise UnknownElementError(
            f"Unknown theme field: {names}",
            hint=f"Use one of: {', '.join(sorted(allowed))}",
        )
    return replace(instance, **dict(updates))


@dataclass(frozen=True)
class CanvasConfig:
    background: str = "#101214"
    frame_width: float = 14.222
    frame_height: float = 8.0


@dataclass(frozen=True)
class ColorScale:
    text: str = "#F4F4F5"
    muted: str = "#9CA3AF"
    accent: str = "#4DA3FF"
    success: str = "#34D399"
    warning: str = "#FBBF24"
    danger: str = "#F87171"
    surface: str = "#1C1F24"
    #: Extra, user-named colours. Register your own semantic names with
    #: ``theme.with_colors(lavender="#B57EDC", coral="#FF6F61")`` and then use
    #: them anywhere a colour is accepted — ``label(color="coral")``.
    palette: Mapping[str, str] = field(default_factory=dict)

    #: The built-in semantic slots (as opposed to the free-form ``palette``).
    _NAMED = ("text", "muted", "accent", "success", "warning", "danger", "surface")

    def resolve(self, color: str) -> str:
        """A colour name → its value. Order: built-in slot, then custom
        ``palette``, then passthrough (a raw hex or a colour Manim knows)."""
        if color in self._NAMED:
            return str(getattr(self, color))
        if color in self.palette:
            return self.palette[color]
        return color


@dataclass(frozen=True)
class TimingScale:
    show: float = 0.45
    write: float = 0.75
    morph: float = 0.90
    hide: float = 0.35
    emphasize: float = 0.50
    wait: float = 0.40
    stagger: float = 0.08
    #: Multiplies every explicit ``Scene.wait``. Raise it when a scene will be
    #: narrated over, so each beat sits long enough for a sentence to land,
    #: without editing a single duration in the scene body. A ``beat(say=...)``
    #: sizes its own hold instead, so pace can stay 1.0 when narration drives it.
    pace: float = 1.0
    #: Words per second used to estimate how long a narration cue takes to
    #: speak (~156 wpm). Drives ``beat(say=...)``, ``narrate``, ``wait("read")``.
    speech_rate: float = 2.6

    def for_action(self, action: str) -> float:
        return float(getattr(self, action, self.show))


@dataclass(frozen=True)
class TypeScale:
    """Named font sizes plus the spacing knobs that make text read evenly.

    Any verb that takes ``size=`` accepts either a token from here or a raw
    number. ``tracking`` (letter spacing) and ``leading`` (line spacing) are
    the typographic controls the scene layer previously lacked entirely — the
    reason ragged, uneven-looking text could only be fixed by eye.
    """

    title: float = 42
    heading: float = 28
    body: float = 22
    note: float = 18
    small: float = 15
    #: Extra space between letters, in scene units. 0 leaves the font's own
    #: metrics untouched; a small positive value opens up a face that reads
    #: cramped. Applied to ``Text`` only (math sets its own spacing).
    tracking: float = 0.0
    #: Multiple of the natural line height for multi-line text. 1.0 is the
    #: font default; ~1.15 gives prose a bit of air.
    leading: float = 1.0

    #: Fields that name a size, as opposed to a spacing knob. Only these are
    #: valid ``size=`` tokens.
    _SIZE_TOKENS = ("title", "heading", "body", "note", "small")

    def resolve(self, value: str | float | int) -> float:
        if isinstance(value, str):
            if value not in self._SIZE_TOKENS:
                raise UnknownElementError(
                    f"Unknown text size token: {value}",
                    hint=f"Use one of: {', '.join(self._SIZE_TOKENS)}, or a number.",
                )
            return float(getattr(self, value))
        return float(value)


#: A vivid seven-stop rainbow, reused by ``gradient="rainbow"`` and ``rainbow()``.
RAINBOW: tuple[str, ...] = (
    "#FF3B30",
    "#FF9500",
    "#FFCC00",
    "#34C759",
    "#0A84FF",
    "#5E5CE6",
    "#BF5AF2",
)

#: Named gradients you can drop in anywhere a ``gradient=`` is accepted, so a
#: fun multi-colour fill is one word instead of a hand-picked colour list.
GRADIENTS: dict[str, tuple[str, ...]] = {
    "rainbow": RAINBOW,
    "fire": ("#FDE047", "#F97316", "#DC2626"),
    "ocean": ("#67E8F9", "#3B82F6", "#1E3A8A"),
    "sunset": ("#FDE68A", "#FB7185", "#7C3AED"),
    "mint": ("#A7F3D0", "#34D399", "#059669"),
    "candy": ("#F9A8D4", "#C084FC", "#818CF8"),
}


def resolve_gradient(spec: str | Sequence[str]) -> tuple[str, ...]:
    """A gradient spec → a tuple of colour stops.

    ``spec`` is either a preset name (``"rainbow"``, ``"fire"``, ``"ocean"``,
    ``"sunset"``, ``"mint"``, ``"candy"``) or an explicit sequence of colours
    (each a theme name, a custom palette name, or a hex value).
    """
    if isinstance(spec, str):
        if spec not in GRADIENTS:
            raise UnknownElementError(
                f"Unknown gradient: {spec!r}",
                hint=f"Use one of: {', '.join(GRADIENTS)}, or a list of colours.",
            )
        return GRADIENTS[spec]
    return tuple(spec)


@dataclass(frozen=True)
class ArrowStyle:
    """One description of what every arrow in a scene looks like.

    ``tip_length`` is **absolute**, in scene units — not a fraction of the
    arrow's length. A length-relative tip is exactly why a short arrow and a
    long arrow, drawn side by side, grow visibly different heads; pinning the
    size here makes all arrows identical by construction.
    """

    tip_length: float = 0.24
    stroke_width: float = 4.0
    buff: float = 0.1


@dataclass(frozen=True)
class EasingScale:
    default: str = "ease_out_cubic"
    morph: str = "ease_in_out_cubic"
    camera: str = "ease_in_out_sine"

    def for_action(self, action: str) -> str:
        return str(getattr(self, action, self.default))


@dataclass(frozen=True)
class SpacingScale:
    xs: float = 0.12
    sm: float = 0.25
    md: float = 0.40
    lg: float = 0.70
    section: float = 1.10

    def resolve(self, value: str | float | int) -> float:
        if isinstance(value, str):
            if not hasattr(self, value):
                raise UnknownElementError(
                    f"Unknown spacing token: {value}",
                    hint="Use xs, sm, md, lg, section, or a numeric value.",
                )
            return float(getattr(self, value))
        return float(value)


@dataclass(frozen=True)
class ZOrderScale:
    background: int = -100
    content: int = 0
    overlay: int = 50
    annotation: int = 100


@dataclass(frozen=True)
class Theme:
    """Visual and temporal defaults.

    Themes are immutable. Use ``with_`` to derive local variants instead of
    mutating shared global state.
    """

    canvas: CanvasConfig = CanvasConfig()
    colors: ColorScale = ColorScale()
    timing: TimingScale = TimingScale()
    easing: EasingScale = EasingScale()
    spacing: SpacingScale = SpacingScale()
    type: TypeScale = TypeScale()
    arrows: ArrowStyle = ArrowStyle()
    z: ZOrderScale = ZOrderScale()
    font: str | None = None
    #: Face for anything the machine says — terminals, code, addresses. The
    #: generic Pango family resolves on every platform. Reserve it for machine
    #: speech; monospace read as body text is what looks "unevenly spaced".
    mono_font: str = "monospace"

    @classmethod
    def dark(cls) -> Self:
        return cls()

    @classmethod
    def light(cls) -> Self:
        return cls(
            canvas=CanvasConfig(background="#FAFAF7"),
            colors=ColorScale(
                text="#1F2933",
                muted="#637083",
                accent="#005F73",
                success="#1A7F37",
                warning="#B7791F",
                danger="#C62828",
                surface="#FFFFFF",
            ),
        )

    @classmethod
    def dracula(cls) -> Self:
        return cls(
            canvas=CanvasConfig(background="#282a36"),
            colors=ColorScale(
                text="#f8f8f2",
                muted="#6272a4",
                accent="#8be9fd",
                success="#50fa7b",
                warning="#f1fa8c",
                danger="#ff5555",
                surface="#44475a",
            ),
        )

    @classmethod
    def monokai(cls) -> Self:
        return cls(
            canvas=CanvasConfig(background="#272822"),
            colors=ColorScale(
                text="#f8f8f2",
                muted="#75715e",
                accent="#66d9ef",
                success="#a6e22e",
                warning="#e6db74",
                danger="#f92672",
                surface="#3e3d32",
            ),
        )

    @classmethod
    def solarized_light(cls) -> Self:
        return cls(
            canvas=CanvasConfig(background="#fdf6e3"),
            colors=ColorScale(
                text="#657b83",
                muted="#93a1a1",
                accent="#268bd2",
                success="#859900",
                warning="#b58900",
                danger="#dc322f",
                surface="#eee8d5",
            ),
        )

    def with_(
        self,
        *,
        canvas: Mapping[str, Any] | None = None,
        colors: Mapping[str, Any] | None = None,
        timing: Mapping[str, Any] | None = None,
        easing: Mapping[str, Any] | None = None,
        spacing: Mapping[str, Any] | None = None,
        type: Mapping[str, Any] | None = None,
        arrows: Mapping[str, Any] | None = None,
        z: Mapping[str, Any] | None = None,
        font: str | None = None,
        mono_font: str | None = None,
    ) -> Self:
        return replace(
            self,
            canvas=_merge_dataclass(self.canvas, canvas),
            colors=_merge_dataclass(self.colors, colors),
            timing=_merge_dataclass(self.timing, timing),
            easing=_merge_dataclass(self.easing, easing),
            spacing=_merge_dataclass(self.spacing, spacing),
            type=_merge_dataclass(self.type, type),
            arrows=_merge_dataclass(self.arrows, arrows),
            z=_merge_dataclass(self.z, z),
            font=self.font if font is None else font,
            mono_font=self.mono_font if mono_font is None else mono_font,
        )

    def with_colors(self, **named: str) -> Self:
        """Derive a theme with extra named colours added to the palette.

        Merges (rather than replaces), so several calls accumulate::

            theme = Theme.dark().with_colors(lavender="#B57EDC", coral="#FF6F61")
            scene.label("hi", color="coral")   # now valid everywhere
        """
        merged = {**self.colors.palette, **named}
        return self.with_(colors={"palette": merged})

    @contextmanager
    def override(self, **updates: Any) -> Iterator[Theme]:
        """Yield a derived theme for the duration of the block.

        .. note::

            This is a *pure derivation* helper. It does **not** install the
            theme on any scene. Use ``scene.theme_scope(...)`` to temporarily
            change a scene's active theme.
        """

        yield self.with_(**updates)

    def duration(self, action: str, explicit: float | None = None) -> float:
        return self.timing.for_action(action) if explicit is None else float(explicit)

    def easing_name(self, action: str, explicit: str | None = None) -> str:
        return self.easing.for_action(action) if explicit is None else explicit

    def describe(self) -> dict[str, Any]:
        return asdict(self)
