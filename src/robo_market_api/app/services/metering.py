"""SQLite-backed API usage metering and per-workspace quota enforcement."""

from __future__ import annotations

from contextlib import contextmanager
import sqlite3
import time
from typing import TYPE_CHECKING, Optional

from pydantic import BaseModel

if TYPE_CHECKING:
    from collections.abc import Iterator
    from pathlib import Path

METERING_SCHEMA = """
CREATE TABLE IF NOT EXISTS api_usage_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    workspace_id TEXT NOT NULL,
    key_id TEXT NOT NULL,
    method TEXT NOT NULL,
    path TEXT NOT NULL,
    status_code INTEGER NOT NULL,
    recorded_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_usage_ws_time ON api_usage_events(workspace_id, recorded_at);
CREATE INDEX IF NOT EXISTS idx_usage_key_time ON api_usage_events(key_id, recorded_at);
"""


class QuotaStatus(BaseModel):
    allowed: bool
    minute_used: int
    minute_limit: int
    month_used: int
    month_limit: int
    reason: Optional[str] = None


class UsageSummary(BaseModel):
    workspace_id: str
    total_requests: int
    by_endpoint: dict[str, int]
    by_status: dict[str, int]
    period_start: int
    period_end: int


class UsageMeter:
    """Persistent SQLite usage meter and quota checker."""

    def __init__(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self.connection() as db:
            db.executescript(METERING_SCHEMA)

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def record(
        self,
        workspace_id: str,
        key_id: str,
        method: str,
        path: str,
        status_code: int,
        *,
        recorded_at: Optional[int] = None,
    ) -> None:
        ts = recorded_at if recorded_at is not None else int(time.time())
        with self.connection() as db:
            db.execute(
                """INSERT INTO api_usage_events (workspace_id, key_id, method, path, status_code, recorded_at)
                    VALUES (?, ?, ?, ?, ?, ?)""",
                (workspace_id, key_id, method.upper(), path, status_code, ts),
            )

    def check_quota(
        self,
        workspace_id: str,
        key_id: str,
        *,
        rate_limit_per_minute: int,
        monthly_quota: int,
        now: Optional[int] = None,
    ) -> QuotaStatus:
        ts = now if now is not None else int(time.time())
        minute_cutoff = ts - 60
        month_cutoff = ts - 2_592_000  # 30 days
        with self.connection() as db:
            minute_used = int(
                db.execute(
                    "SELECT count(*) FROM api_usage_events WHERE key_id = ? AND recorded_at > ?",
                    (key_id, minute_cutoff),
                ).fetchone()[0]
            )
            month_used = int(
                db.execute(
                    "SELECT count(*) FROM api_usage_events WHERE workspace_id = ? AND recorded_at > ?",
                    (workspace_id, month_cutoff),
                ).fetchone()[0]
            )
        if minute_used >= rate_limit_per_minute:
            return QuotaStatus(
                allowed=False,
                minute_used=minute_used,
                minute_limit=rate_limit_per_minute,
                month_used=month_used,
                month_limit=monthly_quota,
                reason="RATE_LIMIT_EXCEEDED",
            )
        if month_used >= monthly_quota:
            return QuotaStatus(
                allowed=False,
                minute_used=minute_used,
                minute_limit=rate_limit_per_minute,
                month_used=month_used,
                month_limit=monthly_quota,
                reason="QUOTA_EXCEEDED",
            )
        return QuotaStatus(
            allowed=True,
            minute_used=minute_used,
            minute_limit=rate_limit_per_minute,
            month_used=month_used,
            month_limit=monthly_quota,
            reason=None,
        )

    def summary(self, workspace_id: str, *, window_seconds: int = 2_592_000, now: Optional[int] = None) -> UsageSummary:
        end = now if now is not None else int(time.time())
        start = end - window_seconds
        with self.connection() as db:
            rows = db.execute(
                """SELECT method, path, status_code FROM api_usage_events
                    WHERE workspace_id = ? AND recorded_at >= ? AND recorded_at <= ?""",
                (workspace_id, start, end),
            ).fetchall()
        by_endpoint: dict[str, int] = {}
        by_status: dict[str, int] = {}
        for row in rows:
            ep = f"{row['method']} {row['path']}"
            by_endpoint[ep] = by_endpoint.get(ep, 0) + 1
            st = str(row["status_code"])
            by_status[st] = by_status.get(st, 0) + 1
        return UsageSummary(
            workspace_id=workspace_id,
            total_requests=len(rows),
            by_endpoint=by_endpoint,
            by_status=by_status,
            period_start=start,
            period_end=end,
        )
