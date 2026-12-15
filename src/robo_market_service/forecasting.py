"""Deterministic statistical procurement forecasting from historical price/stock observations."""

from __future__ import annotations

from dataclasses import dataclass
from statistics import mean, median, pstdev
from typing import Literal, Optional

PriceTrend = Literal["rising", "falling", "stable", "insufficient_data"]
ForecastConfidence = Literal["high", "medium", "low", "none"]


@dataclass(frozen=True)
class PricePoint:
    observed_at: int
    price: Optional[float] = None
    in_stock: Optional[bool] = None


@dataclass(frozen=True)
class OfferForecast:
    offer_id: str
    sample_count: int
    latest_price: Optional[float]
    projected_price: Optional[float]
    price_trend: PriceTrend
    daily_price_change: Optional[float]
    volatility_pct: Optional[float]
    stockout_probability: Optional[float]
    horizon_days: int
    confidence: ForecastConfidence
    advisory: str


def forecast_offer_procurement(
    offer_id: str,
    history: list[PricePoint],
    *,
    horizon_days: int = 30,
) -> OfferForecast:
    """Project price trend and stockout probability from observed history.

    Returns ``projected_price=None`` when fewer than two valid price observations
    exist so forecasts are never fabricated without historical evidence.
    """
    if type(horizon_days) is not int or not (1 <= horizon_days <= 180):
        raise ValueError("horizon_days must be an integer between 1 and 180")

    ordered = sorted(history, key=lambda p: p.observed_at)
    price_points = [(p.observed_at, p.price) for p in ordered if p.price is not None and p.price > 0]
    stock_points = [p.in_stock for p in ordered if p.in_stock is not None]

    stockout_prob: Optional[float] = (
        round(sum(1 for s in stock_points if s is False) / len(stock_points), 4) if stock_points else None
    )

    if len(price_points) < 2:
        latest = round(price_points[-1][1], 2) if price_points else None
        return OfferForecast(
            offer_id=offer_id,
            sample_count=len(price_points),
            latest_price=latest,
            projected_price=None,
            price_trend="insufficient_data",
            daily_price_change=None,
            volatility_pct=None,
            stockout_probability=stockout_prob,
            horizon_days=horizon_days,
            confidence="none",
            advisory="At least two price observations are required to project a trend.",
        )

    t0 = price_points[0][0]
    days = [(ts - t0) / 86_400.0 for ts, _ in price_points]
    prices = [price for _, price in price_points]
    latest_price = round(prices[-1], 2)

    x_mean = mean(days)
    y_mean = mean(prices)
    denom = sum((x - x_mean) ** 2 for x in days)
    if denom > 1e-9:
        slope = sum((x - x_mean) * (y - y_mean) for x, y in zip(days, prices, strict=True)) / denom
    else:
        slope = 0.0

    projected = max(0.01, round(latest_price + slope * horizon_days, 2))
    rel_change = (projected - latest_price) / latest_price if latest_price > 0 else 0.0
    if rel_change > 0.02:
        trend: PriceTrend = "rising"
    elif rel_change < -0.02:
        trend = "falling"
    else:
        trend = "stable"

    volatility = round((pstdev(prices) / y_mean) * 100.0, 2) if y_mean > 0 else 0.0
    n = len(price_points)
    confidence: ForecastConfidence = "high" if n >= 10 else ("medium" if n >= 4 else "low")

    advisory = (
        f"Statistical projection over {n} observation(s) for +{horizon_days}d: "
        f"trend is {trend} ({latest_price:.2f} -> {projected:.2f}); "
        "projections reflect observed history and are not guaranteed future checkout prices."
    )

    return OfferForecast(
        offer_id=offer_id,
        sample_count=n,
        latest_price=latest_price,
        projected_price=projected,
        price_trend=trend,
        daily_price_change=round(slope, 4),
        volatility_pct=volatility,
        stockout_probability=stockout_prob,
        horizon_days=horizon_days,
        confidence=confidence,
        advisory=advisory,
    )


@dataclass(frozen=True)
class PriceAnomaly:
    observed_at: int
    price: float
    baseline_median: float
    deviation_pct: float
    kind: Literal["spike", "drop"]


def detect_price_anomalies(history: list[PricePoint], *, threshold_pct: float = 25.0) -> list[PriceAnomaly]:
    """Flag price spikes or drops deviating from the observed median by >= threshold_pct."""
    if threshold_pct <= 0:
        raise ValueError("threshold_pct must be positive")
    valid = sorted(
        ((p.observed_at, p.price) for p in history if p.price is not None and p.price > 0),
        key=lambda item: item[0],
    )
    if len(valid) < 3:
        return []
    baseline = float(median([price for _, price in valid]))
    if baseline <= 0:
        return []
    anomalies: list[PriceAnomaly] = []
    for ts, price in valid:
        dev = ((price - baseline) / baseline) * 100.0
        if abs(dev) >= threshold_pct:
            anomalies.append(
                PriceAnomaly(
                    observed_at=ts,
                    price=round(price, 2),
                    baseline_median=round(baseline, 2),
                    deviation_pct=round(dev, 2),
                    kind="spike" if dev > 0 else "drop",
                )
            )
    return anomalies
