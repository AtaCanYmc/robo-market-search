"""Tests for Supplier Reliability Score (RM-05)."""

import pytest

from robo_market_search.shared.provider_health import ProviderHealth
from robo_market_service.reliability import calculate_supplier_reliability


def test_reliability_unknown_without_samples():
    health = ProviderHealth(
        provider="robolink",
        circuit="closed",
        successes=0,
        failures=0,
        skipped=0,
        success_rate=None,
        average_latency_ms=None,
        last_outcome=None,
        last_attempt_at=None,
    )
    rel = calculate_supplier_reliability(health)
    assert rel.score is None
    assert rel.grade == "unknown"
    assert rel.sample_count == 0
    assert rel.schema_stability is None


def test_reliability_high_for_healthy_fast_store():
    health = ProviderHealth(
        provider="robotistan",
        circuit="closed",
        successes=19,
        failures=1,
        skipped=0,
        success_rate=0.95,
        average_latency_ms=420.0,
        last_outcome="success",
        last_attempt_at=1_700_000_000.0,
        error_counts={"timeout": 1},
    )
    rel = calculate_supplier_reliability(health, stock_confirmation_rate=1.0)
    assert rel.grade == "high"
    assert rel.score is not None and rel.score >= 95.0
    assert rel.schema_stability == 1.0
    assert rel.factors["latency_penalty"] == 0.0
    assert rel.factors["circuit_penalty"] == 0.0


def test_reliability_penalizes_schema_drift_open_circuit_and_latency():
    health = ProviderHealth(
        provider="ozdisan",
        circuit="open",
        successes=4,
        failures=6,
        skipped=2,
        success_rate=0.4,
        average_latency_ms=4500.0,
        last_outcome="failure",
        last_attempt_at=1_700_000_000.0,
        last_error_kind="schema_drift",
        error_counts={"schema_drift": 4, "partial_response": 2},
    )
    rel = calculate_supplier_reliability(health)
    assert rel.grade == "low"
    assert rel.score is not None and rel.score < 20.0
    assert rel.schema_stability == 0.4
    assert rel.factors["circuit_penalty"] == 20.0
    assert rel.factors["schema_penalty"] == 15.0
    assert rel.factors["latency_penalty"] == 10.0


def test_reliability_rejects_invalid_stock_confirmation_rate():
    health = ProviderHealth("robo90", "closed", 1, 0, 0, 1.0, 100.0, "success", 1.0)
    with pytest.raises(ValueError, match=r"between 0\.0 and 1\.0"):
        calculate_supplier_reliability(health, stock_confirmation_rate=1.5)
