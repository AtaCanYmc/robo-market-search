"""Per-store concurrency admission control (in-process semaphore or Redis leases)."""

from __future__ import annotations

from contextlib import AbstractContextManager, contextmanager
import os
from threading import BoundedSemaphore, Lock
import time
from typing import TYPE_CHECKING, Any, Protocol
from uuid import uuid4

if TYPE_CHECKING:
    from collections.abc import Callable, Iterator

DEFAULT_MAX_CONCURRENT_PER_STORE = 2


class ProviderAdmission(Protocol):
    """Per-store admission gate limiting concurrent live searches."""

    def acquire(self, store: str) -> AbstractContextManager[None]: ...


class LocalProviderAdmission:
    """Process-local per-store semaphore (default for single-process deployments)."""

    def __init__(self, max_concurrent: int = DEFAULT_MAX_CONCURRENT_PER_STORE) -> None:
        if max_concurrent < 1:
            raise ValueError("max_concurrent must be at least 1")
        self.max_concurrent = max_concurrent
        self._slots: dict[str, BoundedSemaphore] = {}
        self._lock = Lock()

    def _slot(self, store: str) -> BoundedSemaphore:
        key = store.strip().casefold()
        with self._lock:
            if key not in self._slots:
                self._slots[key] = BoundedSemaphore(self.max_concurrent)
            return self._slots[key]

    @contextmanager
    def acquire(self, store: str) -> Iterator[None]:
        sem = self._slot(store)
        sem.acquire()
        try:
            yield
        finally:
            sem.release()


class RedisProviderAdmission:
    """Distributed per-store admission control backed by Redis sorted-set leases."""

    def __init__(
        self,
        client: Any = None,
        *,
        url: str | None = None,
        max_concurrent: int = DEFAULT_MAX_CONCURRENT_PER_STORE,
        lease_seconds: float = 30.0,
        poll_interval: float = 0.05,
        acquire_timeout: float = 30.0,
        key_prefix: str = "robo:admission:",
        clock: Callable[[], float] = time.time,
    ) -> None:
        if max_concurrent < 1:
            raise ValueError("max_concurrent must be at least 1")
        if client is None:
            import redis  # optional dependency: pip install "robo-market-search[redis]"

            client = redis.Redis.from_url(url or os.environ["ROBO_REDIS_URL"])
        self._r = client
        self.max_concurrent = max_concurrent
        self.lease_seconds = lease_seconds
        self.poll_interval = poll_interval
        self.acquire_timeout = acquire_timeout
        self.key_prefix = key_prefix
        self._clock = clock

    def _key(self, store: str) -> str:
        return f"{self.key_prefix}{store.strip().casefold()}"

    def _try_acquire(self, key: str, token: str) -> bool:
        now = self._clock()
        self._r.zremrangebyscore(key, "-inf", now)
        if int(self._r.zcard(key)) >= self.max_concurrent:
            return False
        self._r.zadd(key, {token: now + self.lease_seconds})
        rank = self._r.zrank(key, token)
        if rank is None or int(rank) >= self.max_concurrent:
            self._r.zrem(key, token)
            return False
        self._r.expire(key, max(1, int(self.lease_seconds) + 5))
        return True

    @contextmanager
    def acquire(self, store: str) -> Iterator[None]:
        key = self._key(store)
        token = f"{os.getpid()}:{uuid4().hex}"
        deadline = time.monotonic() + self.acquire_timeout
        acquired = False
        while True:
            if self._try_acquire(key, token):
                acquired = True
                break
            if time.monotonic() >= deadline:
                raise TimeoutError(f"Timed out waiting for distributed admission slot for {store}")
            time.sleep(self.poll_interval)
        try:
            yield
        finally:
            if acquired:
                self._r.zrem(key, token)


def make_admission(
    *,
    max_concurrent: int = DEFAULT_MAX_CONCURRENT_PER_STORE,
    redis_client: Any = None,
) -> ProviderAdmission:
    """Use Redis admission when configured, otherwise process-local semaphores."""
    if redis_client is not None or os.environ.get("ROBO_REDIS_URL"):
        return RedisProviderAdmission(client=redis_client, max_concurrent=max_concurrent)
    return LocalProviderAdmission(max_concurrent=max_concurrent)
