"""Verify separately installed core/plugin wheels without scraping or AI deps."""

from __future__ import annotations

import asyncio
from importlib import metadata, util
from importlib.resources import files
import os
from pathlib import Path
import sys

import robo_market_search
from robo_market_search import Client, StoreRegistry, discover_store_plugins, load_store_plugins, search_provider
from robo_market_search.providers import PROVIDER_API_VERSION, default_registry, validate_store_class


def main() -> None:
    # CI runs this outside the checkout and without PYTHONPATH.
    checkout_src = Path(__file__).resolve().parents[1] / "src"
    assert not Path(robo_market_search.__file__).resolve().is_relative_to(checkout_src), "Expected an installed core wheel"
    assert "robo_example_store" not in sys.modules
    assert files("robo_market_search").joinpath("py.typed").is_file()
    assert util.find_spec("fastapi") is None and util.find_spec("openai") is None, "Expected a core-only environment"
    original = default_registry.get_all()
    assert {cls.identifier() for cls in original.values()} == {
        "robolink",
        "robotistan",
        "robo90",
        "direncnet",
        "ozdisan",
        "motorobit",
    }, "All six bundled providers must be available without external plugin loading"
    bundled = StoreRegistry()
    for cls in original.values():
        validate_store_class(cls)  # No constructor/network access during validation.
        assert cls.provider_api_version == PROVIDER_API_VERSION
    bundled.register_many(original.values())
    assert bundled.get_all() == original
    plugins = discover_store_plugins()
    assert any(plugin.name == "examplecomponents" and plugin.distribution == "robo-example-store" for plugin in plugins)
    assert "robo_example_store" not in sys.modules, "Discovery imported plugin code"
    assert default_registry.get_all() == original
    registry = StoreRegistry()
    client = Client(use_cache=False, registry=registry)
    assert client.search("LM358N") == []
    classes = load_store_plugins(["examplecomponents"], registry=registry)
    assert len(classes) == 1
    assert registry.get_by_key("examplecomponents") is classes[0]
    assert default_registry.get_all() == original, "Private load modified the default registry"
    assert load_store_plugins(["examplecomponents"], registry=registry) == classes
    products = client.search("LM358N", limit_per_store=1)
    assert len(products) == 1 and products[0].mpn == "LM358N"
    assert asyncio.run(client.search_async("LM358N", limit_per_store=1)) == products
    assert classes[0]().search("unmatched") == []
    assert classes[0]().search("LM358N", limit=0) == []
    assert classes[0]().search("BME280")[0].stock_confirmed is False
    cart = client.cart_search(["LM358N"], quantities=[2])
    assert cart.optimization_status == "optimal"
    assert cart.best_overall()[1] == 35.0  # 2 * 12.50 + the explicit 10.00 shipping rule.
    assert metadata.version("robo-example-store") == "0.1.0"
    os.environ["ROBO_STORE_PLUGINS"] = "examplecomponents"
    try:
        Client(use_cache=False)  # Load the configured class without searching built-ins.
        direct = search_provider("examplecomponents", "LM358N", limit=1)
        assert len(direct) == 1
        assert (direct[0].store, direct[0].mpn, direct[0].price) == ("ExampleComponents", "LM358N", 12.5)
    finally:
        os.environ.pop("ROBO_STORE_PLUGINS", None)
        default_registry.unregister("ExampleComponents")
    assert default_registry.get_all() == original
    print(
        "PASS: six bundled provider contracts, installed plugin discovery, opt-in loading, sync/async search, stock, shipping and cart"
    )


if __name__ == "__main__":
    main()
