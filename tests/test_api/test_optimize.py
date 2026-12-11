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
