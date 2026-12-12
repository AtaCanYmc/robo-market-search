"""Per-store search admission and bounded, process-local telemetry."""

from collections import deque
from collections.abc import Callable
from contextvars import ContextVar
from dataclasses import dataclass
from threading import BoundedSemaphore, Lock
import time
from typing import Literal

from robo_market_search.shared.breaker import get_breaker
from robo_market_search.shared.models import Product

WINDOW_SIZE = 100
MAX_CONCURRENT_SEARCHES_PER_STORE = 2
Outcome = Literal["success", "failure", "skipped"]
_failed_search: ContextVar[bool] = ContextVar("failed_provider_search", default=False)
_samples: dict[str, deque[tuple[Outcome, float, float]]] = {}
_store_slots: dict[str, BoundedSemaphore] = {}
_lock = Lock()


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


def mark_search_failure() -> None:
    """Mark a terminal scraper error that is returned to callers as an empty result."""
    _failed_search.set(True)


def _store_slot(store: str) -> BoundedSemaphore:
    key = store.strip().casefold()
    with _lock:
        if key not in _store_slots:
            _store_slots[key] = BoundedSemaphore(MAX_CONCURRENT_SEARCHES_PER_STORE)
        return _store_slots[key]


def run_provider_search(store: str, search: Callable[[], list[Product]], *, guarded: bool = False) -> list[Product]:
    """Admit at most two searches per store, then check the breaker before fetching."""
    with _store_slot(store):
        breaker = get_breaker(store)
        if guarded and not breaker.allow():
            _record(store, "skipped", 0.0)
            return []
        token = _failed_search.set(False)
        started = time.perf_counter()
        outcome: Outcome = "failure"
        try:
            products = search()
            if not _failed_search.get():
                outcome = "success"
            return products
        finally:
            _failed_search.reset(token)
            elapsed = (time.perf_counter() - started) * 1000
            if guarded:
                if outcome == "success":
                    breaker.record_success()
                else:
                    breaker.record_failure()
            _record(store, outcome, elapsed)


def _record(store: str, outcome: Outcome, elapsed: float) -> None:
    with _lock:
        _samples.setdefault(store, deque(maxlen=WINDOW_SIZE)).append((outcome, elapsed, time.time()))


def provider_health(store: str) -> ProviderHealth:
    """Summarize the latest outcomes. Skips have no latency or success denominator."""
    with _lock:
        recent = tuple(_samples.get(store, ()))
    attempts = [sample for sample in recent if sample[0] != "skipped"]
    successes = sum(outcome == "success" for outcome, _, _ in attempts)
    return ProviderHealth(
        provider=store.lower(),
        circuit=get_breaker(store).state(),
        successes=successes,
        failures=len(attempts) - successes,
        skipped=len(recent) - len(attempts),
        success_rate=round(successes / len(attempts), 4) if attempts else None,
        average_latency_ms=round(sum(latency for _, latency, _ in attempts) / len(attempts), 1) if attempts else None,
        last_outcome=recent[-1][0] if recent else None,
        last_attempt_at=attempts[-1][2] if attempts else None,
    )
