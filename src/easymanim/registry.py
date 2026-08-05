"""Extension registry for elements, actions, themes, and templates."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from importlib import metadata
from typing import Any, TypeVar

from .errors import PluginRegistrationError, UnknownElementError

F = TypeVar("F", bound=Callable[..., Any])


@dataclass
class Registry:
    elements: dict[str, Callable[..., Any]] = field(default_factory=dict)
    actions: dict[str, Callable[..., Any]] = field(default_factory=dict)
    themes: dict[str, Callable[..., Any]] = field(default_factory=dict)
    templates: dict[str, Callable[..., Any]] = field(default_factory=dict)
    _loaded_entry_points: bool = False

    def register(self, bucket: str, name: str, fn: Callable[..., Any]) -> Callable[..., Any]:
        import re

        if not re.match(r"^[\w][\w-]*$", name):
            raise PluginRegistrationError(
                f"Invalid {bucket} name: {name!r}",
                hint="Use a Python identifier, or a hyphenated entry-point name for templates.",
            )
        target = getattr(self, bucket)
        if name in target and target[name] is not fn:
            raise PluginRegistrationError(f"{bucket[:-1].title()} {name!r} is already registered.")
        target[name] = fn
        return fn

    def load_entry_points(self) -> None:
        if self._loaded_entry_points:
            return

        groups = {
            "easymanim.elements": "elements",
            "easymanim.actions": "actions",
            "easymanim.themes": "themes",
            "easymanim.templates": "templates",
        }
        eps = metadata.entry_points()
        for group, bucket in groups.items():
            selected = eps.select(group=group)
            for entry_point in selected:
                try:
                    self.register(bucket, entry_point.name, entry_point.load())
                except Exception as exc:  # pragma: no cover - depends on installed plugins.
                    raise PluginRegistrationError(
                        f"Failed to load EasyManim plugin entry point {entry_point.name!r}.",
                        context=f"group={group}",
                    ) from exc

        self._loaded_entry_points = True

    def resolve(self, bucket: str, name: str) -> Callable[..., Any]:
        self.load_entry_points()
        target = getattr(self, bucket)
        try:
            return target[name]
        except KeyError as exc:
            import difflib

            raise UnknownElementError(
                f"Unknown EasyManim {bucket[:-1]}: {name!r}",
                did_you_mean=difflib.get_close_matches(name, target, n=3),
                hint=f"Registered names: {', '.join(sorted(target)) or 'none'}.",
            ) from exc


registry = Registry()


def element(name: str) -> Callable[[F], F]:
    def decorator(fn: F) -> F:
        registry.register("elements", name, fn)
        return fn

    return decorator


def action(name: str) -> Callable[[F], F]:
    def decorator(fn: F) -> F:
        registry.register("actions", name, fn)
        return fn

    return decorator


def theme(name: str) -> Callable[[F], F]:
    def decorator(fn: F) -> F:
        registry.register("themes", name, fn)
        return fn

    return decorator


def template(name: str) -> Callable[[F], F]:
    def decorator(fn: F) -> F:
        registry.register("templates", name, fn)
        return fn

    return decorator
