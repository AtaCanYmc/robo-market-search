"""Offline plugin loading, registry safety and consumer integration regressions."""

from __future__ import annotations

import asyncio
from concurrent.futures import ThreadPoolExecutor
from importlib import metadata
import sys
from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest

from robo_market_search import (
    BaseStore,
    Client,
    Product,
    ShippingInfo,
    StoreCapability,
    StorePluginError,
    StoreRegistry,
    discover_store_plugins,
    load_store_plugins,
    search_provider,
    validate_store_class,
)
from robo_market_search.providers import plugins
from robo_market_search.providers.registry import default_registry
from robo_market_search.shared.cache import SearchCache


class PluginStore(BaseStore):
    name = "PluginFixture"
    display_name = "Offline plugin fixture"
    website = "https://plugin.example"
    shipping = ShippingInfo(10, 100)

    def search(self, query, limit=10):
        return [Product(query, 12.5, "TL", self.website + "/part", self.name, in_stock=True, stock_quantity=10)][:limit]


class Entry:
    """A load spy; real installed metadata is covered by the wheel smoke test."""

    def __init__(self, name="pluginfixture", target=PluginStore, *, error=None):
        self.name = name
        self.value = "third_party:Provider"
        self.target = target
        self.error = error
        self.calls = 0
        self.dist = SimpleNamespace(metadata={"Name": "test-plugin"}, version="0.1.0")

    def load(self):
        self.calls += 1
        if self.error:
            raise self.error
        return self.target


def catalog(monkeypatch, *entries):
    def entry_points(*, group):
        assert group == plugins.STORE_ENTRY_POINT_GROUP
        return entries

    monkeypatch.setattr(plugins.metadata, "entry_points", entry_points)


def test_discovery_returns_sorted_distribution_metadata_without_importing(monkeypatch):
    a, b = Entry("zeta"), Entry("alpha")
    catalog(monkeypatch, a, b)
    found = discover_store_plugins()
    assert [item.name for item in found] == ["alpha", "zeta"]
    assert found[0].distribution == "test-plugin"
    assert found[0].version == "0.1.0"
    assert a.calls == b.calls == 0


def test_empty_load_does_not_even_discover_or_modify_registry(monkeypatch):
    monkeypatch.setattr(plugins.metadata, "entry_points", lambda **kw: pytest.fail("Unexpected discovery"))
    registry = StoreRegistry()
    assert load_store_plugins([], registry=registry) == []
    assert registry.get_all() == {}


@pytest.mark.parametrize("names", ["pluginfixture", [""], [None], [2]])
def test_invalid_allowlist_fails_before_loading(monkeypatch, names):
    entry = Entry()
    catalog(monkeypatch, entry)
    with pytest.raises(StorePluginError):
        load_store_plugins(names, registry=StoreRegistry())
    assert entry.calls == 0


def test_only_selected_plugins_load_and_repeat_loads_are_idempotent(monkeypatch):
    wanted = Entry()
    ignored = Entry("ignored", error=RuntimeError("must not import"))
    catalog(monkeypatch, wanted, ignored)
    registry = StoreRegistry()
    for _ in range(2):
        assert load_store_plugins([" PluginFixture ", "pluginfixture"], registry=registry) == [PluginStore]
    assert registry.get_all() == {PluginStore.name: PluginStore}
    assert ignored.calls == 0


@pytest.mark.parametrize("conflict", ["missing", "duplicate"])
def test_missing_and_ambiguous_names_preflight_all_imports(monkeypatch, conflict):
    good = Entry()
    entries = [good] + ([Entry("other"), Entry("other")] if conflict == "duplicate" else [])
    catalog(monkeypatch, *entries)
    with pytest.raises(StorePluginError):
        load_store_plugins(["pluginfixture", "other"], registry=StoreRegistry())
    assert all(entry.calls == 0 for entry in entries)


def test_import_error_preserves_cause_and_registers_nothing(monkeypatch):
    good, broken = (
        Entry("aaa", target=type("Aaa", (PluginStore,), {"name": "Aaa"})),
        Entry(error=ImportError("optional dependency")),
    )
    catalog(monkeypatch, good, broken)
    registry = StoreRegistry()
    with pytest.raises(StorePluginError, match="pluginfixture") as error:
        load_store_plugins(["aaa", "pluginfixture"], registry=registry)
    assert isinstance(error.value.__cause__, ImportError)
    assert registry.get_all() == {}


@pytest.mark.parametrize(
    "target",
    [
        object,
        PluginStore(),
        BaseStore,
        type("WrongName", (PluginStore,), {"name": "Different"}),
        type("BadVersion", (PluginStore,), {"provider_api_version": 2}),
        type("BoolVersion", (PluginStore,), {"provider_api_version": True}),
        type("RequiredInit", (PluginStore,), {"__init__": lambda self, token: None}),
        type("BadSearch", (PluginStore,), {"search": lambda self, query: []}),
        type("BadCapabilities", (PluginStore,), {"capabilities": {"SEARCH"}}),
        type("NoSearchCapability", (PluginStore,), {"capabilities": {StoreCapability.STOCK_STATUS}}),
        type("BadShipping", (PluginStore,), {"shipping": ShippingInfo(float("nan"), 10)}),
        type("BadShippingType", (PluginStore,), {"shipping": {"flat_rate": 10}}),
        type("NegativeShipping", (PluginStore,), {"shipping": ShippingInfo(-1, 10)}),
    ],
)
def test_invalid_plugin_contract_does_not_register_any_selected_class(monkeypatch, target):
    catalog(monkeypatch, Entry(target=target))
    registry = StoreRegistry()
    with pytest.raises(StorePluginError):
        load_store_plugins(["pluginfixture"], registry=registry)
    assert registry.get_all() == {}


def test_registry_collision_is_atomic_and_explicit_replacement_remains_available(monkeypatch):
    registry = StoreRegistry()
    registry.register(PluginStore)
    replacement = type("Replacement", (PluginStore,), {})
    good = type("Aaa", (PluginStore,), {"name": "Aaa"})
    catalog(monkeypatch, Entry("aaa", good), Entry(target=replacement))
    with pytest.raises(StorePluginError, match="already registered"):
        load_store_plugins(["aaa", "pluginfixture"], registry=registry)
    assert registry.get_all() == {PluginStore.name: PluginStore}
    assert registry.register(replacement, replace=True) is replacement
    assert registry.get(PluginStore.name) is replacement
    with pytest.raises(ValueError, match="Duplicate store identifier"):
        registry.register(type("Lowercase", (PluginStore,), {"name": "pluginfixture"}), replace=True)


def test_registry_rejects_invalid_batch_without_committing_the_good_class():
    registry = StoreRegistry()
    with pytest.raises(ValueError):
        registry.register_many([PluginStore, BaseStore])
    assert registry.list_stores() == []


def test_concurrent_registrations_cannot_silently_overwrite_each_other():
    registry = StoreRegistry()
    choices = [type(f"Choice{i}", (PluginStore,), {}) for i in range(2)]

    def register(cls):
        try:
            registry.register(cls)
            return True
        except ValueError:
            return False

    with ThreadPoolExecutor(max_workers=2) as executor:
        assert sorted(executor.map(register, choices)) == [False, True]
    assert registry.get(PluginStore.name) in choices


@pytest.mark.parametrize("name", ["search", "registry", "cache", "events", "use_cache"])
def test_provider_identifiers_cannot_shadow_sdk_methods_or_state(name):
    registry = StoreRegistry()
    cls = type("ReservedWord", (PluginStore,), {"name": name})
    registry.register(cls)
    client = Client(use_cache=False, registry=registry)
    assert client.search("part")[0].store == name
    assert asyncio.run(client.search_async("part"))[0].store == name
    assert client.registry is registry and client.cache is None and client.use_cache is False
    assert callable(client.search)


def test_loaded_plugin_reaches_existing_client_cache_async_and_shipping(monkeypatch, tmp_path):
    catalog(monkeypatch, Entry())
    registry = StoreRegistry()
    client = Client(use_cache=False, registry=registry)
    client.use_cache = True
    client.cache = SearchCache(str(tmp_path / "cache.db"))
    assert client.search("part") == []
    load_store_plugins(["pluginfixture"], registry=registry)
    assert client.search("part")[0].store == PluginStore.name
    assert asyncio.run(client.search_async("part"))[0].price == 12.5
    cart = client.cart_search(["part"], quantities=[2])
    assert cart.optimization_status == "optimal" and cart.best_overall()[1] == 35.0
    registry.unregister(PluginStore.name)
    assert client.search("part") == []
    assert not hasattr(client, "pluginfixture")


def test_private_registry_ignores_process_allowlist(monkeypatch):
    monkeypatch.setenv("ROBO_STORE_PLUGINS", "missing")
    assert Client(use_cache=False, registry=StoreRegistry()).search("part") == []


def test_process_allowlist_loads_for_default_clients_and_functional_search(monkeypatch):
    catalog(monkeypatch, Entry())
    monkeypatch.setenv("ROBO_STORE_PLUGINS", " pluginfixture, ")
    try:
        client = Client(use_cache=False)
        assert client.registry.get_by_key("pluginfixture") is PluginStore
        assert search_provider("pluginfixture", "part", limit=1)[0].price == 12.5
    finally:
        default_registry.unregister(PluginStore.name)


def test_api_factory_loads_configured_plugins_for_metadata_and_search(monkeypatch):
    from robo_market_api.app.core.config import settings
    from robo_market_api.app.main import create_app

    catalog(monkeypatch, Entry())
    monkeypatch.setattr(settings, "ROBO_STORE_PLUGINS", "pluginfixture")
    monkeypatch.setenv("ROBO_STORE_PLUGINS", "")
    try:
        client = TestClient(create_app())
        assert any(item["name"] == "pluginfixture" for item in client.get("/api/v1/providers").json()["providers"])
        assert any(item["provider"] == "pluginfixture" for item in client.get("/api/v1/providers/health").json())
        assert "pluginfixture" in client.get("/api/v1/optimize/shipping").json()
        result = client.post("/api/v1/providers/pluginfixture", json={"query": "part", "limit": 1})
        assert result.status_code == 200 and result.json()["products"][0]["store"] == "pluginfixture"
    finally:
        default_registry.unregister(PluginStore.name)


def test_real_metadata_entry_point_resolves_a_class_without_self_registration(monkeypatch):
    entry = metadata.EntryPoint(
        name="pluginfixture", value="fixture_plugin_module:Store", group=plugins.STORE_ENTRY_POINT_GROUP
    )
    monkeypatch.setitem(sys.modules, "fixture_plugin_module", SimpleNamespace(Store=PluginStore))
    catalog(monkeypatch, entry)
    registry = StoreRegistry()
    assert load_store_plugins(["pluginfixture"], registry=registry) == [PluginStore]


@pytest.mark.parametrize("version", [2, True, "1", None, 1.0])
def test_version_contract_is_identical_for_direct_batch_and_decorator_registration(version):
    from robo_market_search.providers import register_store

    incompatible = type("Incompatible", (PluginStore,), {"name": "Incompatible", "provider_api_version": version})
    original = default_registry.get_all()
    registry = StoreRegistry()
    for register in (validate_store_class, registry.register, register_store):
        with pytest.raises(ValueError, match="provider API version"):
            register(incompatible)
    with pytest.raises(ValueError, match="provider API version"):
        registry.register_many([PluginStore, incompatible])
    assert registry.get_all() == {}
    assert default_registry.get_all() == original


def test_public_contract_validation_does_not_construct_or_register():
    class NoConstruction(PluginStore):
        def __init__(self):
            pytest.fail("Contract validation constructed a provider")

    original = default_registry.get_all()
    assert validate_store_class(NoConstruction) is None
    registry = StoreRegistry()
    assert registry.register(NoConstruction) is NoConstruction
    assert default_registry.get_all() == original
