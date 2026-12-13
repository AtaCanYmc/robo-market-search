"""The generated client must describe the API's real errors and stream format."""

import json
from pathlib import Path
import subprocess
import sys

from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import ValidationError
import pytest

from robo_market_api.app.dependencies.services import get_agent_service, get_search_service
from robo_market_api.app.main import create_app
from robo_market_api.app.models.responses import ErrorResponse
from robo_market_api.app.models.watchlist import WatchRequest
from robo_market_api.app.services.watchlist import Watchlist
from robo_market_search import BaseStore
from robo_market_search.providers import default_registry


def test_openapi_errors_match_actual_validation_and_http_exception_envelopes():
    app = create_app()
    app.dependency_overrides[get_search_service] = lambda: None

    @app.get("/fixture-conflict")
    def conflict():
        raise HTTPException(409, "Fixture conflict")

    client = TestClient(app)
    for response in (client.post("/api/v1/search", json={}), client.get("/fixture-conflict")):
        assert response.status_code in {422, 409}
        assert ErrorResponse.model_validate(response.json()).success is False
    schema = app.openapi()
    for path, method in (("/api/v1/search", "post"), ("/api/v1/watchlist/offers", "get"), ("/fixture-conflict", "get")):
        responses = schema["paths"][path][method]["responses"]
        for status in ("422", "500", "default"):
            assert responses[status]["content"]["application/json"]["schema"] == {"$ref": "#/components/schemas/ErrorResponse"}
    assert "HTTPValidationError" not in schema["components"]["schemas"]


def test_openapi_stream_media_matches_the_real_stream_without_calling_ai():
    class FixtureAgent:
        def stream_bom(self, **kwargs):
            yield "progress", {"message": "Çevrimdışı örnek"}
            yield "complete", {}

    app = create_app()
    app.dependency_overrides[get_agent_service] = FixtureAgent
    schema = app.openapi()["paths"]["/api/v1/agent/bom/stream"]["post"]
    assert schema["responses"]["200"]["content"] == {"text/event-stream": {"schema": {"type": "string"}}}
    assert "X-API-Key" in {parameter["name"] for parameter in schema["parameters"]}
    response = TestClient(app).post("/api/v1/agent/bom/stream", json={"prompt": "Fixture project", "provider": "mock"})
    assert response.headers["content-type"].startswith("text/event-stream")
    assert 'event: progress\ndata: {"message": "Çevrimdışı örnek"}' in response.text


def test_export_ignores_user_environment_dotenv_and_does_not_change_user_files(tmp_path):
    import os

    root = Path(__file__).parents[1]
    dotenv = tmp_path / ".env"
    dotenv.write_text("ROBO_STORE_PLUGINS=missing_private_plugin\nAPI_V1_PREFIX=/private\nAPI_TITLE=PRIVATE_TEST_VALUE\n")
    output = tmp_path / "schema.json"
    env = {**os.environ, "ROBO_STORE_PLUGINS": "also_missing", "API_V1_PREFIX": "/private", "API_TITLE": "PRIVATE_ENV_VALUE"}
    subprocess.run(
        [sys.executable, str(root / "scripts/export_openapi.py"), "--output", str(output)], cwd=tmp_path, env=env, check=True
    )
    schema = json.loads(output.read_text())
    assert "/api/v1/search" in schema["paths"]
    assert schema["info"]["version"] == "schema-snapshot"
    assert "PRIVATE_" not in output.read_text()
    assert "missing_private_plugin" in dotenv.read_text()
    assert not (tmp_path / "search_cache.db").exists()
    clean_output = tmp_path / "clean-schema.json"
    subprocess.run(
        [sys.executable, str(root / "scripts/export_openapi.py"), "--output", str(clean_output)], cwd=root, check=True
    )
    assert output.read_bytes() == clean_output.read_bytes()


def test_plugin_watchlist_accepts_registered_ids_and_preserves_saved_offers_after_unload(tmp_path):
    class WatchPlugin(BaseStore):
        name = "WatchPlugin"
        website = "https://watch.example"

        def search(self, query, limit=10):
            raise AssertionError("Saving an offer must not query the network")

    watchlist = Watchlist(tmp_path / "watch.db", 60)
    default_registry.register(WatchPlugin)
    try:
        payload = WatchRequest(store="watchplugin", url="https://watch.example/part", title="Fixture", query="fixture")
        offer_id = watchlist.save("owner", payload)
        assert watchlist.offers("owner")[0].id == offer_id
        with pytest.raises(ValueError):
            watchlist.save("owner", payload.model_copy(update={"url": "https://elsewhere.example/part"}))
    finally:
        default_registry.unregister(WatchPlugin.name)
    assert watchlist.offers("owner")[0].store == "watchplugin"
    with pytest.raises(ValidationError, match="not registered"):
        WatchRequest(store="watchplugin", url="https://watch.example/part", title="Fixture", query="fixture")
