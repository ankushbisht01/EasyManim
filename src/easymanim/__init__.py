"""Public API for EasyManim."""

from __future__ import annotations

from . import (
    components,  # Register components
    diagram,  # Register the universal diagram noun
    domains,  # Register domain modules
    moves,  # Register cinematic moves
)
from .element import Element, as_element
from .errors import (
    EasyManimError,
    ElementNotOnStageError,
    EquationMatchError,
    LayoutConflictError,
    LayoutOverflowError,
    ManimAdapterError,
    PluginRegistrationError,
    UnknownActionError,
    UnknownElementError,
)
from .registry import action as _action
from .registry import element as _element
from .registry import template as _template
from .registry import theme as _theme
from .scene import Beat, NarrationCue, Scene
from .theme import GRADIENTS, RAINBOW, Theme, resolve_gradient

action = _action
element = _element
template = _template
theme = _theme

__all__ = [
    "GRADIENTS",
    "RAINBOW",
    "Beat",
    "NarrationCue",
    "EasyManimError",
    "Element",
    "ElementNotOnStageError",
    "EquationMatchError",
    "LayoutConflictError",
    "LayoutOverflowError",
    "ManimAdapterError",
    "PluginRegistrationError",
    "Scene",
    "Theme",
    "UnknownActionError",
    "UnknownElementError",
    "action",
    "as_element",
    "components",
    "diagram",
    "domains",
    "element",
    "moves",
    "resolve_gradient",
    "template",
    "theme",
]
