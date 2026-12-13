"""
Contract tests ensuring all registered store scrapers adhere to BaseStore standards and schema contracts.
"""

import asyncio
import importlib
import json

from provider_replay import FIXTURES, replay
import pytest

from robo_market_search import Client, StoreRegistry, validate_store_class
from robo_market_search.providers.base import BaseStore, StoreCapability
from robo_market_search.providers.registry import default_registry
from robo_market_search.shared.components import filter_products
from robo_market_search.shared.models import Product
from robo_market_search.unified.client import shipping_defaults


def test_registered_stores_exist():
    stores = default_registry.get_all()
    assert len(stores) >= 6
    assert "Robotistan" in stores
    assert "Direncnet" in stores
    assert "Robo90" in stores
    assert "Robolink" in stores
    assert "Ozdisan" in stores
    assert "Motorobit" in stores


@pytest.mark.parametrize("store_name", ["Robotistan", "Direncnet", "Robo90", "Robolink", "Ozdisan", "Motorobit"])
def test_store_class_contract(monkeypatch, store_name):
    store_cls = default_registry.get(store_name)
    assert issubclass(store_cls, BaseStore)

    validate_store_class(store_cls)
    instance = replay(monkeypatch, store_cls.identifier())
    assert hasattr(instance, "name")
    assert instance.name == store_name
    assert hasattr(instance, "capabilities")
    assert StoreCapability.SEARCH in instance.capabilities

    assert hasattr(instance, "search")
    assert callable(instance.search)


def test_product_schema_contract():
    prod = Product(
        name="ESP32 Dev Board",
        price=149.90,
        currency="TL",
        url="https://example.com/esp32",
        store="TestStore",
        image_url="https://example.com/esp32.jpg",
        in_stock=True,
    )
    assert isinstance(prod.name, str)
    assert isinstance(prod.price, float)
    assert isinstance(prod.currency, str)
    assert isinstance(prod.url, str)
    assert isinstance(prod.store, str)
    assert isinstance(prod.in_stock, bool)


@pytest.mark.parametrize("key", ["robolink", "robotistan", "robo90", "direncnet", "ozdisan", "motorobit"])
def test_bundled_provider_uses_same_private_registry_and_search_paths(monkeypatch, key):
    provider = replay(monkeypatch, key)
    registry = StoreRegistry()
    registry.register(type(provider))
    client = Client(use_cache=False, registry=registry)
    direct = provider.search("fixture", 1)
    assert len(direct) == 1
    assert all(isinstance(product, Product) and product.store == provider.name for product in direct)
    expected = filter_products(direct, None)
    assert client.search("fixture", limit_per_store=1) == expected
    assert asyncio.run(client.search_async("fixture", limit_per_store=1)) == expected
    assert registry.get_by_key(key) is type(provider)
    assert shipping_defaults(registry)[provider.name] == provider.shipping


@pytest.mark.parametrize("key", ["robolink", "robotistan", "robo90", "direncnet", "ozdisan", "motorobit"])
@pytest.mark.parametrize("query,limit", [("fixture", 0), ("fixture", -1), ("  ", 10), ("", 10)])
def test_bundled_provider_empty_search_does_not_send_requests(monkeypatch, key, query, limit):
    provider = replay(monkeypatch, key)
    module = importlib.import_module(provider.__class__.__module__)

    def unexpected_request(*args, **kwargs):
        pytest.fail("Empty search must not send a request")

    monkeypatch.setattr(module.requests, "get", unexpected_request)
    monkeypatch.setattr(module.requests, "post", unexpected_request)
    assert provider.search(query, limit) == []


def test_robolink_enforces_limit_when_server_returns_extra_rows(monkeypatch):
    data = json.loads((FIXTURES / "robolink.json").read_text())
    data["products"] *= 3
    provider = replay(monkeypatch, "robolink", data=data)
    assert len(provider.search("fixture", 1)) == 1
