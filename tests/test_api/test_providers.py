"""
Tests for store providers endpoints.
"""

from unittest.mock import patch

from fastapi.testclient import TestClient

from robo_market_api.app.main import app
from robo_market_search.shared.models import Product

client = TestClient(app)


def test_list_providers():
    response = client.get("/api/v1/providers")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["count"] == 6
    provider_names = [p["name"] for p in data["providers"]]
    assert "robotistan" in provider_names
    assert "robolink" in provider_names
    assert "ozdisan" in provider_names
    assert "motorobit" in provider_names


def test_search_specific_provider_invalid():
    response = client.post(
        "/api/v1/providers/unknown_store",
        json={"query": "ESP32"},
    )
    assert response.status_code == 400
    data = response.json()
    assert data["success"] is False
    assert data["error"] == "INVALID_PROVIDER"


@patch("robo_market_api.app.services.search_service.search_provider")
def test_search_specific_provider_valid(mock_search_provider):
    mock_search_provider.return_value = [
        Product(name="ESP32 Board", price=150.0, currency="TL", url="https://robotistan.com/esp32", store="robotistan")
    ]

    response = client.post(
        "/api/v1/providers/robotistan",
        json={"query": "ESP32", "limit": 2},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["provider"] == "robotistan"
    assert data["count"] == 1
    assert data["products"][0]["title"] == "ESP32 Board"


def test_health_reports_live_calls_without_active_probes(monkeypatch):
    from robo_market_search.shared import provider_health
    from robo_market_search.shared.provider_health import run_provider_search

    monkeypatch.setattr(provider_health, "_samples", {})
    response = client.get("/api/v1/providers/health")
    assert response.headers["cache-control"] == "no-store"
    assert len(response.json()) == 6
    assert all(row["success_rate"] is None for row in response.json())

    assert run_provider_search("Robotistan", list) == []
    records = client.get("/api/v1/providers/health").json()
    robotistan = next(row for row in records if row["provider"] == "robotistan")
    assert robotistan["successes"] == 1
    assert robotistan["success_rate"] == 1
    assert robotistan["last_attempt_at"] is not None
    assert robotistan["error_counts"] == {}

    rel_resp = client.get("/api/v1/providers/reliability")
    assert rel_resp.status_code == 200
    assert rel_resp.headers["cache-control"] == "no-store"
    rel_rows = rel_resp.json()
    assert len(rel_rows) == 6
    rel_robo = next(row for row in rel_rows if row["provider"] == "robotistan")
    assert rel_robo["grade"] == "high"
    assert rel_robo["score"] == 100.0
