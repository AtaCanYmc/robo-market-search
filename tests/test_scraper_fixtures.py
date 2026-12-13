import json

from provider_replay import FIXTURES, replay
import pytest

from robo_market_search.shared import provider_health as metrics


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
