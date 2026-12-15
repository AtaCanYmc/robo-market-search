"""Admission limits across simultaneous searches, including breaker recovery."""

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event, Lock

import pytest

from robo_market_search.shared import provider_health as metrics
from robo_market_search.shared.breaker import CircuitBreaker


@pytest.fixture(autouse=True)
def isolated_provider_state(monkeypatch):
    monkeypatch.setattr(metrics, "_samples", {})
    # The production gate registry is reset only within this test process.
    monkeypatch.setattr(metrics, "_store_slots", {}, raising=False)


def test_same_store_has_at_most_two_running_searches():
    start = Barrier(6)
    release = Event()
    two_running = Event()
    exceeded = Event()
    lock = Lock()
    active = peak = 0

    def search():
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
            if active == 2:
                two_running.set()
            if active > 2:
                exceeded.set()
        try:
            assert release.wait(3)
            return []
        finally:
            with lock:
                active -= 1

    def request(index):
        start.wait(timeout=3)
        # Store spelling must not create a second admission pool.
        store = "Robolink" if index % 2 else " robolink "
        return metrics.run_provider_search(store, search)

    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(request, index) for index in range(6)]
        try:
            assert two_running.wait(2)
            assert not exceeded.wait(0.15)
        finally:
            release.set()
        assert [future.result(timeout=2) for future in futures] == [[]] * 6
    assert peak == 2
    assert active == 0


def test_busy_store_does_not_block_a_different_store():
    release = Event()
    start = Barrier(3)

    def busy():
        start.wait(timeout=2)
        assert release.wait(3)
        return []

    with ThreadPoolExecutor(max_workers=3) as pool:
        busy_calls = [pool.submit(metrics.run_provider_search, "Robotistan", busy) for _ in range(2)]
        try:
            start.wait(timeout=2)
            other = pool.submit(metrics.run_provider_search, "Motorobit", list)
            assert other.result(timeout=1) == []
        finally:
            release.set()
        for future in busy_calls:
            future.result(timeout=2)


def test_provider_exception_releases_its_slot():
    release = Event()
    entered = Event()

    def busy():
        entered.set()
        assert release.wait(3)
        return []

    def fail():
        raise RuntimeError("fixture failure")

    with ThreadPoolExecutor(max_workers=3) as pool:
        first = pool.submit(metrics.run_provider_search, "Robo90", busy)
        try:
            assert entered.wait(1)
            with pytest.raises(RuntimeError, match="fixture failure"):
                pool.submit(metrics.run_provider_search, "Robo90", fail).result(timeout=1)
            assert pool.submit(metrics.run_provider_search, "Robo90", list).result(timeout=1) == []
        finally:
            release.set()
        first.result(timeout=2)
    assert metrics.provider_health("Robo90").failures == 1


def test_queued_search_checks_breaker_after_admission(monkeypatch):
    monkeypatch.setattr(metrics, "MAX_CONCURRENT_SEARCHES_PER_STORE", 1, raising=False)
    breaker = CircuitBreaker(failure_threshold=1)
    monkeypatch.setattr(metrics, "get_breaker", lambda store: breaker)
    entered = Event()
    queued = Event()
    release = Event()
    executed = []

    def fail():
        entered.set()
        assert release.wait(3)
        metrics.mark_search_failure()
        return []

    def next_request():
        queued.set()
        return metrics.run_provider_search("Direncnet", lambda: executed.append(True) or [], guarded=True)

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(metrics.run_provider_search, "Direncnet", fail, guarded=True)
        try:
            assert entered.wait(1)
            second = pool.submit(next_request)
            assert queued.wait(1)
        finally:
            release.set()
        assert first.result(timeout=2) == []
        assert second.result(timeout=2) == []
    assert executed == []
    health = metrics.provider_health("Direncnet")
    assert (health.failures, health.skipped) == (1, 1)
    assert health.last_outcome == "skipped"


def test_half_open_allows_only_one_recovery_probe(monkeypatch):
    now = [0.0]
    breaker = CircuitBreaker(failure_threshold=1, reset_seconds=10, clock=lambda: now[0])
    breaker.record_failure()
    now[0] = 11
    monkeypatch.setattr(metrics, "get_breaker", lambda store: breaker)
    entered = Event()
    release = Event()
    extra_probe = Event()

    def probe():
        entered.set()
        assert release.wait(3)
        return []

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(metrics.run_provider_search, "Ozdisan", probe, guarded=True)
        try:
            assert entered.wait(1)
            second = pool.submit(metrics.run_provider_search, "Ozdisan", lambda: extra_probe.set() or [], guarded=True)
            assert second.result(timeout=1) == []
            assert not extra_probe.is_set()
        finally:
            release.set()
        first.result(timeout=2)
    assert breaker.state() == "closed"
    assert metrics.provider_health("Ozdisan").skipped == 1


def test_sync_async_and_direct_provider_searches_share_the_same_limit(monkeypatch):
    import asyncio
    import importlib
    from types import SimpleNamespace

    from robo_market_search.shared.events import EventDispatcher
    from robo_market_search.unified.client import UnifiedSearchClient

    api = importlib.import_module("robo_market_search.search.api")
    release = Event()
    two_running = Event()
    direct_started = Event()
    lock = Lock()
    active = peak = 0

    def search(*args):
        nonlocal active, peak
        with lock:
            active += 1
            peak = max(peak, active)
            if active == 2:
                two_running.set()
        try:
            assert release.wait(3)
            return []
        finally:
            with lock:
                active -= 1

    fetch_fixture = search

    class DirectStore:
        name = "Robolink"
        search = staticmethod(fetch_fixture)

    monkeypatch.setattr(api.default_registry, "get_by_key", lambda key: DirectStore)

    def client():
        # Construct local fixtures without fetching store bootstrap tokens.
        instance = object.__new__(UnifiedSearchClient)
        instance.use_cache = False
        instance.cache = None
        instance.events = EventDispatcher()
        for name in ("robolink", "robotistan", "robo90", "direncnet", "ozdisan", "motorobit"):
            setattr(instance, name, SimpleNamespace(search=search if name == "robolink" else lambda *args: []))
        from robo_market_search.providers import default_registry

        instance._classes = default_registry.get_all()
        instance._instances = {name: getattr(instance, cls.identifier()) for name, cls in instance._classes.items()}
        return instance

    sync_client, async_client = client(), client()

    def direct():
        direct_started.set()
        return api.search_provider("robolink", "part", limit=1)

    with ThreadPoolExecutor(max_workers=3) as pool:
        first = pool.submit(sync_client.search, "part", 1)
        second = pool.submit(lambda: asyncio.run(async_client.search_async("part", 1)))
        try:
            assert two_running.wait(1)
            third = pool.submit(direct)
            assert direct_started.wait(1)
            from concurrent.futures import TimeoutError

            with pytest.raises(TimeoutError):
                third.result(timeout=0.15)
        finally:
            release.set()
        assert first.result(timeout=2) == []
        assert second.result(timeout=2) == []
        assert third.result(timeout=2) == []
    assert peak == 2
    assert metrics.provider_health("Robolink").successes == 3


def test_gate_wait_is_excluded_from_provider_latency(monkeypatch):
    monkeypatch.setattr(metrics, "MAX_CONCURRENT_SEARCHES_PER_STORE", 1)
    clock = [0.0]
    monkeypatch.setattr(metrics.time, "perf_counter", lambda: clock[0])
    entered = Event()
    release = Event()
    queued = Event()

    def first_search():
        entered.set()
        assert release.wait(3)
        return []

    def next_request():
        queued.set()
        return metrics.run_provider_search("Motorobit", list)

    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(metrics.run_provider_search, "Motorobit", first_search)
        try:
            assert entered.wait(1)
            second = pool.submit(next_request)
            assert queued.wait(1)
            clock[0] = 10.0
        finally:
            release.set()
        first.result(timeout=2)
        second.result(timeout=2)
    # First call took ten virtual seconds; the queued call itself took zero.
    assert [sample[1] for sample in metrics._samples["Motorobit"]] == [10_000.0, 0.0]


class _FakeRedisSortedSet:
    """Thread-safe minimal Redis sorted-set double for distributed admission tests."""

    def __init__(self):
        self._lock = Lock()
        self._sets: dict[str, dict[str, float]] = {}

    def zremrangebyscore(self, key: str, _min_score, max_score: float) -> int:
        with self._lock:
            zset = self._sets.get(key, {})
            expired = [member for member, score in zset.items() if score <= max_score]
            for member in expired:
                del zset[member]
            return len(expired)

    def zcard(self, key: str) -> int:
        with self._lock:
            return len(self._sets.get(key, {}))

    def zadd(self, key: str, mapping: dict[str, float]) -> int:
        with self._lock:
            zset = self._sets.setdefault(key, {})
            zset.update(mapping)
            return len(mapping)

    def zrank(self, key: str, member: str):
        with self._lock:
            zset = self._sets.get(key, {})
            if member not in zset:
                return None
            ordered = sorted(zset.items(), key=lambda item: (item[1], item[0]))
            for idx, (name, _) in enumerate(ordered):
                if name == member:
                    return idx
            return None

    def zrem(self, key: str, member: str) -> int:
        with self._lock:
            zset = self._sets.get(key, {})
            return 1 if zset.pop(member, None) is not None else 0

    def expire(self, key: str, ttl: int) -> bool:
        return True


def test_redis_distributed_admission_caps_concurrency_across_workers():
    from robo_market_search.shared.admission import RedisProviderAdmission

    redis_double = _FakeRedisSortedSet()
    worker_a = RedisProviderAdmission(client=redis_double, max_concurrent=2, poll_interval=0.005, acquire_timeout=2.0)
    worker_b = RedisProviderAdmission(client=redis_double, max_concurrent=2, poll_interval=0.005, acquire_timeout=2.0)

    active = peak = 0
    lock = Lock()
    release = Event()
    two_running = Event()

    def task(worker):
        nonlocal active, peak
        with worker.acquire("Robolink"):
            with lock:
                active += 1
                peak = max(peak, active)
                if active == 2:
                    two_running.set()
            try:
                assert release.wait(2)
            finally:
                with lock:
                    active -= 1

    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = [pool.submit(task, worker_a), pool.submit(task, worker_b), pool.submit(task, worker_a)]
        try:
            assert two_running.wait(1)
            assert redis_double.zcard("robo:admission:robolink") == 2
        finally:
            release.set()
        for f in futures:
            f.result(timeout=2)
    assert peak == 2
    assert redis_double.zcard("robo:admission:robolink") == 0


def test_redis_distributed_admission_recovers_expired_lease_and_times_out():
    from robo_market_search.shared.admission import RedisProviderAdmission

    now = [100.0]
    redis_double = _FakeRedisSortedSet()
    # Simulate a crashed worker leaving a stale lease behind
    redis_double.zadd("robo:admission:ozdisan", {"crashed-worker": 110.0})

    admission = RedisProviderAdmission(
        client=redis_double,
        max_concurrent=1,
        lease_seconds=10.0,
        poll_interval=0.005,
        acquire_timeout=0.02,
        clock=lambda: now[0],
    )
    # Before lease expiry, acquire times out
    with pytest.raises(TimeoutError), admission.acquire("Ozdisan"):
        pass

    # After advancing clock past lease expiry, stale lease is evicted and acquire succeeds
    now[0] = 111.0
    prev = metrics.configure_admission(admission)
    try:
        assert metrics.run_provider_search("Ozdisan", list) == []
    finally:
        metrics.configure_admission(prev)
    assert redis_double.zcard("robo:admission:ozdisan") == 0
