from types import SimpleNamespace

from fastapi.testclient import TestClient

from robo_market_api.app.dependencies.services import get_search_service
from robo_market_api.app.main import create_app
from robo_market_search.shared.models import Product


def offer(title, price=25, suffix="valid", **options):
    return Product(title, price, "TL", f"https://www.robotistan.com/{suffix}", "Robotistan", **options)


def client_with_search(search):
    app = create_app()
    app.dependency_overrides[get_search_service] = lambda: SimpleNamespace(unified_client=SimpleNamespace(search=search))
    return TestClient(app)


def test_listed_alternatives_require_matching_code_package_and_verified_stock():
    def search(query, limit_per_store, *, use_cache):
        assert not use_cache and limit_per_store == 6
        if query == "CD74HC595M":
            return [
                offer("CD74HC595M96 SOIC-16", price=30, stock_quantity=5),
                offer("CD74HC595M96 SOIC-16", price=32, stock_quantity=5),
                offer("CD74HC595M DIP-16", suffix="wrong-package"),
                offer("CD74HC595M ve SN74HC595DW", suffix="ambiguous"),
                offer("CD74HC595M devre kartı", suffix="board"),
                offer("CD74HC595DW", suffix="wrong-code"),
                offer("CD74HC595M", suffix="unknown", stock_confirmed=False),
                offer("CD74HC595M", suffix="empty", stock_quantity=0),
                offer("CD74HC595M", suffix="unavailable", in_stock=False),
                offer("CD74HC595M", suffix="unpriced", price=0),
            ]
        assert query == "74HC595D"
        return [offer("74HCT595D", suffix="wrong-logic")]

    client = client_with_search(search)
    response = client.post("/api/v1/alternatives", json={"identifier": "SN74HC595D", "supply_v": 3.3, "required_quantity": 5})
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "matched"
    assert data["reference"]["datasheet_url"].startswith("https://www.ti.com/")
    assert data["required_quantity"] == 5
    assert "logic_thresholds" in data["uncertainties"]
    assert "board_supply" not in data["uncertainties"]
    in_stock, unverified = data["candidates"]
    assert in_stock["stock_status"] == "in_stock"
    assert [item["price"] for item in in_stock["offers"]] == [30]
    assert in_stock["offers"][0]["stock_quantity"] == 5
    assert unverified["stock_status"] == "unverified"
    assert unverified["offers"] == []
    assert unverified["component"]["datasheet_url"].startswith("https://assets.nexperia.com/")

    response = client.post("/api/v1/alternatives", json={"identifier": "SN74HC595D", "required_quantity": 6})
    assert all(candidate["offers"] == [] for candidate in response.json()["candidates"])
    assert "board_supply" in response.json()["uncertainties"]


def test_unknown_reference_and_invalid_voltage_skip_store_requests():
    def search(*args, **kwargs):
        raise AssertionError("Store search must not run")

    client = client_with_search(search)
    assert client.post("/api/v1/alternatives", json={"identifier": "74HC595"}).json()["status"] == "unknown_part"
    assert (
        client.post("/api/v1/alternatives", json={"identifier": "SN74HC595D", "supply_v": 12}).json()["status"]
        == "voltage_outside_reference"
    )
    assert client.post("/api/v1/alternatives", json={"identifier": " ", "supply_v": -1}).status_code == 422


def test_lookup_failure_retains_reference_and_technical_candidate():
    def search(*args, **kwargs):
        raise OSError("Store transport unavailable")

    response = client_with_search(search).post("/api/v1/alternatives", json={"identifier": "SN74HC14D"})
    assert response.status_code == 200
    data = response.json()
    assert data["reference"]["mpn"] == "SN74HC14D"
    assert data["candidates"][0]["component"]["mpn"] == "74HC14D"
    assert data["candidates"][0]["stock_status"] == "lookup_failed"


def test_unknown_stock_count_only_supports_single_unit():
    client = client_with_search(lambda query, *args, **kwargs: [offer(query)])
    request = {"identifier": "SN74HC14D"}
    data = client.post("/api/v1/alternatives", json=request).json()
    assert data["candidates"][0]["offers"][0]["stock_quantity"] is None
    data = client.post("/api/v1/alternatives", json={**request, "required_quantity": 2}).json()
    assert data["candidates"][0]["stock_status"] == "unverified"
