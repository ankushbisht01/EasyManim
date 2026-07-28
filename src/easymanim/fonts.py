"""Deterministic fonts: registration, and a warning when one is missing.

The scene layer resolves fonts from whatever is installed on the machine. That
works until it doesn't: on a box without the requested face, Pango silently
substitutes another and the render quietly looks wrong, with no error. Two
things fix that here:

* **Registration** — any font files dropped in ``assets/fonts/`` are registered
  with Manim/Pango at import, so a project can *bundle* its faces and render
  identically everywhere. (The directory ships empty; add ``.ttf``/``.otf``
  files to make a theme's fonts travel with the code.)
* **A warning** — when a theme names a font that is not available and not a
  generic family, we say so once, instead of letting the substitution pass
  unnoticed.
"""

from __future__ import annotations

import warnings
from functools import lru_cache
from pathlib import Path

#: Generic Pango families that resolve on every platform — never warned about.
_GENERIC = {"sans-serif", "serif", "monospace", "system-ui", "cursive", "fantasy"}

_ASSETS = Path(__file__).parent / "assets" / "fonts"

_warned: set[str] = set()


@lru_cache(maxsize=1)
def available_fonts() -> frozenset[str]:
    """Font family names Pango can see, lower-cased. Empty if unknowable."""
    try:
        import manimpango

        return frozenset(name.lower() for name in manimpango.list_fonts())
    except Exception:  # pragma: no cover - manimpango missing or headless
        return frozenset()


@lru_cache(maxsize=1)
def register_bundled_fonts() -> tuple[str, ...]:
    """Register every font file in ``assets/fonts`` with Manim. Idempotent.

    Returns the file names registered, so callers can log what travelled with
    the package. A no-op — but not an error — when the directory is empty or
    Manim is not importable.
    """
    registered: list[str] = []
    if not _ASSETS.is_dir():
        return ()
    try:
        import manim
    except Exception:  # pragma: no cover - Manim not installed
        return ()
    register = getattr(manim, "register_font", None)
    if register is None:  # pragma: no cover - very old Manim
        return ()
    for path in sorted(_ASSETS.glob("*")):
        if path.suffix.lower() not in (".ttf", ".otf"):
            continue
        try:
            # register_font is a context manager in Manim CE; entering it is
            # enough to make the face resolvable for the process.
            register(str(path)).__enter__()
            registered.append(path.name)
        except Exception:  # pragma: no cover - malformed font file
            continue
    available_fonts.cache_clear()
    return tuple(registered)


def is_available(font: str | None) -> bool:
    """True if ``font`` will resolve (generic families and unknowables pass)."""
    if not font or font.lower() in _GENERIC:
        return True
    known = available_fonts()
    if not known:  # can't tell — don't cry wolf
        return True
    return font.lower() in known


def warn_if_missing(*fonts: str | None) -> None:
    """Warn once per font that names an unavailable, non-generic face."""
    for font in fonts:
        if not font or font in _warned or is_available(font):
            continue
        _warned.add(font)
        warnings.warn(
            f"Font {font!r} is not available; Pango will substitute another and "
            f"the render may look wrong. Bundle it in easymanim/assets/fonts/ for "
            f"reproducible output.",
            stacklevel=2,
        )
