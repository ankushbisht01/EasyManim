"""Public API for EasyManim."""

from __future__ import annotations

from . import (
    components,  # Register components
    domains,  # Register domain modules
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
    UnknownElementError,
)
from .registry import action as _action
from .registry import element as _element
from .registry import template as _template
from .registry import theme as _theme
from .scene import Beat, NarrationCue, Scene
from .theme import Theme

action = _action
element = _element
template = _template
theme = _theme

__all__ = [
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
    "UnknownElementError",
    "action",
    "as_element",
    "components",
    "domains",
    "element",
    "template",
    "theme",
]
