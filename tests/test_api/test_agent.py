"""
Tests for AI Hardware Agent API endpoints with Bring Your Own API Key (BYOK).
"""

from fastapi.testclient import TestClient
import pytest

from robo_market_agent.agent import RoboMarketAgent
from robo_market_api.app.main import app
from robo_market_search.shared.models import Product
from robo_market_search.unified.client import UnifiedSearchClient
from robo_market_service.search_service import SearchService

client = TestClient(app)


@pytest.fixture(autouse=True)
def offline_agent_search(monkeypatch):
    def search(self, query, limit_per_store=10, **kwargs):
        return [Product(query, 42, "TL", f"https://store.example/{query}", "Robotistan", stock_quantity=100)]

    def make_agent(**kwargs):
        return RoboMarketAgent(search_service=SearchService(use_cache=False), **kwargs)

    monkeypatch.setattr(UnifiedSearchClient, "search", search)
    monkeypatch.setattr("robo_market_api.app.services.agent_service.RoboMarketAgent", make_agent)


def test_agent_analyze_mock_provider() -> None:
    """
    Test agent analysis endpoint using mock provider.
    """
    response = client.post(
        "/api/v1/agent/analyze",
        json={
            "prompt": "ESP32 smart plant watering system",
            "project_type": "IoT",
            "provider": "mock",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "data" in data
    assert data["data"]["provider"] == "mock"


def test_agent_analyze_byok_headers() -> None:
    """
    Test agent analysis endpoint passing BYOK key via HTTP headers.
    """
    response = client.post(
        "/api/v1/agent/analyze",
        headers={
            "X-API-Key": "test-byok-key-12345",
            "X-Provider": "mock",
        },
        json={
            "prompt": "Smart Arduino Relay Box",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["byok_active"] is True


def test_agent_bom_mock_provider() -> None:
    """
    Test agent BOM generation endpoint.
    """
    response = client.post(
        "/api/v1/agent/bom",
        json={
            "prompt": "Arduino LED matrix display",
            "budget": 250.0,
            "provider": "mock",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert "bom" in data["data"]


def test_agent_analyze_openai_format_headers() -> None:
    """
    Test agent analysis endpoint with OpenAI format headers: Authorization Bearer, X-OpenAI-Base-URL, X-OpenAI-Model.
    """
    response = client.post(
        "/api/v1/agent/analyze",
        headers={
            "Authorization": "Bearer sk-test-bearer-token",
            "X-OpenAI-Base-URL": "https://api.openai.com/v1",
            "X-OpenAI-Model": "gpt-4o",
            "X-Provider": "mock",
        },
        json={
            "prompt": "IoT Weather Station with Solar Power",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["byok_active"] is True
    assert data["data"]["provider"] == "mock"


def test_agent_analyze_openai_format_payload() -> None:
    """
    Test agent analysis endpoint with OpenAI connection fields in payload: base_url, model_name, api_key.
    """
    response = client.post(
        "/api/v1/agent/analyze",
        json={
            "prompt": "Bluetooth Controlled Robotic Arm",
            "api_key": "sk-proj-test-payload-key",
            "base_url": "https://openrouter.ai/api/v1",
            "model_name": "openai/gpt-4o",
            "temperature": 0.2,
            "provider": "mock",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["byok_active"] is True
    assert data["data"]["provider"] == "mock"
