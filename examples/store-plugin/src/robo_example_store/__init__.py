"""A separately packaged offline store; importing it never registers a provider."""

from __future__ import annotations

from importlib.resources import files
import json

from robo_market_search import BaseStore, Product, ShippingInfo, StoreCapability


class ExampleComponents(BaseStore):
    """Demonstrate the provider contract without contacting any marketplace."""

    name = "ExampleComponents"
    provider_api_version = 1
    display_name = "Example Components (offline fixture)"
    website = "https://example.com"
    shipping = ShippingInfo(flat_rate=10, free_shipping_min=100)
    capabilities = {StoreCapability.SEARCH, StoreCapability.STOCK_STATUS}

    def search(self, query: str, limit: int = 10) -> list[Product]:
        if limit <= 0 or not query.strip():
            return []
        rows = json.loads(files(__package__).joinpath("data/products.json").read_text(encoding="utf-8"))
        return [
            Product(store=self.name, **row)
            for row in rows
            if query.strip().casefold() in row["name"].casefold()
        ][:limit]


__all__ = ["ExampleComponents"]
