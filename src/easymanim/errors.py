"""Framework-level exceptions.

The goal is to fail in EasyManim vocabulary before Manim internals leak into
ordinary authoring mistakes. Original Manim exceptions should still be visible
when users opt into renderer debugging.
"""

from __future__ import annotations


class EasyManimError(Exception):
    """Base class for all framework-facing errors."""

    def __init__(
        self,
        message: str,
        *,
        hint: str | None = None,
        context: str | None = None,
    ) -> None:
        self.message = message
        self.hint = hint
        self.context = context
        super().__init__(self._format())

    def _format(self) -> str:
        chunks = [self.message]
        if self.context:
            chunks.append(f"\nContext: {self.context}")
        if self.hint:
            chunks.append(f"\nTry: {self.hint}")
        return "".join(chunks)


class UnknownElementError(EasyManimError):
    """Raised when an element id, name, or part cannot be resolved."""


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

