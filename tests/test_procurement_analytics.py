"""Tests for Procurement Analytics service and REST endpoint (RM-07)."""

from fastapi.testclient import TestClient

from robo_market_api.app.dependencies.services import get_search_service
from robo_market_api.app.main import create_app
from robo_market_search.shared.models import (
    CartItemResult,
    CartSearchResult,
    Product,
    SplitAssignment,
    SplitCombination,
    SplitStoreGroup,
    StoreCartSummary,
)
from robo_market_service.analytics import build_procurement_report


def test_procurement_report_for_split_cart_with_single_source_risk():
    p1 = Product("ESP32", 100.0, "TL", "https://robotistan.com/esp32", "Robotistan")
    p2 = Product("DHT22", 50.0, "TL", "https://robolink.com/dht22", "Robolink")
    cart = CartSearchResult(
        queries=["ESP32", "DHT22"],
        store_summaries=[
            StoreCartSummary(
                "Robotistan", [CartItemResult("ESP32", p1, 100.0, True, 0, 1)], 100.0, 20.0, 120.0, ["DHT22"], False
            ),
            StoreCartSummary("Robolink", [CartItemResult("DHT22", p2, 50.0, True, 1, 1)], 50.0, 10.0, 60.0, ["ESP32"], False),
        ],
        cheapest_store=None,
        best_split=SplitCombination(
            groups=[
                SplitStoreGroup("Robotistan", [SplitAssignment("ESP32", "Robotistan", 100.0, p1, 0, 1)], 100.0, 20.0, 120.0),
                SplitStoreGroup("Robolink", [SplitAssignment("DHT22", "Robolink", 50.0, p2, 1, 1)], 50.0, 10.0, 60.0),
            ],
            grand_total=180.0,
        ),
        optimization_status="optimal",
        candidate_counts=[3, 1],
        searched_stores=["Robotistan", "Robolink"],
    )

    report = build_procurement_report(cart)
    assert report.recommended_strategy == "split"
    assert report.coverage_ratio == 1.0
    assert report.grand_total == 180.0
    assert report.subtotal_total == 150.0
    assert report.shipping_total == 30.0
    assert report.shipping_share == round(30.0 / 180.0, 4)
    assert len(report.store_breakdown) == 2
    assert len(report.stock_risk_lines) == 1
    assert report.stock_risk_lines[0].query == "DHT22"
    assert report.stock_risk_lines[0].risk_level == "medium"


def test_procurement_report_for_uncovered_infeasible_cart():
    cart = CartSearchResult(
        queries=["RareIC"],
        store_summaries=[],
        unassigned_line_indices=[0],
        optimization_status="infeasible",
        candidate_counts=[0],
    )
    report = build_procurement_report(cart)
    assert report.recommended_strategy == "none"
    assert report.covered_lines == 0
    assert report.uncovered_lines == 1
    assert report.grand_total is None
    assert len(report.stock_risk_lines) == 1
    assert report.stock_risk_lines[0].risk_level == "high"


def test_procurement_analytics_rest_endpoint():
    p1 = Product("ESP32", 100.0, "TL", "https://robotistan.com/esp32", "Robotistan")
    canned = CartSearchResult(
        queries=["ESP32"],
        store_summaries=[
            StoreCartSummary("Robotistan", [CartItemResult("ESP32", p1, 100.0, True, 0, 1)], 100.0, 0.0, 100.0, [], True)
        ],
        cheapest_store=StoreCartSummary(
            "Robotistan", [CartItemResult("ESP32", p1, 100.0, True, 0, 1)], 100.0, 0.0, 100.0, [], True
        ),
        optimization_status="optimal",
        candidate_counts=[2],
    )

    class _FakeUnified:
        def cart_search(self, *args, **kwargs):
            return canned

    class _FakeService:
        unified_client = _FakeUnified()

    app = create_app()
    app.dependency_overrides[get_search_service] = _FakeService
    resp = TestClient(app).post("/api/v1/analytics/procurement", json={"items": ["ESP32"]})
    assert resp.status_code == 200
    body = resp.json()
    assert body["recommended_strategy"] == "single_store"
    assert body["grand_total"] == 100.0
    assert body["shipping_share"] == 0.0
    assert body["stock_risk_lines"] == []
