"""Deterministic supplier reliability scoring derived from provider health telemetry."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Optional

from robo_market_search.providers.registry import default_registry
from robo_market_search.shared.provider_health import ProviderHealth, provider_health

ReliabilityGrade = Literal["high", "medium", "low", "unknown"]


@dataclass(frozen=True)
class SupplierReliability:
    """Transparent store reliability summary derived from observed telemetry."""

    provider: str
    score: Optional[float]
    grade: ReliabilityGrade
    sample_count: int
    success_rate: Optional[float]
    schema_stability: Optional[float]
    circuit: str
    average_latency_ms: Optional[float]
    factors: dict[str, Any] = field(default_factory=dict)


def calculate_supplier_reliability(
    health: ProviderHealth,
    *,
    stock_confirmation_rate: Optional[float] = None,
) -> SupplierReliability:
    """Compute a 0-100 reliability score from provider health without fabricating data."""
    if stock_confirmation_rate is not None and not (0.0 <= stock_confirmation_rate <= 1.0):
        raise ValueError("stock_confirmation_rate must be between 0.0 and 1.0")

    attempts = health.successes + health.failures
    if attempts == 0:
        return SupplierReliability(
            provider=health.provider,
            score=None,
            grade="unknown",
            sample_count=0,
            success_rate=None,
            schema_stability=None,
            circuit=health.circuit,
            average_latency_ms=health.average_latency_ms,
            factors={"error_counts": dict(health.error_counts)},
        )

    success_rate = round(health.successes / attempts, 4)
    schema_errors = health.error_counts.get("schema_drift", 0) + health.error_counts.get("partial_response", 0)
    schema_stability = round(max(0.0, 1.0 - (schema_errors / attempts)), 4)

    base = (health.successes / attempts) * 100.0
    schema_penalty = round((schema_errors / attempts) * 25.0, 2)
    circuit_penalty = 20.0 if health.circuit == "open" else (10.0 if health.circuit == "half_open" else 0.0)
    latency_penalty = (
        round(min(15.0, max(0.0, (health.average_latency_ms - 1500.0) / 300.0)), 2)
        if health.average_latency_ms is not None
        else 0.0
    )
    stock_adjustment = round((stock_confirmation_rate - 0.5) * 10.0, 2) if stock_confirmation_rate is not None else 0.0

    raw_score = base - schema_penalty - circuit_penalty - latency_penalty + stock_adjustment
    score = round(max(0.0, min(100.0, raw_score)), 1)
    grade: ReliabilityGrade = "high" if score >= 80.0 else ("medium" if score >= 55.0 else "low")

    factors: dict[str, Any] = {
        "error_counts": dict(health.error_counts),
        "schema_penalty": schema_penalty,
        "circuit_penalty": circuit_penalty,
        "latency_penalty": latency_penalty,
    }
    if stock_confirmation_rate is not None:
        factors["stock_confirmation_rate"] = round(stock_confirmation_rate, 4)
        factors["stock_adjustment"] = stock_adjustment

    return SupplierReliability(
        provider=health.provider,
        score=score,
        grade=grade,
        sample_count=attempts,
        success_rate=success_rate,
        schema_stability=schema_stability,
        circuit=health.circuit,
        average_latency_ms=health.average_latency_ms,
        factors=factors,
    )


def all_supplier_reliability() -> list[SupplierReliability]:
    """Return reliability scores for all registered stores."""
    return [calculate_supplier_reliability(provider_health(store)) for store in default_registry.list_stores()]
