"""Build planning for explicitly bundled store plugins, without PyInstaller."""

from importlib import util
from pathlib import Path
from types import SimpleNamespace

import pytest

from robo_market_search.providers import StorePluginError

_spec = util.spec_from_file_location("build_sidecar", Path(__file__).parents[1] / "scripts" / "build_sidecar.py")
assert _spec is not None and _spec.loader is not None
builder = util.module_from_spec(_spec)
_spec.loader.exec_module(builder)


def test_default_sidecar_does_not_discover_external_plugins(monkeypatch):
    from robo_market_search import providers

    monkeypatch.setattr(providers, "discover_store_plugins", lambda: pytest.fail("Unexpected plugin discovery"))
    assert builder.plugin_collection_args([]) == []


def test_selected_sidecar_plugin_collects_code_data_and_distribution_metadata(monkeypatch):
    from robo_market_search import providers

    calls = []

    def load(names, *, registry):
        calls.append(names)
        assert registry.list_stores() == []

    monkeypatch.setattr(providers, "load_store_plugins", load)
    monkeypatch.setattr(
        providers,
        "discover_store_plugins",
        lambda: [
            SimpleNamespace(name="examplecomponents", value="example_plugin.store:Store", distribution="example-plugin"),
            SimpleNamespace(name="ignored", value="ignored:Store", distribution="ignored"),
        ],
    )
    assert builder.plugin_collection_args([" ExampleComponents "]) == [
        "--collect-all",
        "example_plugin",
        "--copy-metadata",
        "example-plugin",
    ]
    assert calls == [[" ExampleComponents "]]


def test_missing_plugin_fails_before_building_any_binary(monkeypatch):
    from robo_market_search import providers

    def fail(*args, **kwargs):
        raise StorePluginError("not installed")

    monkeypatch.setattr(providers, "load_store_plugins", fail)
    monkeypatch.setattr(builder, "get_target_triple", lambda: pytest.fail("Build started before validation"))
    with pytest.raises(StorePluginError, match="not installed"):
        builder.build_sidecar(["missing"])
