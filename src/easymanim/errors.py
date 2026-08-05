"""Framework-level exceptions.

The goal is to fail in EasyManim vocabulary before Manim internals leak into
ordinary authoring mistakes. Original Manim exceptions should still be visible
when users opt into renderer debugging.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any


class EasyManimError(Exception):
    """Base class for all framework-facing errors."""

    def __init__(
        self,
        message: str,
        *,
        hint: str | None = None,
        context: str | None = None,
        did_you_mean: Sequence[str] | None = None,
    ) -> None:
        self.message = message
        self.hint = hint
        self.context = context
        self.did_you_mean = list(did_you_mean or [])
        super().__init__(self._format())

    def _format(self) -> str:
        chunks = [self.message]
        if self.context:
            chunks.append(f"\nContext: {self.context}")
        if self.did_you_mean:
            chunks.append(f"\nDid you mean: {', '.join(self.did_you_mean)}?")
        if self.hint:
            chunks.append(f"\nTry: {self.hint}")
        return "".join(chunks)

    def to_dict(self) -> dict[str, Any]:
        """Machine-readable form, consumed by ``easy check --json``.

        Stable keys so an LLM (or CI) can self-correct from structured
        diagnostics instead of parsing prose.
        """
        return {
            "error": type(self).__name__,
            "message": self.message,
            "context": self.context,
            "hint": self.hint,
            "did_you_mean": self.did_you_mean,
        }


class UnknownElementError(EasyManimError):
    """Raised when an element id, name, or part cannot be resolved."""


class UnknownActionError(UnknownElementError, AttributeError):
    """Raised when a scene verb or element name cannot be resolved.

    Doubles as ``AttributeError`` so defensive ``getattr``/``hasattr`` probes
    (Manim runs many against the scene) keep their normal semantics, while
    ``easy check`` still reports the failure in EasyManim vocabulary — with
    suggestions, since a mistyped verb is the most common authoring error.
    """


class ElementNotOnStageError(EasyManimError):
    """Raised when an action requires a staged element but it is absent."""


class LayoutConflictError(EasyManimError):
    """Raised when placement options are contradictory."""


class EquationMatchError(EasyManimError):
    """Raised when a requested equation part or transform match cannot be found."""


class PluginRegistrationError(EasyManimError):
    """Raised when extension registration fails."""


class ManimAdapterError(EasyManimError):
    """Raised when the installed Manim version or adapter behavior is unsupported."""


class LayoutOverflowError(EasyManimError):
    """Raised when content spills out of its container, or off the frame.

    Detected without rendering, so 'the box does not bound its text' becomes a
    check that fails in CI rather than something a reviewer has to spot.
    """
