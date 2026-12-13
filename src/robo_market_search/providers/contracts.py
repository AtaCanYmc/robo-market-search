"""Shared registration contract for bundled and separately installed providers."""

from __future__ import annotations

import inspect
from math import isfinite
import re
from typing import Type

from robo_market_search.providers.base import PROVIDER_API_VERSION, BaseStore, StoreCapability
from robo_market_search.shared.models import ShippingInfo


def validate_store_class(store_cls: Type[BaseStore]) -> None:
    """Validate provider metadata and signatures without constructing or registering it.

    Raises:
        ValueError: The class does not implement the supported provider contract.

    This checks structure, not parser behavior or returned products. Inspecting
    third-party classes assumes trusted Python code, just like loading them.
    """
    if not isinstance(store_cls, type) or not issubclass(store_cls, BaseStore) or inspect.isabstract(store_cls):
        raise ValueError("Stores require a concrete BaseStore class")
    if type(store_cls.provider_api_version) is not int or store_cls.provider_api_version != PROVIDER_API_VERSION:
        raise ValueError(f"unsupported provider API version; expected {PROVIDER_API_VERSION}")
    if (
        not isinstance(store_cls.name, str)
        or store_cls.name != store_cls.name.strip()
        or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", store_cls.name.lower())
        or store_cls.identifier() != store_cls.name.lower()
    ):
        raise ValueError("Stores require an ASCII identifier derived from name")
    try:
        inspect.signature(store_cls).bind()
        inspect.signature(store_cls.search).bind(None, "query", 1)
    except (TypeError, ValueError) as exc:
        raise ValueError("Stores require a no-argument constructor and search(self, query, limit)") from exc
    if (
        not isinstance(store_cls.capabilities, (set, frozenset))
        or StoreCapability.SEARCH not in store_cls.capabilities
        or not all(isinstance(capability, StoreCapability) for capability in store_cls.capabilities)
    ):
        raise ValueError("Store capabilities must include SEARCH and contain only StoreCapability values")
    if not isinstance(store_cls.website, str) or not isinstance(store_cls.display_name, str):
        raise ValueError("Store website and display_name must be strings")
    shipping = store_cls.shipping
    if shipping is not None and (
        not isinstance(shipping, ShippingInfo)
        or any(
            not isinstance(value, (int, float)) or isinstance(value, bool) or not isfinite(value) or value < 0
            for value in (shipping.flat_rate, shipping.free_shipping_min)
        )
    ):
        raise ValueError("Store shipping must be ShippingInfo with finite nonnegative amounts or None")
