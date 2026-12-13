"""Explicit discovery and loading of separately installed store plugins."""

from __future__ import annotations

from dataclasses import dataclass
from importlib import metadata
import os
from typing import TYPE_CHECKING, Optional

from robo_market_search.providers.base import BaseStore
from robo_market_search.providers.registry import StoreRegistry, default_registry
from robo_market_search.shared.exceptions import RoboMarketError

if TYPE_CHECKING:
    from collections.abc import Iterable

STORE_ENTRY_POINT_GROUP = "robo_market_search.stores"
PROVIDER_API_VERSION = 1


class StorePluginError(RoboMarketError):
    """A selected plugin could not be resolved, validated or registered."""


@dataclass(frozen=True)
class StorePluginInfo:
    """Installed entry-point metadata; discovery does not import the plugin."""

    name: str
    value: str
    distribution: Optional[str]
    version: Optional[str]


def _entry_points() -> list[metadata.EntryPoint]:
    return sorted(metadata.entry_points(group=STORE_ENTRY_POINT_GROUP), key=lambda entry: (entry.name, entry.value))


def discover_store_plugins() -> list[StorePluginInfo]:
    """List installed store entry points without executing their modules.

    Duplicate names are retained so callers can inspect conflicting installations.
    """
    return [
        StorePluginInfo(
            name=entry.name,
            value=entry.value,
            distribution=entry.dist.metadata["Name"] if entry.dist is not None else None,
            version=entry.dist.version if entry.dist is not None else None,
        )
        for entry in _entry_points()
    ]


def load_store_plugins(names: Iterable[str], *, registry: Optional[StoreRegistry] = None) -> list[type[BaseStore]]:
    """Load an explicit allowlist of installed ``robo_market_search.stores`` entries.

    The entry-point name must equal the returned class's lowercase identifier.
    All selected classes are validated before an atomic registry update. Repeating
    a load of the same classes is harmless; conflicting classes are never replaced.
    Imports execute trusted third-party Python code. Their side effects cannot be
    rolled back; plugins must export an undecorated class, not self-register.

    Args:
        names: Entry-point names to enable. An empty iterable loads nothing.
        registry: Target registry; defaults to the process-wide registry.

    Raises:
        StorePluginError: A requested name is missing, ambiguous or invalid, or an
            entry cannot be loaded or conflicts with an existing provider.
    """
    if isinstance(names, (str, bytes)):
        raise StorePluginError("Plugin names must be an iterable of names, not a string")
    requested = set()
    for name in names:
        if not isinstance(name, str) or not name.strip():
            raise StorePluginError("Plugin names must be non-empty strings")
        requested.add(name.strip().lower())
    if not requested:
        return []

    available: dict[str, list[metadata.EntryPoint]] = {}
    for entry in _entry_points():
        available.setdefault(entry.name, []).append(entry)
    # Resolve the entire allowlist before importing any selected module.
    for name in sorted(requested):
        entries = available.get(name, [])
        if not entries:
            raise StorePluginError(f"Store plugin '{name}' is not installed")
        if len(entries) != 1:
            raise StorePluginError(f"Multiple installed store plugins use the name '{name}'")

    classes: list[type[BaseStore]] = []
    for name in sorted(requested):
        try:
            cls = available[name][0].load()
            if not isinstance(cls, type) or not issubclass(cls, BaseStore):
                raise ValueError("entry point must export a BaseStore class")
            if type(cls.provider_api_version) is not int or cls.provider_api_version != PROVIDER_API_VERSION:
                raise ValueError(f"unsupported provider API version; expected {PROVIDER_API_VERSION}")
            if cls.identifier() != name:
                raise ValueError("entry-point name must match the store identifier")
            classes.append(cls)
        except Exception as exc:
            raise StorePluginError(f"Could not load store plugin '{name}': {exc}") from exc
    try:
        (registry if registry is not None else default_registry).register_many(classes)
    except (TypeError, ValueError) as exc:
        raise StorePluginError(f"Could not register store plugins: {exc}") from exc
    return classes


def load_configured_store_plugins() -> list[type[BaseStore]]:
    """Enable the comma-separated process environment allowlist, if configured.

    Used by default SDK clients and command-line consumers. Private registries
    remain independent of process configuration.
    """
    names = os.environ.get("ROBO_STORE_PLUGINS", "")
    return load_store_plugins(name.strip() for name in names.split(",") if name.strip())
