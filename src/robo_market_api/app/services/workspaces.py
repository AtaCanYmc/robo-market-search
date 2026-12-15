"""SQLite-backed multi-user workspaces and hashed API key authentication."""

from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import secrets
import sqlite3
import time
from typing import TYPE_CHECKING, Literal, Optional
from uuid import uuid4

from pydantic import BaseModel

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

WorkspaceRole = Literal["owner", "admin", "member", "viewer"]

SCHEMA = """
CREATE TABLE IF NOT EXISTS workspaces (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    owner_id TEXT NOT NULL,
    created_at INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS workspace_members (
    workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    user_id TEXT NOT NULL,
    role TEXT NOT NULL,
    added_at INTEGER NOT NULL,
    PRIMARY KEY (workspace_id, user_id)
);
CREATE TABLE IF NOT EXISTS workspace_api_keys (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id) ON DELETE CASCADE,
    name TEXT NOT NULL,
    key_prefix TEXT NOT NULL,
    key_hash TEXT NOT NULL UNIQUE,
    role TEXT NOT NULL,
    rate_limit_per_minute INTEGER NOT NULL DEFAULT 60,
    monthly_quota INTEGER NOT NULL DEFAULT 10000,
    created_at INTEGER NOT NULL,
    revoked_at INTEGER
);
CREATE INDEX IF NOT EXISTS idx_workspace_keys_ws ON workspace_api_keys(workspace_id);
"""


class WorkspaceSummary(BaseModel):
    id: str
    name: str
    owner_id: str
    created_at: int


class WorkspaceMember(BaseModel):
    workspace_id: str
    user_id: str
    role: WorkspaceRole
    added_at: int


class ApiKeySummary(BaseModel):
    id: str
    workspace_id: str
    name: str
    key_prefix: str
    role: WorkspaceRole
    rate_limit_per_minute: int
    monthly_quota: int
    created_at: int
    revoked_at: Optional[int] = None


class CreatedApiKey(ApiKeySummary):
    api_key: str


class AuthenticatedPrincipal(BaseModel):
    workspace_id: str
    key_id: str
    role: WorkspaceRole
    rate_limit_per_minute: int
    monthly_quota: int


def hash_api_key(raw_key: str) -> str:
    return sha256(raw_key.encode("utf-8")).hexdigest()


class WorkspaceStore:
    """Persistent SQLite store for workspaces, members, and hashed API keys."""

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.connection() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys = ON")
            with db:
                yield db
        finally:
            db.close()

    def create_workspace(self, name: str, owner_id: str) -> WorkspaceSummary:
        ws_id = f"ws_{uuid4().hex[:12]}"
        now = int(time.time())
        with self.connection() as db:
            db.execute(
                "INSERT INTO workspaces (id, name, owner_id, created_at) VALUES (?, ?, ?, ?)",
                (ws_id, name.strip(), owner_id.strip(), now),
            )
            db.execute(
                "INSERT INTO workspace_members (workspace_id, user_id, role, added_at) VALUES (?, ?, 'owner', ?)",
                (ws_id, owner_id.strip(), now),
            )
        return WorkspaceSummary(id=ws_id, name=name.strip(), owner_id=owner_id.strip(), created_at=now)

    def get_workspace(self, workspace_id: str) -> Optional[WorkspaceSummary]:
        with self.connection() as db:
            row = db.execute("SELECT id, name, owner_id, created_at FROM workspaces WHERE id = ?", (workspace_id,)).fetchone()
            return WorkspaceSummary(**dict(row)) if row else None

    def list_workspaces(self, user_id: Optional[str] = None) -> list[WorkspaceSummary]:
        with self.connection() as db:
            if user_id:
                rows = db.execute(
                    """SELECT w.id, w.name, w.owner_id, w.created_at
                        FROM workspaces w
                        JOIN workspace_members m ON m.workspace_id = w.id
                        WHERE m.user_id = ?
                        ORDER BY w.created_at DESC""",
                    (user_id,),
                )
            else:
                rows = db.execute("SELECT id, name, owner_id, created_at FROM workspaces ORDER BY created_at DESC")
            return [WorkspaceSummary(**dict(row)) for row in rows]

    def add_member(self, workspace_id: str, user_id: str, role: WorkspaceRole = "member") -> Optional[WorkspaceMember]:
        now = int(time.time())
        with self.connection() as db:
            if not db.execute("SELECT 1 FROM workspaces WHERE id = ?", (workspace_id,)).fetchone():
                return None
            db.execute(
                """INSERT INTO workspace_members (workspace_id, user_id, role, added_at)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(workspace_id, user_id) DO UPDATE SET role = excluded.role""",
                (workspace_id, user_id.strip(), role, now),
            )
        return WorkspaceMember(workspace_id=workspace_id, user_id=user_id.strip(), role=role, added_at=now)

    def list_members(self, workspace_id: str) -> Optional[list[WorkspaceMember]]:
        with self.connection() as db:
            if not db.execute("SELECT 1 FROM workspaces WHERE id = ?", (workspace_id,)).fetchone():
                return None
            rows = db.execute(
                "SELECT workspace_id, user_id, role, added_at FROM workspace_members WHERE workspace_id = ? ORDER BY added_at",
                (workspace_id,),
            )
            return [WorkspaceMember(**dict(row)) for row in rows]

    def create_api_key(
        self,
        workspace_id: str,
        name: str,
        *,
        role: WorkspaceRole = "member",
        rate_limit_per_minute: int = 60,
        monthly_quota: int = 10_000,
    ) -> Optional[CreatedApiKey]:
        raw_key = f"rms_{secrets.token_hex(16)}"
        key_id = f"key_{uuid4().hex[:12]}"
        key_prefix = raw_key[:10]
        now = int(time.time())
        with self.connection() as db:
            if not db.execute("SELECT 1 FROM workspaces WHERE id = ?", (workspace_id,)).fetchone():
                return None
            db.execute(
                """INSERT INTO workspace_api_keys
                    (id, workspace_id, name, key_prefix, key_hash, role, rate_limit_per_minute, monthly_quota, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    key_id,
                    workspace_id,
                    name.strip(),
                    key_prefix,
                    hash_api_key(raw_key),
                    role,
                    rate_limit_per_minute,
                    monthly_quota,
                    now,
                ),
            )
        return CreatedApiKey(
            id=key_id,
            workspace_id=workspace_id,
            name=name.strip(),
            key_prefix=key_prefix,
            role=role,
            rate_limit_per_minute=rate_limit_per_minute,
            monthly_quota=monthly_quota,
            created_at=now,
            revoked_at=None,
            api_key=raw_key,
        )

    def list_api_keys(self, workspace_id: str) -> Optional[list[ApiKeySummary]]:
        with self.connection() as db:
            if not db.execute("SELECT 1 FROM workspaces WHERE id = ?", (workspace_id,)).fetchone():
                return None
            rows = db.execute(
                """SELECT id, workspace_id, name, key_prefix, role,
                    rate_limit_per_minute, monthly_quota, created_at, revoked_at
                    FROM workspace_api_keys WHERE workspace_id = ? ORDER BY created_at DESC""",
                (workspace_id,),
            )
            return [ApiKeySummary(**dict(row)) for row in rows]

    def revoke_api_key(self, workspace_id: str, key_id: str) -> bool:
        now = int(time.time())
        with self.connection() as db:
            return bool(
                db.execute(
                    "UPDATE workspace_api_keys SET revoked_at = ? WHERE workspace_id = ? AND id = ? AND revoked_at IS NULL",
                    (now, workspace_id, key_id),
                ).rowcount
            )

    def authenticate_key(self, raw_key: str) -> Optional[AuthenticatedPrincipal]:
        if not raw_key or not raw_key.strip():
            return None
        digest = hash_api_key(raw_key.strip())
        with self.connection() as db:
            row = db.execute(
                """SELECT id AS key_id, workspace_id, role, rate_limit_per_minute, monthly_quota
                    FROM workspace_api_keys
                    WHERE key_hash = ? AND revoked_at IS NULL""",
                (digest,),
            ).fetchone()
            return AuthenticatedPrincipal(**dict(row)) if row else None
