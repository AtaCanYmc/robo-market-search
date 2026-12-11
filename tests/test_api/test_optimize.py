from types import SimpleNamespace

from fastapi.testclient import TestClient
import pytest

from robo_market_api.app.dependencies.services import get_search_service
from robo_market_api.app.main import create_app
from robo_market_search.shared.models import Product
from robo_market_search.unified.client import SHIPPING_DEFAULTS, UnifiedSearchClient


@pytest.fixture
def client(monkeypatch):
    unified = UnifiedSearchClient(use_cache=False)

    def search(query, limit, *, use_cache):
        assert not use_cache
        if query != "ESP32":
            return []
        return [Product(query, 100, "TL", "https://store.example/esp32", "Robotistan", stock_quantity=5)]

    monkeypatch.setattr(unified, "search", search)
    app = create_app()
    app.dependency_overrides[get_search_service] = lambda: SimpleNamespace(unified_client=unified)
    return TestClient(app)


def test_structured_cart_api_and_shipping_defaults(client):
    defaults = client.get("/api/v1/optimize/shipping")
    assert defaults.status_code == 200
    assert defaults.json()["robotistan"]["flat_rate"] == SHIPPING_DEFAULTS["Robotistan"].flat_rate

    response = client.post(
        "/api/v1/optimize",
        json={
            "items": [{"query": " ESP32 ", "quantity": 2}, {"query": "ESP32", "quantity": 3}],
            "shipping_overrides": {"robotistan": {"flat_rate": 75, "free_shipping_min": 500}},
        },
    )

    assert response.status_code == 200
    body = response.json()
    assert body["recommended"] == "single_store"
    assert body["total_cost"] == 500
    store = body["details"]["cheapest_store"]
    assert store["shipping_cost"] == 0
    assert store["free_shipping_min"] == 500
    assert [(item["line_index"], item["quantity"], item["price"]) for item in store["items"]] == [
        (0, 2, 200),
        (1, 3, 300),
    ]
    assert store["items"][0]["product"]["stock_quantity"] == 5


@pytest.mark.parametrize("endpoint", ["/api/v1/optimize", "/api/v1/agent/optimize"])
def test_legacy_quantity_map_and_incomplete_cart(client, endpoint):
    legacy = client.post(endpoint, json={"items": ["ESP32", "ESP32"], "quantities": {"ESP32": 2}})
    assert legacy.status_code == 200
    assert legacy.json()["total_cost"] == 434.90

    response = client.post(endpoint, json={"items": ["ESP32", "unknown"], "quantities": {"ESP32": 2}})
    assert response.status_code == 200
    body = response.json()
    assert body["total_cost"] is None
    assert body["recommended"] is None
    assert body["details"]["unassigned_line_indices"] == [1]


@pytest.mark.parametrize(
    "payload",
    [
        {"items": []},
        {"items": ["   "]},
        {"items": [{"query": "A", "quantity": 0}]},
        {"items": [{"query": "A", "quantity": True}]},
        {"items": [{"query": "A", "quantity": 1.5}]},
        {"items": ["A"], "quantities": {"A": -1}},
        {"items": ["A"], "quantities": {"B": 2}},
        {"items": ["A"], "shipping_overrides": {"unknown": {"flat_rate": 0, "free_shipping_min": 0}}},
        {"items": ["A"], "shipping_overrides": {"robotistan": {"flat_rate": -1, "free_shipping_min": 0}}},
    ],
)
def test_cart_api_validation(client, payload):
    assert client.post("/api/v1/optimize", json=payload).status_code == 422


@pytest.fixture
def alternative_cart(monkeypatch):
    unified = UnifiedSearchClient(use_cache=False)
    offers = {
        "SN74HC595D": [
            Product("SN74HC595D SOIC-16", 15, "TL", "https://store.example/original", "Robotistan", stock_quantity=3),
        ],
        "CD74HC595M": [
            Product("CD74HC595DW SOIC-16", 1, "TL", "https://store.example/wide", "Robotistan", stock_quantity=50),
            Product("CD74HC595M96 DIP-16", 2, "TL", "https://store.example/wrong-package", "Robotistan", stock_quantity=20),
            Product("CD74HC595M96 SOIC-16", 20, "TL", "https://store.example/selected", "Robotistan", stock_quantity=5),
        ],
    }
    calls = []

    def search(query, limit_per_store, *, use_cache):
        assert not use_cache
        calls.append((query, limit_per_store))
        return offers.get(query, [])

    monkeypatch.setattr(unified, "search", search)
    app = create_app()
    app.dependency_overrides[get_search_service] = lambda: SimpleNamespace(unified_client=unified)
    return TestClient(app), offers, calls


def test_reoptimization_uses_selected_mpn_only_and_preserves_other_line_and_shipping(alternative_cart):
    client, _, calls = alternative_cart
    shipping = {"robotistan": {"flat_rate": 35, "free_shipping_min": 85}}
    original = [{"query": "SN74HC595D", "quantity": 2}, {"query": "SN74HC595D", "quantity": 3}]
    payload = {"items": original, "shipping_overrides": shipping}
    initial = client.post("/api/v1/optimize", json=payload).json()
    assert initial["details"]["unassigned_line_indices"] == [0]

    compare = client.post("/api/v1/alternatives", json={"identifier": original[0]["query"], "required_quantity": 2})
    candidate = next(option for option in compare.json()["candidates"] if option["offers"])
    assert candidate["component"]["mpn"] == "CD74HC595M"
    assert len(candidate["offers"]) == 1
    replacement = {"query": candidate["component"]["mpn"], "quantity": original[0]["quantity"], "exact_mpn": True}
    response = client.post("/api/v1/optimize", json={**payload, "items": [replacement, original[1]]})

    assert response.status_code == 200
    result = response.json()
    assert result["total_cost"] == 85
    store = result["details"]["cheapest_store"]
    assert store["shipping_cost"] == 0
    assert [(line["line_index"], line["query"], line["quantity"], line["product"]["name"]) for line in store["items"]] == [
        (0, "CD74HC595M", 2, "CD74HC595M96 SOIC-16"),
        (1, "SN74HC595D", 3, "SN74HC595D SOIC-16"),
    ]
    assert calls[-2:] == [("CD74HC595M", 6), ("SN74HC595D", 6)]


def test_selected_mpn_with_stock_drop_does_not_fall_back_to_wrong_part(alternative_cart):
    client, offers, _ = alternative_cart
    offers["CD74HC595M"][-1].stock_quantity = 1

    response = client.post("/api/v1/optimize", json={"items": [{"query": "CD74HC595M", "quantity": 2, "exact_mpn": True}]})

    assert response.status_code == 200
    result = response.json()
    assert result["total_cost"] is None
    assert result["details"]["unassigned_line_indices"] == [0]


def test_duplicate_selected_mpn_rows_share_unquantified_stock(alternative_cart):
    client, offers, _ = alternative_cart
    offers["CD74HC595M"][-1].stock_quantity = None

    response = client.post("/api/v1/optimize", json={"items": [{"query": "CD74HC595M", "exact_mpn": True}] * 2})

    assert response.status_code == 200
    result = response.json()
    assert result["total_cost"] is None
    assert result["details"]["unassigned_line_indices"] == [1]


def test_exact_mpn_rejects_unknown_code_before_store_search(alternative_cart):
    client, _, calls = alternative_cart
    response = client.post("/api/v1/optimize", json={"items": [{"query": "74HC595", "exact_mpn": True}]})
    assert response.status_code == 422
    assert calls == []
