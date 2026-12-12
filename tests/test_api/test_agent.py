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
        kwargs.setdefault("search_service", SearchService(use_cache=False))
        return RoboMarketAgent(**kwargs)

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


def stream_events(response):
    import json

    return [
        (kind.removeprefix("event: "), json.loads(data.removeprefix("data: ")))
        for kind, data in (event.splitlines() for event in response.text.strip().split("\n\n"))
    ]


def test_stream_bom_yields_tokens_in_step_order_without_market_search(monkeypatch):
    from robo_market_agent.providers.base import BaseLLMProvider

    class Provider(BaseLLMProvider):
        def generate_text(self, *args, **kwargs):
            pytest.fail("Used buffered text generation")

        def generate_structured(self, *args, **kwargs):
            pytest.fail("Used buffered structured generation")

        def stream_text(self, prompt, system_prompt=""):
            if '"project_type"' in prompt.split("Return only JSON matching this schema:")[-1]:
                yield '{"project_type":"IoT",'
                yield '"description":"Controller"}'
            elif '"is_compatible"' in prompt.split("Return only JSON matching this schema:")[-1]:
                yield '{"is_compatible":true}'
            else:
                yield '{"project_name":"Controller",'
                yield '"components":[{"name":"ESP32","quantity":2}]}'

    def provider(**kwargs):
        assert kwargs["api_key"] == "request-key"
        return Provider()

    monkeypatch.setattr("robo_market_api.app.services.agent_service.create_llm_provider", provider)
    monkeypatch.setattr(UnifiedSearchClient, "search", lambda *a, **k: pytest.fail("BOM stream searched a marketplace"))

    response = client.post(
        "/api/v1/agent/bom/stream",
        headers={"X-Gemini-API-Key": "request-key"},
        json={"prompt": "ESP32 controller setup", "provider": "gemini", "budget": 250},
    )
    assert response.headers["content-type"].startswith("text/event-stream")
    events = stream_events(response)
    assert [(data["step"], data["status"]) for event, data in events if event == "step"] == [
        (step, status) for step in ("requirements", "bom", "compatibility") for status in ("started", "completed")
    ]
    assert events[1] == ("token", {"step": "requirements", "text": '{"project_type":"IoT",'})
    assert [event for event, _ in events].count("token") == 5
    event, result = events[-1]
    assert event == "result"
    assert result["bom"]["components"][0]["quantity"] == 2
    assert result["compatibility"]["is_compatible"] is True
    assert result["byok_active"] is True
    assert result["budget"] == 250


def test_stream_emits_one_safe_error_on_provider_failure(monkeypatch):
    def failing_provider(**kwargs):
        raise RuntimeError("provider-secret")

    monkeypatch.setattr("robo_market_api.app.services.agent_service.create_llm_provider", failing_provider)
    response = client.post("/api/v1/agent/bom/stream", json={"prompt": "ESP32 controller setup"})
    assert stream_events(response) == [
        ("error", {"code": "AGENT_EXECUTION_ERROR", "message": "BOM generation failed"}),
    ]
    assert "provider-secret" not in response.text


def test_stream_rejects_unconfigured_custom_endpoint():
    response = client.post(
        "/api/v1/agent/bom/stream",
        json={"prompt": "ESP32 controller setup", "base_url": "http://127.0.0.1:8080/v1"},
    )
    assert response.status_code == 400


def test_closing_bom_events_closes_the_current_provider_stream(monkeypatch):
    from robo_market_agent.providers.mock_provider import MockLLMProvider
    from robo_market_api.app.services.agent_service import APIAgentService

    closed = []

    class Provider(MockLLMProvider):
        def stream_text(self, prompt, system_prompt=""):
            try:
                yield '{"project_type":"IoT",'
                pytest.fail("Read the next chunk after close")
            finally:
                closed.append(True)

    monkeypatch.setattr("robo_market_api.app.services.agent_service.create_llm_provider", lambda **kwargs: Provider())
    events = APIAgentService().stream_bom("ESP32 controller")
    assert next(events)[0] == "step"
    assert next(events)[0] == "token"
    events.close()
    assert closed == [True]


def test_rest_provider_defaults_do_not_inherit_openai_settings(monkeypatch):
    from robo_market_api.app.core.config import settings
    from robo_market_api.app.services.agent_service import create_llm_provider

    monkeypatch.setattr(settings, "ROBO_AGENT_PROVIDER", "openai")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "openai-only")
    monkeypatch.setattr(settings, "OPENAI_MODEL", "openai-only-model")
    for name, model in (
        ("anthropic", "claude-sonnet-5"),
        ("gemini", "gemini-3.5-flash-lite"),
        ("groq", "openai/gpt-oss-120b"),
    ):
        provider = create_llm_provider(provider_name=name)
        assert provider.model_name == model
        assert provider.api_key == ""
        assert create_llm_provider(provider_name=name, model_name="user-model").model_name == "user-model"


def test_json_agent_leaves_api_responsive_during_provider_setup(monkeypatch):
    import threading

    import anyio
    from httpx import ASGITransport, AsyncClient

    from robo_market_api.app.services import agent_service

    real_factory = agent_service.create_llm_provider
    started = threading.Event()
    release = threading.Event()

    def slow_factory(**options):
        started.set()
        if not release.wait(5):
            raise TimeoutError("Provider setup was not released")
        return real_factory(**options)

    async def exercise():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as async_client:
            results = []

            async def request():
                response = await async_client.post(
                    "/api/v1/agent/bom", json={"prompt": "ESP32 irrigation controller", "provider": "mock"}
                )
                results.append(response)

            async with anyio.create_task_group() as group:
                group.start_soon(request)
                try:
                    with anyio.fail_after(2):
                        while not started.is_set():
                            await anyio.sleep(0.01)
                        health = await async_client.get("/health")
                    assert health.status_code == 200
                    assert not results
                finally:
                    release.set()

            assert results[0].status_code == 200
            assert results[0].json()["data"]["bom"]

    monkeypatch.setattr(agent_service, "create_llm_provider", slow_factory)
    anyio.run(exercise)


def test_json_agent_bounds_parallel_worker_execution(monkeypatch):
    import threading

    import anyio

    from robo_market_api.app.services import agent_service

    entered = []
    lock = threading.Lock()
    release = threading.Event()

    def run(prompt, **options):
        with lock:
            entered.append(prompt)
        if not release.wait(5):
            raise TimeoutError("Worker was not released")
        return prompt

    async def exercise():
        completed = []

        async def request(prompt):
            completed.append(await agent_service._run_agent_in_worker(prompt))

        limit = agent_service.AGENT_WORKER_LIMIT
        async with anyio.create_task_group() as group:
            for index in range(limit + 2):
                group.start_soon(request, str(index))
            try:
                with anyio.fail_after(2):
                    while len(entered) < limit:
                        await anyio.sleep(0.01)
                    await anyio.wait_all_tasks_blocked()
                assert len(entered) == limit
                assert completed == []
            finally:
                release.set()

        assert sorted(completed) == [str(index) for index in range(limit + 2)]

    monkeypatch.setattr(agent_service, "_run_agent", run)
    anyio.run(exercise)
