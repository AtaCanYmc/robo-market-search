"""Tests for API usage metering and per-workspace quota enforcement (RM-09)."""

from fastapi.testclient import TestClient

from robo_market_api.app.main import create_app
from robo_market_api.app.services.metering import UsageMeter
from robo_market_api.app.services.workspaces import WorkspaceStore


def test_usage_metering_and_rate_limit_enforcement(tmp_path):
    db_path = tmp_path / "workspaces.db"
    app = create_app()
    store = WorkspaceStore(db_path)
    meter = UsageMeter(db_path)
    app.state.workspaces = store
    app.state.usage_meter = meter

    ws = store.create_workspace("Robotics Lab", "alice")
    key = store.create_api_key(ws.id, "Limited Key", rate_limit_per_minute=2, monthly_quota=10)
    assert key is not None
    headers = {"X-Workspace-Key": key.api_key}

    client = TestClient(app)

    # First two requests succeed with remaining headers
    r1 = client.get("/api/v1/providers/", headers=headers)
    assert r1.status_code == 200
    assert r1.headers["x-ratelimit-remaining"] == "1"
    assert r1.headers["x-quota-remaining"] == "9"

    r2 = client.get("/api/v1/providers/", headers=headers)
    assert r2.status_code == 200
    assert r2.headers["x-ratelimit-remaining"] == "0"

    # Third request within the same minute -> 429
    r3 = client.get("/api/v1/providers/", headers=headers)
    assert r3.status_code == 429
    assert r3.headers["retry-after"] == "60"
    assert r3.json()["error"] == "RATE_LIMIT_EXCEEDED"

    # Usage summary endpoint reports the 2 metered calls
    usage = client.get(f"/api/v1/workspaces/{ws.id}/usage")
    assert usage.status_code == 200
    body = usage.json()
    assert body["total_requests"] == 2
    assert body["by_endpoint"]["GET /api/v1/providers/"] == 2
    assert body["by_status"]["200"] == 2


def test_opt_in_workspace_auth_blocks_anonymous_api_but_allows_health(tmp_path):
    db_path = tmp_path / "auth.db"
    app = create_app()
    app.state.workspaces = WorkspaceStore(db_path)
    app.state.usage_meter = UsageMeter(db_path)
    app.state.require_workspace_auth = True
    client = TestClient(app)

    assert client.get("/health").status_code == 200
    assert client.get("/api/v1/providers").status_code == 401
