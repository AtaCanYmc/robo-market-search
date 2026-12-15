"""Tests for Procurement Forecasting service and REST endpoints (RM-10)."""

from fastapi.testclient import TestClient

from robo_market_api.app.main import create_app
from robo_market_api.app.services.watchlist import Watchlist
from robo_market_service.forecasting import PricePoint, forecast_offer_procurement

DAY = 86_400


def test_rising_price_trend_and_stockout_probability():
    base = 1_700_000_000
    history = [
        PricePoint(base, 100.0, True),
        PricePoint(base + 5 * DAY, 105.0, False),
        PricePoint(base + 10 * DAY, 110.0, True),
        PricePoint(base + 15 * DAY, 115.0, False),
    ]
    forecast = forecast_offer_procurement("offer-1", history, horizon_days=10)
    assert forecast.price_trend == "rising"
    assert forecast.latest_price == 115.0
    assert forecast.projected_price == 125.0
    assert forecast.daily_price_change == 1.0
    assert forecast.stockout_probability == 0.5
    assert forecast.confidence == "medium"


def test_falling_and_stable_trends():
    base = 1_700_000_000
    falling = forecast_offer_procurement(
        "offer-2",
        [PricePoint(base, 200.0, True), PricePoint(base + 10 * DAY, 180.0, True)],
        horizon_days=10,
    )
    assert falling.price_trend == "falling"
    assert falling.projected_price == 160.0

    stable = forecast_offer_procurement(
        "offer-3",
        [PricePoint(base, 100.0, True), PricePoint(base + 10 * DAY, 100.5, True)],
        horizon_days=10,
    )
    assert stable.price_trend == "stable"


def test_insufficient_data_does_not_fabricate_projection():
    forecast = forecast_offer_procurement("offer-4", [PricePoint(1_700_000_000, 99.0, True)])
    assert forecast.price_trend == "insufficient_data"
    assert forecast.projected_price is None
    assert forecast.confidence == "none"


def test_forecast_rest_endpoints(tmp_path):
    app = create_app()
    watchlist = Watchlist(tmp_path / "watch.db", 60)
    app.state.watchlist = watchlist
    client = TestClient(app)

    # Standalone /analytics/forecast
    base = 1_700_000_000
    resp = client.post(
        "/api/v1/analytics/forecast",
        json={
            "offer_id": "esp32",
            "horizon_days": 10,
            "observations": [
                {"observed_at": base, "price": 100.0, "in_stock": True},
                {"observed_at": base + 10 * DAY, "price": 110.0, "in_stock": True},
            ],
        },
    )
    assert resp.status_code == 200
    assert resp.json()["price_trend"] == "rising"
    assert resp.json()["projected_price"] == 120.0

    # Watchlist-backed /watchlist/offers/{id}/forecast
    headers = {"X-Watch-Key": "11111111-1111-4111-8111-111111111111"}
    offer_id = client.post(
        "/api/v1/watchlist/offers",
        json={
            "store": "robotistan",
            "url": "https://www.robotistan.com/esp32",
            "title": "ESP32",
            "query": "esp32",
        },
        headers=headers,
    ).json()["id"]
    for idx, price in enumerate((100.0, 110.0)):
        client.post(
            f"/api/v1/watchlist/offers/{offer_id}/observations",
            json={"price": price, "observed_at": base + idx * 10 * DAY, "in_stock": True, "source": "bom_tr"},
            headers=headers,
        )
    wf = client.get(f"/api/v1/watchlist/offers/{offer_id}/forecast?horizon_days=10", headers=headers)
    assert wf.status_code == 200
    assert wf.json()["price_trend"] == "rising"
    assert wf.json()["projected_price"] == 120.0
