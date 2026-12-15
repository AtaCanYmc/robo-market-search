"""Tests for multi-user workspaces and hashed API key authentication (RM-08)."""

import sqlite3

from fastapi.testclient import TestClient

from robo_market_api.app.main import create_app
from robo_market_api.app.services.workspaces import WorkspaceStore


def test_workspace_lifecycle_hashed_keys_and_revocation(tmp_path):
    db_path = tmp_path / "workspaces.db"
    app = create_app()
    app.state.workspaces = WorkspaceStore(db_path)
    client = TestClient(app)

    # Create workspace
    ws_resp = client.post("/api/v1/workspaces", json={"name": "Hardware Team", "owner_id": "alice"})
    assert ws_resp.status_code == 201
    ws_id = ws_resp.json()["id"]

    # Add member
    mem_resp = client.post(f"/api/v1/workspaces/{ws_id}/members", json={"user_id": "bob", "role": "admin"})
    assert mem_resp.status_code == 201
    assert len(client.get(f"/api/v1/workspaces/{ws_id}/members").json()) == 2

    # Mint API key
    key_resp = client.post(
        f"/api/v1/workspaces/{ws_id}/keys",
        json={"name": "CI Key", "role": "member", "rate_limit_per_minute": 30, "monthly_quota": 500},
    )
    assert key_resp.status_code == 201
    created = key_resp.json()
    raw_key = created["api_key"]
    key_id = created["id"]
    assert raw_key.startswith("rms_")

    # Verify raw key is NEVER stored in plaintext in SQLite
    with sqlite3.connect(db_path) as conn:
        rows = conn.execute("SELECT key_hash, key_prefix FROM workspace_api_keys WHERE id = ?", (key_id,)).fetchall()
        assert len(rows) == 1
        assert raw_key not in rows[0][0]
        assert rows[0][1] == raw_key[:10]

    # Authenticate via /workspaces/me
    me = client.get("/api/v1/workspaces/me", headers={"X-Workspace-Key": raw_key})
    assert me.status_code == 200
    assert me.json()["workspace_id"] == ws_id
    assert me.json()["role"] == "member"

    # Invalid key -> 401
    assert client.get("/api/v1/workspaces/me", headers={"X-Workspace-Key": "rms_invalid"}).status_code == 401

    # Revoke key -> 204, then /me -> 401
    assert client.delete(f"/api/v1/workspaces/{ws_id}/keys/{key_id}").status_code == 204
    assert client.get("/api/v1/workspaces/me", headers={"X-Workspace-Key": raw_key}).status_code == 401
