from dataclasses import asdict, replace
from pathlib import Path

from fastapi.testclient import TestClient

from robo_market_api.app.main import create_app
from robo_market_search import Product
from robo_market_service.circuit import CircuitPart, CircuitSpec, SignalConnection
from robo_market_service.component_alternatives import catalog_component, compare_components, is_verified_offer

client = TestClient(create_app())
TEXT = (Path(__file__).parent / "fixtures/datasheets/hc00-text.txt").read_text()


def test_offline_engineering_endpoints_and_openapi(monkeypatch):
    monkeypatch.setattr("curl_cffi.requests.get", lambda *a, **k: (_ for _ in ()).throw(AssertionError("network forbidden")))
    payload = {"mpn": "SN74HC00D", "source_url": "https://www.ti.com/lit/ds/symlink/sn74hc00.pdf", "text": TEXT}
    response = client.post("/api/v1/datasheets/extract", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "complete"
    assert response.json()["min_supply_v"] == 2
    assert (
        client.post("/api/v1/datasheets/extract", json={**payload, "source_url": "http://localhost/private"}).status_code
        == 422
    )
    spec = CircuitSpec(
        [CircuitPart("U1", "SN74HC00D", 12), CircuitPart("U2", "74HC00D", 5)], [SignalConnection("U1", 3, "U2", 1)]
    )
    response = client.post("/api/v1/compatibility/check", json=asdict(spec))
    assert response.status_code == 200 and response.json()["status"] == "incompatible"
    assert "supply_range" in {f["code"] for f in response.json()["findings"]}
    assert "/api/v1/compatibility/check" in client.get("/openapi.json").json()["paths"]


def test_engineering_requests_validate_circuit_references_and_limits():
    for payload in (
        {"parts": []},
        {
            "parts": [{"ref": "U1", "mpn": "x"}],
            "connections": [{"source": "U1", "source_pin": 1, "target": "U2", "target_pin": 1}],
        },
        {"parts": [{"ref": "U1", "mpn": "x", "levels": {"at_supply_v": 5, "vil_max_v": 4, "vih_min_v": 2}}]},
    ):
        assert client.post("/api/v1/compatibility/check", json=payload).status_code == 422
    assert (
        client.post("/api/v1/compatibility/check", json={"parts": [{"ref": "U1", "mpn": "unknown"}]}).json()["status"]
        == "unknown"
    )


def test_added_nand_and_inverter_families_stay_separate():
    for code in ("00", "04"):
        for suffix in ("D", "PW"):
            result = compare_components(f"SN74HC{code}{suffix}", 3.3)
            assert result.status == "matched"
            assert [p.mpn for p in result.candidates] == [f"74HC{code}{suffix}"]
            assert all(p.pinout == result.reference.pinout for p in result.candidates)
        assert compare_components(f"SN74HC{code}D DIP-14", 5).status == "ambiguous_part"
        assert compare_components(f"SN74HC{code}D SN74HC{code}DW", 5).status == "ambiguous_part"
    assert compare_components("SN74HC04D", 5).candidates[0].family != catalog_component("SN74HC14D").family
    part = catalog_component("74HC00D")
    p = Product("74HC00D SOIC-14", 5, "TL", "https://example.com/gate", "Robotistan")
    assert is_verified_offer(part, p, quantity=1)
    for bad in (
        replace(p, name="74HCT00D"),
        replace(p, name="74HC00D board"),
        replace(p, name="74HC00D TSSOP-14"),
        replace(p, stock_confirmed=False, stock_status="unknown"),
    ):
        assert not is_verified_offer(part, bad, quantity=1)


def test_added_alternative_integrates_with_exact_cart_contract(monkeypatch):
    from types import SimpleNamespace

    from robo_market_api.app.dependencies.services import get_search_service
    from robo_market_search import UnifiedSearchClient

    sdk = UnifiedSearchClient(use_cache=False)
    monkeypatch.setattr(
        sdk,
        "search",
        lambda query, *a, **k: [
            Product(query + " SOIC-14", 5, "TL", "https://www.robotistan.com/" + query, "Robotistan", stock_quantity=10)
        ],
    )
    app = create_app()
    app.dependency_overrides[get_search_service] = lambda: SimpleNamespace(unified_client=sdk)
    response = TestClient(app).post(
        "/api/v1/optimize", json={"items": [{"query": "74HC00D", "quantity": 2, "exact_mpn": True}]}
    )
    assert response.status_code == 200 and response.json()["recommended"] is not None
    assert response.json()["details"]["best_split"]["groups"][0]["items"][0]["quantity"] == 2


def test_complete_operating_limits_can_pass_through_rest_schema():
    from robo_market_service.circuit import LogicLevels

    levels = LogicLevels(
        5,
        vil_max_v=1,
        vih_min_v=3.5,
        vol_max_v=0.2,
        voh_min_v=4.5,
        input_min_v=0,
        input_max_v=5.5,
        output_min_v=0,
        output_max_v=5,
        max_output_ma=4,
    )
    spec = CircuitSpec(
        [CircuitPart("U1", "SN74HC00D", 5, levels), CircuitPart("U2", "74HC00D", 5, levels)],
        [SignalConnection("U1", 3, "U2", 1, 1)],
    )
    response = client.post("/api/v1/compatibility/check", json=asdict(spec))
    assert response.status_code == 200
    assert response.json() == {"status": "compatible", "findings": [], "checked_connections": 1}


def test_sop_and_wider_body_text_do_not_pass_as_narrow_soic():
    part = catalog_component("74HC00D")
    for title in ("74HC00D SOP-14", "74HC00D SOIC-14 5.3 mm", "74HC00D SOIC-14 7.5 mm"):
        assert not is_verified_offer(part, Product(title, 5, "TL", "https://example.com/gate", "Robotistan"), quantity=1)
