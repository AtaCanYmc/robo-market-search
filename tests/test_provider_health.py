from concurrent.futures import ThreadPoolExecutor

import pytest

from robo_market_search.robolink.client import RobolinkClient
from robo_market_search.shared import provider_health as metrics
from robo_market_search.shared.breaker import CircuitBreaker


@pytest.fixture(autouse=True)
def isolated_samples(monkeypatch):
    monkeypatch.setattr(metrics, "_samples", {})


def test_breaker_and_metrics_distinguish_empty_failure_and_skip(monkeypatch):
    now = [0.0]
    breaker = CircuitBreaker(failure_threshold=2, reset_seconds=10.0, clock=lambda: now[0])
    monkeypatch.setattr(metrics, "get_breaker", lambda store: breaker)

    def fail():
        raise RuntimeError("store offline")

    assert metrics.run_provider_search("Robolink", list, guarded=True) == []
    for _ in range(2):
        with pytest.raises(RuntimeError):
            metrics.run_provider_search("Robolink", fail, guarded=True)

    assert metrics.run_provider_search("Robolink", fail, guarded=True) == []
    health = metrics.provider_health("Robolink")
    assert (health.circuit, health.successes, health.failures, health.skipped) == ("open", 1, 2, 1)
    assert health.success_rate == 0.3333
    assert health.average_latency_ms is not None
    assert health.last_outcome == "skipped"

    now[0] = 10.0
    assert metrics.provider_health("Robolink").circuit == "half_open"
    metrics.run_provider_search("Robolink", list, guarded=True)
    assert metrics.provider_health("Robolink").circuit == "closed"


def test_suppressed_scraper_exception_is_a_failure(monkeypatch):
    def timeout(*args, **kwargs):
        raise TimeoutError

    monkeypatch.setattr("robo_market_search.robolink.client.requests.get", timeout)
    assert metrics.run_provider_search("Robolink", lambda: RobolinkClient().search("ESP32")) == []
    assert metrics.provider_health("Robolink").failures == 1


def test_concurrent_samples_are_bounded():
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda _: metrics.run_provider_search("Motorobit", list), range(150)))
    assert metrics.provider_health("Motorobit").successes == metrics.WINDOW_SIZE


def test_sqlite_health_store_persists_across_restarts_and_counts_error_kinds(tmp_path):
    from robo_market_search.shared.exceptions import (
        CaptchaDetectedError,
        PartialResponseError,
        RateLimitError,
        SchemaDriftError,
    )
    from robo_market_search.shared.exceptions import TimeoutError as RoboTimeoutError

    db = tmp_path / "health.db"
    first_store = metrics.SQLiteProviderHealthStore(db, window_size=50)
    prev = metrics.configure_health_store(first_store)
    try:
        assert metrics.run_provider_search("Robolink", list) == []
        for exc in (
            RoboTimeoutError("slow"),
            RateLimitError("429"),
            CaptchaDetectedError("403"),
            SchemaDriftError("missing"),
            PartialResponseError("partial"),
        ):
            with pytest.raises(type(exc)):
                metrics.run_provider_search("Robolink", lambda e=exc: (_ for _ in ()).throw(e))

        # Simulate process restart with a fresh SQLiteProviderHealthStore pointing at the same DB
        restarted_store = metrics.SQLiteProviderHealthStore(db, window_size=50)
        metrics.configure_health_store(restarted_store)
        health = metrics.provider_health("Robolink")
        assert health.successes == 1
        assert health.failures == 5
        assert health.last_error_kind == "partial_response"
        assert health.error_counts == {
            "timeout": 1,
            "rate_limit": 1,
            "forbidden": 1,
            "schema_drift": 1,
            "partial_response": 1,
        }
    finally:
        metrics.configure_health_store(prev)


def test_redis_health_store_persists_rolling_window():
    class FakeRedis:
        def __init__(self):
            self.lists = {}

        def lpush(self, key, value):
            self.lists.setdefault(key, []).insert(0, value.encode("utf-8"))

        def ltrim(self, key, start, end):
            self.lists[key] = self.lists.get(key, [])[start : end + 1]

        def lrange(self, key, start, end):
            return list(self.lists.get(key, [])[start : end + 1])

        def keys(self, pattern):
            prefix = pattern.rstrip("*")
            return [k for k in self.lists if k.startswith(prefix)]

        def delete(self, *keys):
            for k in keys:
                self.lists.pop(k, None)

    fake = FakeRedis()
    store = metrics.RedisProviderHealthStore(client=fake, window_size=3)
    prev = metrics.configure_health_store(store)
    try:
        for _ in range(4):
            metrics.run_provider_search("Robotistan", list)
        health = metrics.provider_health("Robotistan")
        assert health.successes == 3
        assert health.failures == 0
        assert health.error_counts == {}
    finally:
        metrics.configure_health_store(prev)
