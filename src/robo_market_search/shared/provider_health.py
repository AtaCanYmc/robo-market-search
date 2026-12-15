"""Per-store search admission and bounded, persistent or process-local telemetry."""

from __future__ import annotations

from collections import deque
from contextvars import ContextVar
from dataclasses import dataclass, field
import json
import os
from pathlib import Path
import sqlite3
from threading import BoundedSemaphore, Lock
import time
from typing import TYPE_CHECKING, Any, Literal, Protocol, cast

from robo_market_search.shared.breaker import get_breaker
from robo_market_search.shared.exceptions import (
    CaptchaDetectedError,
    NetworkError,
    ParsingError,
    PartialResponseError,
    RateLimitError,
    SchemaDriftError,
)
from robo_market_search.shared.exceptions import (
    TimeoutError as RoboTimeoutError,
)
from robo_market_search.shared.models import Product

if TYPE_CHECKING:
    from collections.abc import Callable

    from robo_market_search.shared.admission import ProviderAdmission

WINDOW_SIZE = 100
MAX_CONCURRENT_SEARCHES_PER_STORE = 2
Outcome = Literal["success", "failure", "skipped"]
ErrorKind = Literal[
    "network",
    "timeout",
    "rate_limit",
    "forbidden",
    "parsing",
    "schema_drift",
    "partial_response",
    "unknown",
]
HealthSample = tuple[Outcome, float, float, ErrorKind | None]

_failed_search: ContextVar[ErrorKind | None] = ContextVar("failed_provider_search", default=None)
_last_errors: dict[str, ErrorKind | None] = {}
_samples: dict[str, deque[HealthSample]] = {}
_store_slots: dict[str, BoundedSemaphore] = {}
_lock = Lock()
_health_store: ProviderHealthStore | None = None
_admission: ProviderAdmission | None = None


class ProviderHealthStore(Protocol):
    """Persistence backend for rolling per-store health telemetry."""

    def record(
        self,
        store: str,
        outcome: Outcome,
        elapsed: float,
        recorded_at: float,
        error: ErrorKind | None = None,
    ) -> None: ...

    def samples(self, store: str) -> tuple[HealthSample, ...]: ...

    def clear(self) -> None: ...


class SQLiteProviderHealthStore:
    """SQLite-backed rolling provider health store surviving process restarts."""

    def __init__(self, db_path: Path | str, window_size: int = WINDOW_SIZE) -> None:
        self.db_path = str(db_path)
        self.window_size = window_size
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        if self.db_path != ":memory:":
            conn.execute("PRAGMA journal_mode=WAL")
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS provider_health_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    store TEXT NOT NULL,
                    outcome TEXT NOT NULL,
                    elapsed_ms REAL NOT NULL,
                    recorded_at REAL NOT NULL,
                    error_kind TEXT
                )
                """
            )
            conn.execute("CREATE INDEX IF NOT EXISTS idx_provider_health_store_id ON provider_health_events(store, id DESC)")
            conn.commit()

    def record(
        self,
        store: str,
        outcome: Outcome,
        elapsed: float,
        recorded_at: float,
        error: ErrorKind | None = None,
    ) -> None:
        key = store.strip().casefold()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO provider_health_events (store, outcome, elapsed_ms, recorded_at, error_kind)
                VALUES (?, ?, ?, ?, ?)
                """,
                (key, outcome, elapsed, recorded_at, error),
            )
            conn.execute(
                """
                DELETE FROM provider_health_events
                WHERE store = ? AND id NOT IN (
                    SELECT id FROM provider_health_events
                    WHERE store = ?
                    ORDER BY id DESC
                    LIMIT ?
                )
                """,
                (key, key, self.window_size),
            )
            conn.commit()

    def samples(self, store: str) -> tuple[HealthSample, ...]:
        key = store.strip().casefold()
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT outcome, elapsed_ms, recorded_at, error_kind
                FROM provider_health_events
                WHERE store = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (key, self.window_size),
            ).fetchall()
        return tuple(
            (cast("Outcome", outcome), float(elapsed_ms), float(recorded_at), cast("ErrorKind | None", err))
            for outcome, elapsed_ms, recorded_at, err in reversed(rows)
        )

    def clear(self) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM provider_health_events")
            conn.commit()


class RedisProviderHealthStore:
    """Redis-backed rolling provider health store shared across API workers."""

    def __init__(
        self,
        client: Any = None,
        *,
        url: str | None = None,
        key_prefix: str = "robo:health:",
        window_size: int = WINDOW_SIZE,
    ) -> None:
        if client is None:
            import redis  # optional dependency: pip install "robo-market-search[redis]"

            client = redis.Redis.from_url(url or os.environ["ROBO_REDIS_URL"])
        self._r = client
        self.key_prefix = key_prefix
        self.window_size = window_size

    def _key(self, store: str) -> str:
        return f"{self.key_prefix}{store.strip().casefold()}"

    def record(
        self,
        store: str,
        outcome: Outcome,
        elapsed: float,
        recorded_at: float,
        error: ErrorKind | None = None,
    ) -> None:
        key = self._key(store)
        payload = json.dumps([outcome, elapsed, recorded_at, error])
        self._r.lpush(key, payload)
        self._r.ltrim(key, 0, self.window_size - 1)

    def samples(self, store: str) -> tuple[HealthSample, ...]:
        raw_items = self._r.lrange(self._key(store), 0, self.window_size - 1)
        result: list[HealthSample] = []
        for raw in reversed(raw_items):
            try:
                text = raw.decode("utf-8") if isinstance(raw, bytes) else str(raw)
                outcome, elapsed, recorded_at, err = json.loads(text)
                result.append(
                    (
                        cast("Outcome", outcome),
                        float(elapsed),
                        float(recorded_at),
                        cast("ErrorKind | None", err),
                    )
                )
            except Exception:
                continue
        return tuple(result)

    def clear(self) -> None:
        if hasattr(self._r, "keys"):
            keys = self._r.keys(f"{self.key_prefix}*")
            if keys:
                self._r.delete(*keys)


def configure_health_store(store: ProviderHealthStore | None) -> ProviderHealthStore | None:
    """Install a persistent health store (or None to revert to process-local memory)."""
    global _health_store
    with _lock:
        previous = _health_store
        _health_store = store
    return previous


def make_health_store(
    db_path: Path | str | None = None,
    *,
    redis_client: Any = None,
    window_size: int = WINDOW_SIZE,
) -> ProviderHealthStore:
    """Create a Redis health store when configured, otherwise SQLite."""
    if redis_client is not None or os.environ.get("ROBO_REDIS_URL"):
        return RedisProviderHealthStore(client=redis_client, window_size=window_size)
    if db_path is None:
        db_path = Path.home() / ".local" / "share" / "robo_market_search" / "provider_health.db"
    return SQLiteProviderHealthStore(db_path=db_path, window_size=window_size)


@dataclass(frozen=True)
class ProviderHealth:
    provider: str
    circuit: str
    successes: int
    failures: int
    skipped: int
    success_rate: float | None
    average_latency_ms: float | None
    last_outcome: Outcome | None
    last_attempt_at: float | None
    last_error_kind: ErrorKind | None = None
    error_counts: dict[str, int] = field(default_factory=dict)


def mark_search_failure(error: Exception | None = None) -> None:
    """Mark a terminal scraper error that is returned to callers as an empty result."""
    _failed_search.set(error_kind(error))


def configure_admission(admission: ProviderAdmission | None) -> ProviderAdmission | None:
    """Install a distributed admission controller (or None for process-local semaphores)."""
    global _admission
    with _lock:
        previous = _admission
        _admission = admission
    return previous


def _store_slot(store: str) -> BoundedSemaphore:
    key = store.strip().casefold()
    with _lock:
        if key not in _store_slots:
            _store_slots[key] = BoundedSemaphore(MAX_CONCURRENT_SEARCHES_PER_STORE)
        return _store_slots[key]


def run_provider_search(store: str, search: Callable[[], list[Product]], *, guarded: bool = False) -> list[Product]:
    """Admit at most two searches per store, then check the breaker before fetching."""
    with _lock:
        admission = _admission
    gate = admission.acquire(store) if admission is not None else _store_slot(store)
    with gate:
        breaker = get_breaker(store)
        if guarded and not breaker.allow():
            _record(store, "skipped", 0.0)
            return []
        token = _failed_search.set(None)
        started = time.perf_counter()
        outcome: Outcome = "failure"
        try:
            products = search()
            if not _failed_search.get():
                outcome = "success"
            return products
        except Exception as exc:
            mark_search_failure(exc)
            raise
        finally:
            error = _failed_search.get()
            _failed_search.reset(token)
            elapsed = (time.perf_counter() - started) * 1000
            if guarded:
                if outcome == "success":
                    breaker.record_success()
                else:
                    breaker.record_failure()
            _record(store, outcome, elapsed, error)


def _record(store: str, outcome: Outcome, elapsed: float, error: ErrorKind | None = None) -> None:
    now = time.time()
    with _lock:
        backend = _health_store
        if backend is None:
            _last_errors[store] = error
            _samples.setdefault(store, deque(maxlen=WINDOW_SIZE)).append((outcome, elapsed, now, error))
            return
    backend.record(store, outcome, elapsed, now, error)


def provider_health(store: str) -> ProviderHealth:
    """Summarize the latest outcomes. Skips have no latency or success denominator."""
    with _lock:
        backend = _health_store
        if backend is None:
            recent = tuple(_samples.get(store, ()))
            last_error = _last_errors.get(store)
        else:
            recent = ()
            last_error = None
    if backend is not None:
        recent = backend.samples(store)
        last_error = recent[-1][3] if recent else None
    attempts = [sample for sample in recent if sample[0] != "skipped"]
    successes = sum(outcome == "success" for outcome, _, _, _ in attempts)
    error_counts: dict[str, int] = {}
    for _, _, _, err in attempts:
        if err is not None:
            error_counts[err] = error_counts.get(err, 0) + 1
    return ProviderHealth(
        provider=store.lower(),
        last_error_kind=last_error,
        circuit=get_breaker(store).state(),
        successes=successes,
        failures=len(attempts) - successes,
        skipped=len(recent) - len(attempts),
        success_rate=round(successes / len(attempts), 4) if attempts else None,
        average_latency_ms=round(sum(latency for _, latency, _, _ in attempts) / len(attempts), 1) if attempts else None,
        last_outcome=recent[-1][0] if recent else None,
        last_attempt_at=attempts[-1][2] if attempts else None,
        error_counts=error_counts,
    )


def _http_status(error: Exception | None) -> int | None:
    if error is None:
        return None
    direct = getattr(error, "status_code", None)
    if isinstance(direct, int):
        return direct
    response = getattr(error, "response", None)
    nested = getattr(response, "status_code", None)
    return nested if isinstance(nested, int) else None


def error_kind(error: Exception | None) -> ErrorKind:
    if isinstance(error, PartialResponseError):
        return "partial_response"
    if isinstance(error, SchemaDriftError):
        return "schema_drift"
    if isinstance(error, (RoboTimeoutError, TimeoutError)):
        return "timeout"
    if isinstance(error, RateLimitError) or _http_status(error) == 429:
        return "rate_limit"
    if isinstance(error, CaptchaDetectedError) or _http_status(error) == 403:
        return "forbidden"
    if isinstance(error, (ParsingError, ValueError, TypeError, KeyError)):
        return "parsing"
    if isinstance(error, (NetworkError, OSError)) or (error is not None and "curl_cffi" in type(error).__module__):
        return "network"
    return "unknown"
