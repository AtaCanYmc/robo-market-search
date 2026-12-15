"""Server-side BOM project, inventory, and delivery sync/backup store (SQLite or PostgreSQL)."""

from __future__ import annotations

from contextlib import contextmanager
import json
import sqlite3
import time
from typing import TYPE_CHECKING, Any, Literal, Optional
from uuid import uuid4

from pydantic import BaseModel, Field

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

SYNC_STATEMENTS = (
    """
    CREATE TABLE IF NOT EXISTS workspace_bom_projects (
        workspace_id TEXT NOT NULL,
        project_id TEXT NOT NULL,
        name TEXT NOT NULL,
        version INTEGER NOT NULL,
        payload_json TEXT NOT NULL,
        updated_at INTEGER NOT NULL,
        updated_by TEXT NOT NULL,
        PRIMARY KEY (workspace_id, project_id)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS workspace_inventory (
        workspace_id TEXT NOT NULL,
        part_key TEXT NOT NULL,
        name TEXT NOT NULL,
        mpn TEXT,
        package TEXT,
        quantity INTEGER NOT NULL,
        location TEXT,
        updated_at INTEGER NOT NULL,
        PRIMARY KEY (workspace_id, part_key)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS workspace_deliveries (
        workspace_id TEXT NOT NULL,
        delivery_id TEXT NOT NULL,
        store TEXT NOT NULL,
        order_ref TEXT NOT NULL,
        items_json TEXT NOT NULL,
        status TEXT NOT NULL,
        received_at INTEGER NOT NULL,
        PRIMARY KEY (workspace_id, delivery_id)
    )
    """,
)


class VersionConflictError(Exception):
    """Raised when an optimistic-locking expected_version does not match current server version."""

    def __init__(self, current_version: int) -> None:
        super().__init__(f"Version conflict: current server version is {current_version}")
        self.current_version = current_version


class SyncedBomProject(BaseModel):
    project_id: str
    name: str
    version: int
    payload: dict[str, Any]
    updated_at: int
    updated_by: str


class UpsertBomProjectRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    payload: dict[str, Any] = Field(default_factory=dict)
    expected_version: Optional[int] = Field(default=None, ge=0, strict=True)
    updated_by: str = Field(default="api", min_length=1, max_length=120)


class SyncedInventoryItem(BaseModel):
    part_key: str
    name: str
    mpn: Optional[str] = None
    package: Optional[str] = None
    quantity: int
    location: Optional[str] = None
    updated_at: int


class UpsertInventoryRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    mpn: Optional[str] = Field(default=None, max_length=120)
    package: Optional[str] = Field(default=None, max_length=60)
    quantity: int = Field(ge=0, le=10_000_000, strict=True)
    location: Optional[str] = Field(default=None, max_length=120)


class SyncedDelivery(BaseModel):
    delivery_id: str
    store: str
    order_ref: str
    items: list[dict[str, Any]]
    status: str
    received_at: int


class CreateDeliveryRequest(BaseModel):
    delivery_id: Optional[str] = Field(default=None, max_length=120)
    store: str = Field(min_length=1, max_length=60)
    order_ref: str = Field(min_length=1, max_length=120)
    items: list[dict[str, Any]] = Field(default_factory=list, max_length=500)
    status: Literal["pending", "partial", "received", "cancelled", "returned"] = "received"
    received_at: Optional[int] = Field(default=None, gt=0)


class WorkspaceBackup(BaseModel):
    schema_version: str = "1.0.0"
    exported_at: int
    workspace_id: str
    bom_projects: list[SyncedBomProject] = Field(default_factory=list)
    inventory: list[SyncedInventoryItem] = Field(default_factory=list)
    deliveries: list[SyncedDelivery] = Field(default_factory=list)


class RestoreWorkspaceRequest(BaseModel):
    backup: WorkspaceBackup
    mode: Literal["merge", "replace"] = "merge"


class RestoreSummary(BaseModel):
    mode: Literal["merge", "replace"]
    bom_projects_restored: int
    inventory_restored: int
    deliveries_restored: int


class _SQLCursorAdapter:
    """Thin DB-API wrapper translating '?' placeholders to '%s' for PostgreSQL."""

    def __init__(self, conn: Any, *, is_postgres: bool) -> None:
        self._conn = conn
        self._is_postgres = is_postgres

    def execute(self, sql: str, params: tuple[Any, ...] = ()) -> Any:
        query = sql.replace("?", "%s") if self._is_postgres else sql
        cur = self._conn.cursor()
        cur.execute(query, params)
        return cur


class WorkspaceSyncStore:
    """Persistent BOM/inventory/delivery sync & backup store supporting SQLite and PostgreSQL."""

    def __init__(
        self,
        db_path: Path,
        *,
        database_url: Optional[str] = None,
        pg_connect: Any = None,
    ) -> None:
        self.db_path = db_path
        self.database_url = database_url
        self._pg_connect = pg_connect
        self.is_postgres = bool(database_url and database_url.startswith(("postgres://", "postgresql://")))
        if not self.is_postgres:
            db_path.parent.mkdir(parents=True, exist_ok=True)
        with self.session() as db:
            for stmt in SYNC_STATEMENTS:
                db.execute(stmt)

    @contextmanager
    def session(self) -> Iterator[_SQLCursorAdapter]:
        if self.is_postgres:
            if self._pg_connect is not None:
                conn = self._pg_connect(self.database_url)
            else:
                import psycopg  # type: ignore[import-not-found]

                conn = psycopg.connect(self.database_url)
            try:
                yield _SQLCursorAdapter(conn, is_postgres=True)
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
        else:
            conn = sqlite3.connect(self.db_path)
            try:
                yield _SQLCursorAdapter(conn, is_postgres=False)
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()

    def list_bom_projects(self, workspace_id: str) -> list[SyncedBomProject]:
        with self.session() as db:
            rows = db.execute(
                """SELECT project_id, name, version, payload_json, updated_at, updated_by
                    FROM workspace_bom_projects WHERE workspace_id = ? ORDER BY updated_at DESC""",
                (workspace_id,),
            ).fetchall()
        return [
            SyncedBomProject(
                project_id=r[0],
                name=r[1],
                version=int(r[2]),
                payload=json.loads(r[3]),
                updated_at=int(r[4]),
                updated_by=r[5],
            )
            for r in rows
        ]

    def upsert_bom_project(
        self,
        workspace_id: str,
        project_id: str,
        req: UpsertBomProjectRequest,
    ) -> SyncedBomProject:
        now = int(time.time())
        payload_json = json.dumps(req.payload, ensure_ascii=False)
        with self.session() as db:
            existing = db.execute(
                "SELECT version FROM workspace_bom_projects WHERE workspace_id = ? AND project_id = ?",
                (workspace_id, project_id),
            ).fetchone()
            current_version = int(existing[0]) if existing else 0
            if req.expected_version is not None and req.expected_version != current_version:
                raise VersionConflictError(current_version)
            next_version = current_version + 1
            if existing:
                db.execute(
                    """UPDATE workspace_bom_projects
                        SET name = ?, version = ?, payload_json = ?, updated_at = ?, updated_by = ?
                        WHERE workspace_id = ? AND project_id = ?""",
                    (req.name.strip(), next_version, payload_json, now, req.updated_by.strip(), workspace_id, project_id),
                )
            else:
                db.execute(
                    """INSERT INTO workspace_bom_projects
                        (workspace_id, project_id, name, version, payload_json, updated_at, updated_by)
                        VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (workspace_id, project_id, req.name.strip(), next_version, payload_json, now, req.updated_by.strip()),
                )
        return SyncedBomProject(
            project_id=project_id,
            name=req.name.strip(),
            version=next_version,
            payload=req.payload,
            updated_at=now,
            updated_by=req.updated_by.strip(),
        )

    def delete_bom_project(self, workspace_id: str, project_id: str) -> bool:
        with self.session() as db:
            cur = db.execute(
                "DELETE FROM workspace_bom_projects WHERE workspace_id = ? AND project_id = ?",
                (workspace_id, project_id),
            )
            return bool(cur.rowcount)

    def list_inventory(self, workspace_id: str) -> list[SyncedInventoryItem]:
        with self.session() as db:
            rows = db.execute(
                """SELECT part_key, name, mpn, package, quantity, location, updated_at
                    FROM workspace_inventory WHERE workspace_id = ? ORDER BY part_key""",
                (workspace_id,),
            ).fetchall()
        return [
            SyncedInventoryItem(
                part_key=r[0],
                name=r[1],
                mpn=r[2],
                package=r[3],
                quantity=int(r[4]),
                location=r[5],
                updated_at=int(r[6]),
            )
            for r in rows
        ]

    def upsert_inventory(self, workspace_id: str, part_key: str, req: UpsertInventoryRequest) -> SyncedInventoryItem:
        now = int(time.time())
        with self.session() as db:
            existing = db.execute(
                "SELECT 1 FROM workspace_inventory WHERE workspace_id = ? AND part_key = ?",
                (workspace_id, part_key),
            ).fetchone()
            if existing:
                db.execute(
                    """UPDATE workspace_inventory
                        SET name = ?, mpn = ?, package = ?, quantity = ?, location = ?, updated_at = ?
                        WHERE workspace_id = ? AND part_key = ?""",
                    (req.name.strip(), req.mpn, req.package, req.quantity, req.location, now, workspace_id, part_key),
                )
            else:
                db.execute(
                    """INSERT INTO workspace_inventory
                        (workspace_id, part_key, name, mpn, package, quantity, location, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                    (workspace_id, part_key, req.name.strip(), req.mpn, req.package, req.quantity, req.location, now),
                )
        return SyncedInventoryItem(
            part_key=part_key,
            name=req.name.strip(),
            mpn=req.mpn,
            package=req.package,
            quantity=req.quantity,
            location=req.location,
            updated_at=now,
        )

    def list_deliveries(self, workspace_id: str) -> list[SyncedDelivery]:
        with self.session() as db:
            rows = db.execute(
                """SELECT delivery_id, store, order_ref, items_json, status, received_at
                    FROM workspace_deliveries WHERE workspace_id = ? ORDER BY received_at DESC""",
                (workspace_id,),
            ).fetchall()
        return [
            SyncedDelivery(
                delivery_id=r[0],
                store=r[1],
                order_ref=r[2],
                items=json.loads(r[3]),
                status=r[4],
                received_at=int(r[5]),
            )
            for r in rows
        ]

    def add_delivery(self, workspace_id: str, req: CreateDeliveryRequest) -> SyncedDelivery:
        delivery_id = (req.delivery_id or f"del_{uuid4().hex[:12]}").strip()
        received_at = req.received_at if req.received_at is not None else int(time.time())
        items_json = json.dumps(req.items, ensure_ascii=False)
        with self.session() as db:
            existing = db.execute(
                "SELECT 1 FROM workspace_deliveries WHERE workspace_id = ? AND delivery_id = ?",
                (workspace_id, delivery_id),
            ).fetchone()
            if existing:
                db.execute(
                    """UPDATE workspace_deliveries
                        SET store = ?, order_ref = ?, items_json = ?, status = ?, received_at = ?
                        WHERE workspace_id = ? AND delivery_id = ?""",
                    (req.store.strip(), req.order_ref.strip(), items_json, req.status, received_at, workspace_id, delivery_id),
                )
            else:
                db.execute(
                    """INSERT INTO workspace_deliveries
                        (workspace_id, delivery_id, store, order_ref, items_json, status, received_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (workspace_id, delivery_id, req.store.strip(), req.order_ref.strip(), items_json, req.status, received_at),
                )
        return SyncedDelivery(
            delivery_id=delivery_id,
            store=req.store.strip(),
            order_ref=req.order_ref.strip(),
            items=req.items,
            status=req.status,
            received_at=received_at,
        )

    def export_backup(self, workspace_id: str) -> WorkspaceBackup:
        return WorkspaceBackup(
            schema_version="1.0.0",
            exported_at=int(time.time()),
            workspace_id=workspace_id,
            bom_projects=self.list_bom_projects(workspace_id),
            inventory=self.list_inventory(workspace_id),
            deliveries=self.list_deliveries(workspace_id),
        )

    def restore_backup(self, workspace_id: str, req: RestoreWorkspaceRequest) -> RestoreSummary:
        if req.mode == "replace":
            with self.session() as db:
                db.execute("DELETE FROM workspace_bom_projects WHERE workspace_id = ?", (workspace_id,))
                db.execute("DELETE FROM workspace_inventory WHERE workspace_id = ?", (workspace_id,))
                db.execute("DELETE FROM workspace_deliveries WHERE workspace_id = ?", (workspace_id,))

        for proj in req.backup.bom_projects:
            self.upsert_bom_project(
                workspace_id,
                proj.project_id,
                UpsertBomProjectRequest(name=proj.name, payload=proj.payload, updated_by=proj.updated_by),
            )
        for item in req.backup.inventory:
            self.upsert_inventory(
                workspace_id,
                item.part_key,
                UpsertInventoryRequest(
                    name=item.name,
                    mpn=item.mpn,
                    package=item.package,
                    quantity=item.quantity,
                    location=item.location,
                ),
            )
        for delivery in req.backup.deliveries:
            self.add_delivery(
                workspace_id,
                CreateDeliveryRequest(
                    delivery_id=delivery.delivery_id,
                    store=delivery.store,
                    order_ref=delivery.order_ref,
                    items=delivery.items,
                    status="received"
                    if delivery.status not in {"pending", "partial", "received", "cancelled", "returned"}
                    else delivery.status,  # type: ignore[arg-type]
                    received_at=delivery.received_at,
                ),
            )
        return RestoreSummary(
            mode=req.mode,
            bom_projects_restored=len(req.backup.bom_projects),
            inventory_restored=len(req.backup.inventory),
            deliveries_restored=len(req.backup.deliveries),
        )
