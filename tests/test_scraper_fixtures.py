import importlib
import json
from pathlib import Path

import pytest

from robo_market_search.providers.registry import default_registry
from robo_market_search.shared import provider_health as metrics

FIXTURES = Path(__file__).parent / "fixtures" / "stores"


class Response:
    status_code = 200

    def __init__(self, text="", data=None):
        self.text = json.dumps(data) if data is not None else text
        self.data = data

    def json(self):
        return self.data if self.data is not None else json.loads(self.text)

    def raise_for_status(self):
        pass


def replay(monkeypatch, key, *, data=None, text=None):
    cls = default_registry.get_by_key(key)
    module = importlib.import_module(cls.__module__)
    if hasattr(cls, "_find_current_token"):
        monkeypatch.setattr(cls, "_find_current_token", lambda self, *args: "fixture")
    if hasattr(cls, "_get_dynamic_token"):
        monkeypatch.setattr(cls, "_get_dynamic_token", lambda self, *args: "fixture")

    def respond(url, *args, **kwargs):
        if key == "ozdisan" and "layout/header" not in url:
            return Response((FIXTURES / "ozdisan-detail.html").read_text())
        if data is not None or text is not None:
            return Response(text or "", data)
        path = FIXTURES / f"{key}.json"
        return Response(path.read_text() if path.exists() else (FIXTURES / f"{key}.html").read_text())

    monkeypatch.setattr(module.requests, "get", respond)
    monkeypatch.setattr(module.requests, "post", respond)
    return cls()


@pytest.mark.parametrize("key", ["robolink", "robotistan", "robo90", "direncnet", "ozdisan", "motorobit"])
def test_all_supplier_snapshots_replay_offline(monkeypatch, key):
    client = replay(monkeypatch, key)
    products = metrics.run_provider_search(client.name, lambda: client.search("fixture", 5))
    assert len(products) == 1
    assert products[0].price > 0
    assert products[0].in_stock
    assert products[0].url.startswith(client.website)
    if key in {"robolink", "robotistan"}:
        assert products[0].mpn == "LM358N"
        assert products[0].minimum_order_quantity == 5


@pytest.mark.parametrize(
    "key,empty,drift",
    [
        ("robolink", {"products": []}, {"renamedProducts": []}),
        ("robotistan", {"search": []}, {"renamedSearch": []}),
        ("ozdisan", {"variants": []}, {"variants": {}}),
    ],
)
def test_empty_response_is_success_but_schema_drift_is_failure(monkeypatch, key, empty, drift):
    monkeypatch.setattr(metrics, "_samples", {})
    client = replay(monkeypatch, key, data=empty)
    assert metrics.run_provider_search(client.name, lambda: client.search("fixture")) == []
    assert metrics.provider_health(client.name).successes == 1
    client = replay(monkeypatch, key, data=drift)
    assert metrics.run_provider_search(client.name, lambda: client.search("fixture")) == []
    assert metrics.provider_health(client.name).last_error_kind == "schema_drift"


def test_partial_rows_remain_available_and_are_not_reported_healthy(monkeypatch):
    data = json.loads((FIXTURES / "robolink.json").read_text())
    data["products"].extend([None, {"name": "bad MOQ", "moq": 0}])
    client = replay(monkeypatch, "robolink", data=data)
    products = metrics.run_provider_search(client.name, lambda: client.search("fixture"))
    assert len(products) == 1
    assert metrics.provider_health(client.name).last_error_kind == "partial_response"


@pytest.mark.parametrize("key", ["motorobit", "robo90"])
def test_embedded_partial_and_schema_drift(monkeypatch, key):
    text = (FIXTURES / f"{key}.html").read_text() + "PRODUCT_DATA.push(JSON.parse('broken-json'));"
    client = replay(monkeypatch, key, text=text)
    assert len(metrics.run_provider_search(client.name, lambda: client.search("fixture"))) == 1
    assert metrics.provider_health(client.name).last_error_kind == "partial_response"
    client = replay(monkeypatch, key, text="<script>PRODUCT_DATA = changed_schema;</script>")
    assert metrics.run_provider_search(client.name, lambda: client.search("fixture")) == []
    assert metrics.provider_health(client.name).last_error_kind == "schema_drift"
