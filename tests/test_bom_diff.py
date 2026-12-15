"""Tests for BOM Version Diff service and REST endpoint (RM-06)."""

from fastapi.testclient import TestClient

from robo_market_api.app.main import app
from robo_market_service.bom_diff import BomLine, diff_bom_revisions


def test_reordering_lines_produces_no_diff():
    a = BomLine(name="ESP32-WROOM-32", mpn="ESP32-WROOM-32", quantity=1, unit_price=150.0)
    b = BomLine(name="10k Resistor", mpn="RC0603FR-0710KL", quantity=10, package="0603", unit_price=0.5)

    report = diff_bom_revisions([a, b], [b, a], base_version="rev1", target_version="rev2")
    assert report.added == []
    assert report.removed == []
    assert report.changed == []
    assert report.unchanged_count == 2
    assert report.total_quantity_delta == 0
    assert report.estimated_cost_delta == 0.0


def test_distinct_eda_references_with_same_mpn_tracked_independently():
    base = [
        BomLine(name="10k Resistor", mpn="RC0603FR-0710KL", reference="R1", quantity=1, package="0603", unit_price=0.5),
        BomLine(name="10k Resistor", mpn="RC0603FR-0710KL", reference="R2", quantity=1, package="0603", unit_price=0.5),
    ]
    target = [
        BomLine(name="10k Resistor", mpn="RC0603FR-0710KL", reference="R1", quantity=1, package="0603", unit_price=0.5),
        BomLine(name="10k Resistor", mpn="RC0603FR-0710KL", reference="R2", quantity=1, package="0805", unit_price=0.75),
    ]
    report = diff_bom_revisions(base, target)
    assert report.unchanged_count == 1
    assert len(report.changed) == 1
    assert report.changed[0].key == "ref:R2"
    assert {c.field for c in report.changed[0].changes} == {"package", "unit_price"}
    assert report.estimated_cost_delta == 0.25


def test_added_removed_ambiguous_and_unknown_price_delta():
    base = [
        BomLine(name="DHT22", mpn="AM2302", quantity=2, unit_price=100.0),
        BomLine(name="DupPart", mpn="DUP-1", quantity=1),
        BomLine(name="DupPart", mpn="DUP-1", quantity=1),
    ]
    target = [
        BomLine(name="BME280", mpn="BME280", quantity=1),  # missing unit_price -> cost delta must be None
        BomLine(name="DupPart", mpn="DUP-1", quantity=1),
    ]
    report = diff_bom_revisions(base, target)
    assert len(report.added) == 1
    assert len(report.removed) == 1
    assert report.ambiguous_keys == ["mpn:DUP-1"]
    assert report.estimated_cost_delta is None


def test_bom_diff_rest_endpoint():
    client = TestClient(app)
    resp = client.post(
        "/api/v1/bom/diff",
        json={
            "base_version": "1.0",
            "target_version": "1.1",
            "base_lines": [{"name": "ESP32", "mpn": "ESP32-WROOM-32", "quantity": 1, "unit_price": 140.0}],
            "target_lines": [
                {"name": "ESP32", "mpn": "ESP32-WROOM-32", "quantity": 2, "unit_price": 140.0},
                {"name": "AMS1117", "mpn": "AMS1117-3.3", "quantity": 1, "unit_price": 10.0},
            ],
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["base_version"] == "1.0"
    assert body["target_version"] == "1.1"
    assert len(body["added"]) == 1
    assert len(body["changed"]) == 1
    assert body["total_quantity_delta"] == 2
    assert body["estimated_cost_delta"] == 150.0
