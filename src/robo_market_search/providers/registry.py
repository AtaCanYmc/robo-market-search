"""
Store provider registry allowing dynamic plugin registration for third-party stores.
"""

from __future__ import annotations

import logging
from threading import RLock
from typing import TYPE_CHECKING, Dict, List, Type

from robo_market_search.providers.base import BaseStore
from robo_market_search.providers.contracts import validate_store_class

if TYPE_CHECKING:
    from collections.abc import Iterable

logger = logging.getLogger("robo_market_search.registry")


class StoreRegistry:
    """Registry to manage built-in and 3rd-party store providers."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._stores: Dict[str, Type[BaseStore]] = {}

    def register(self, store_cls: Type[BaseStore], *, replace: bool = False) -> Type[BaseStore]:
        """Register one class; replacing a different class requires explicit opt-in."""
        self.register_many([store_cls], replace=replace)
        return store_cls

    def register_many(self, classes: Iterable[Type[BaseStore]], *, replace: bool = False) -> None:
        """Validate a batch and commit it atomically, preserving name/key uniqueness."""
        classes = list(classes)
        for store_cls in classes:
            validate_store_class(store_cls)
        with self._lock:
            updated = dict(self._stores)
            for store_cls in classes:
                existing = updated.get(store_cls.name)
                if existing is not None and existing is not store_cls and not replace:
                    raise ValueError(f"Store '{store_cls.name}' is already registered")
                if any(name != store_cls.name and cls.identifier() == store_cls.identifier() for name, cls in updated.items()):
                    raise ValueError(f"Duplicate store identifier '{store_cls.identifier()}'")
                updated[store_cls.name] = store_cls
            self._stores = updated

    def unregister(self, store_name: str) -> None:
        with self._lock:
            self._stores.pop(store_name, None)

    def get(self, store_name: str) -> Type[BaseStore]:
        with self._lock:
            return self._stores[store_name]

    def get_by_key(self, identifier: str) -> Type[BaseStore]:
        key = identifier.strip().lower()
        for cls in self.get_all().values():
            if cls.identifier() == key:
                return cls
        raise KeyError(identifier)

    def list_stores(self) -> List[str]:
        return list(self.get_all())

    def get_all(self) -> Dict[str, Type[BaseStore]]:
        with self._lock:
            return dict(self._stores)


# Global default registry
default_registry = StoreRegistry()


def register_store(store_cls: Type[BaseStore]) -> Type[BaseStore]:
    """Decorator / function to register a store with the default global registry."""
    return default_registry.register(store_cls)
