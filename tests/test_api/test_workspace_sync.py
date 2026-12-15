"""Tests for server-side workspace BOM/inventory/delivery sync, backup/restore, and Postgres adapter."""

import sqlite3

from fastapi.testclient import TestClient

from robo_market_api.app.main import create_app
from robo_market_api.app.services.workspace_sync import UpsertBomProjectRequest, WorkspaceSyncStore
from robo_market_api.app.services.workspaces import WorkspaceStore


def test_workspace_bom_inventory_delivery_sync_and_backup_restore(tmp_path):
    db_path = tmp_path / "sync.db"
    app = create_app()
    ws_store = WorkspaceStore(db_path)
    sync_store = WorkspaceSyncStore(db_path)
    app.state.workspaces = ws_store
    app.state.workspace_sync = sync_store

    ws = ws_store.create_workspace("Maker Lab", "alice")
    key = ws_store.create_api_key(ws.id, "Sync Key")
    assert key is not None
    client = TestClient(app)

    # Create BOM project (version 0 -> 1)
    p1 = client.put(
        f"/api/v1/workspaces/{ws.id}/bom-projects/proj-1",
        json={"name": "Smart Sensor", "payload": {"items": [{"name": "ESP32", "qty": 1}]}, "expected_version": 0},
    )
    assert p1.status_code == 200
    assert p1.json()["version"] == 1

    # Optimistic concurrency conflict (stale expected_version=0) -> 409
    conflict = client.put(
        f"/api/v1/workspaces/{ws.id}/bom-projects/proj-1",
        json={"name": "Stale Edit", "payload": {}, "expected_version": 0},
    )
    assert conflict.status_code == 409

    # Valid update (expected_version=1 -> 2)
    p2 = client.put(
        f"/api/v1/workspaces/{ws.id}/bom-projects/proj-1",
        json={"name": "Smart Sensor v2", "payload": {"items": [{"name": "ESP32", "qty": 2}]}, "expected_version": 1},
    )
    assert p2.status_code == 200
    assert p2.json()["version"] == 2

    # Inventory & delivery
    inv = client.put(
        f"/api/v1/workspaces/{ws.id}/inventory/esp32-wroom",
        json={"name": "ESP32-WROOM-32", "mpn": "ESP32-WROOM-32", "quantity": 5, "location": "Drawer A1"},
    )
    assert inv.status_code == 200
    assert inv.json()["quantity"] == 5

    dlv = client.post(
        f"/api/v1/workspaces/{ws.id}/deliveries",
        json={"store": "robotistan", "order_ref": "ORD-1001", "items": [{"mpn": "ESP32-WROOM-32", "qty": 5}]},
    )
    assert dlv.status_code == 201

    # Export backup (must NOT contain API keys)
    backup_resp = client.get(f"/api/v1/workspaces/{ws.id}/backup")
    assert backup_resp.status_code == 200
    backup = backup_resp.json()
    assert key.api_key not in backup_resp.text
    assert len(backup["bom_projects"]) == 1
    assert len(backup["inventory"]) == 1
    assert len(backup["deliveries"]) == 1

    # Restore into a fresh workspace with mode=replace
    ws2 = ws_store.create_workspace("Restored Lab", "alice")
    restore = client.post(
        f"/api/v1/workspaces/{ws2.id}/restore",
        json={"backup": backup, "mode": "replace"},
    )
    assert restore.status_code == 200
    assert restore.json() == {
        "mode": "replace",
        "bom_projects_restored": 1,
        "inventory_restored": 1,
        "deliveries_restored": 1,
    }
    assert len(client.get(f"/api/v1/workspaces/{ws2.id}/bom-projects").json()) == 1


def test_postgres_backend_translates_placeholders_cleanly(tmp_path):
    """Verify PostgresBackend translates '?' to '%s' using an offline SQLite-backed double."""
    seen_queries: list[str] = []
    backed_db = tmp_path / "pg_double.db"

    class _FakePgCursor:
        def __init__(self, inner):
            self._inner = inner
            self.rowcount = 0

        def execute(self, sql: str, params=()):
            seen_queries.append(sql)
            assert "?" not in sql  # Must be translated to %s for psycopg
            self._inner.execute(sql.replace("%s", "?"), params)
            self.rowcount = self._inner.rowcount

        def fetchone(self):
            return self._inner.fetchone()

        def fetchall(self):
            return self._inner.fetchall()

    class _FakePgConn:
        def __init__(self, _dsn: str):
            self._conn = sqlite3.connect(backed_db)

        def cursor(self):
            return _FakePgCursor(self._conn.cursor())

        def commit(self):
            self._conn.commit()

        def rollback(self):
            self._conn.rollback()

        def close(self):
            self._conn.close()

    store = WorkspaceSyncStore(
        tmp_path / "unused.db",
        database_url="postgresql://user:pass@localhost:5432/robomarket",
        pg_connect=_FakePgConn,
    )
    assert store.is_postgres is True
    saved = store.upsert_bom_project("ws_pg", "p1", UpsertBomProjectRequest(name="PG Project", payload={"x": 1}))
    assert saved.version == 1
    assert len(store.list_bom_projects("ws_pg")) == 1
    assert any("%s" in q for q in seen_queries)
