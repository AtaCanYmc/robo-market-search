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
