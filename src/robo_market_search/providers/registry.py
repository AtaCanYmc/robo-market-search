"""
Store provider registry allowing dynamic plugin registration for third-party stores.
"""

from __future__ import annotations

import logging
import re
from threading import RLock
from typing import Dict, List, Type

from robo_market_search.providers.base import BaseStore

logger = logging.getLogger("robo_market_search.registry")


class StoreRegistry:
    """Registry to manage built-in and 3rd-party store providers."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._stores: Dict[str, Type[BaseStore]] = {}

    def register(self, store_cls: Type[BaseStore]) -> Type[BaseStore]:
        if not issubclass(store_cls, BaseStore) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", store_cls.identifier()):
            raise ValueError("Stores require a BaseStore class with an ASCII identifier")
        with self._lock:
            if any(
                name != store_cls.name and cls.identifier() == store_cls.identifier() for name, cls in self._stores.items()
            ):
                raise ValueError("Duplicate store identifier")
            self._stores[store_cls.name] = store_cls
        return store_cls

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
