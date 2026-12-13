"""
Abstract BaseStore interface and StoreCapability definition for robo_market_search plugins.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum, auto
from typing import ClassVar, List, Optional, Set

from robo_market_search.shared.models import Product, ShippingInfo

PROVIDER_API_VERSION = 1


class StoreCapability(Enum):
    """Capabilities supported by a store provider."""

    SEARCH = auto()
    STOCK_STATUS = auto()
    IMAGE_URL = auto()
    CATEGORY = auto()
    CART_OPTIMIZATION = auto()


class BaseStore(ABC):
    """
    Abstract base class for all store scrapers/providers in robo_market_search.
    Enables third-party plugins and uniform scraper contracts.
    """

    name: str = "BaseStore"
    provider_api_version: ClassVar[int] = PROVIDER_API_VERSION
    website: str = ""
    display_name: str = ""
    shipping: Optional[ShippingInfo] = None

    @classmethod
    def identifier(cls) -> str:
        return cls.name.strip().lower()

    capabilities: Set[StoreCapability] = {StoreCapability.SEARCH, StoreCapability.STOCK_STATUS, StoreCapability.IMAGE_URL}

    @abstractmethod
    def search(self, query: str, limit: int = 10) -> List[Product]:
        """
        Execute product search against the store.

        :param query: Search string/keyword.
        :param limit: Maximum number of products to return; nonpositive means no results.
        Blank queries return no results without sending a search request.
        :return: List of normalized Product objects.
        """
        pass

    def supports(self, capability: StoreCapability) -> bool:
        """Check if store supports a specific capability."""
        return capability in self.capabilities
