"""Tests for Universal Component Search query parser and price anomaly detection."""

from fastapi.testclient import TestClient

from robo_market_api.app.main import app
from robo_market_search.shared.components import parse_universal_query
from robo_market_service.forecasting import PricePoint, detect_price_anomalies


def test_parse_universal_query_extracts_package_and_si_specs():
    filters = parse_universal_query("10kΩ resistor 0603 1% 5V")
    assert filters.package == "0603"
    assert filters.mpn is None
    assert "resistance_ohm" in filters.specifications
    assert filters.specifications["resistance_ohm"].minimum == 9900.0
    assert filters.specifications["resistance_ohm"].maximum == 10100.0
    assert filters.specifications["tolerance_percent"].minimum == 1.0
    assert filters.specifications["voltage_v"].minimum == 4.95


def test_parse_universal_query_extracts_explicit_mpn():
    filters = parse_universal_query("Espressif ESP32-WROOM-32 WiFi Module")
    assert filters.mpn == "ESP32-WROOM-32"


def test_detect_price_anomalies_flags_spikes_and_drops():
    history = [
        PricePoint(100, 100.0),
        PricePoint(200, 102.0),
        PricePoint(300, 99.0),
        PricePoint(400, 160.0),  # +60% spike
        PricePoint(500, 60.0),  # -40% drop
    ]
    anomalies = detect_price_anomalies(history, threshold_pct=25.0)
    assert len(anomalies) == 2
    assert anomalies[0].kind == "spike"
    assert anomalies[0].price == 160.0
    assert anomalies[1].kind == "drop"
    assert anomalies[1].price == 60.0

    # Fewer than 3 points -> no false alarms
    assert detect_price_anomalies(history[:2]) == []


def test_universal_search_and_anomaly_rest_endpoints():
    client = TestClient(app)

    pq = client.post("/api/v1/analytics/parse-query", json={"query": "100nF 0805 50V"})
    assert pq.status_code == 200
    assert pq.json()["package"] == "0805"
    assert "capacitance_f" in pq.json()["specifications"]

    an = client.post(
        "/api/v1/analytics/anomalies",
        json={
            "threshold_pct": 25.0,
            "observations": [
                {"observed_at": 1, "price": 100.0},
                {"observed_at": 2, "price": 100.0},
                {"observed_at": 3, "price": 150.0},
            ],
        },
    )
    assert an.status_code == 200
    assert len(an.json()) == 1
    assert an.json()[0]["kind"] == "spike"
