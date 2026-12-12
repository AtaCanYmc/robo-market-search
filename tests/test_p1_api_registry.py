from datetime import date
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock

from fastapi.testclient import TestClient
import pytest

from robo_market_api.app.dependencies.services import get_search_service
from robo_market_api.app.main import app
from robo_market_api.app.models.requests import OptimizeRequest
from robo_market_api.app.services.search_service import APISearchService
from robo_market_search import ExchangeRates, Product, ShippingInfo, UnifiedSearchClient, search_provider
from robo_market_search.providers.base import BaseStore
from robo_market_search.providers.registry import StoreRegistry, default_registry
from robo_market_search.shared.cache import SearchCache


class FixtureStore(BaseStore):
    name = "FixtureStore"
    website = "https://fixture.example"
    shipping = ShippingInfo(3, 100)

    def search(self, query, limit=10):
        return [Product("LM358N DIP-8", 2, "USD", self.website + "/lm358", self.name, mpn="LM358N")]


def test_late_plugin_registration_propagates_to_search_metadata_shipping_and_cache(tmp_path):
    registry = StoreRegistry()
    sdk = UnifiedSearchClient(use_cache=False, registry=registry)
    assert sdk.search("part") == []
    registry.register(FixtureStore)
    assert sdk.search("part")[0].component.mpn == "LM358N"
    sdk.use_cache = True
    sdk.cache = SearchCache(str(tmp_path / "cache.db"))
    sdk.search("part")
    registry.unregister(FixtureStore.name)
    assert sdk.search("part") == []
    assert sdk.cart_search(["part"]).optimization_status == "infeasible"


def test_default_registry_drives_functional_api_health_shipping_and_watchlist():
    default_registry.register(FixtureStore)
    try:
        assert search_provider("fixturestore", "part")[0].store == "FixtureStore"
        client = TestClient(app)
        providers = client.get("/api/v1/providers").json()["providers"]
        assert any(p["name"] == "fixturestore" and p["base_url"] == FixtureStore.website for p in providers)
        assert "fixturestore" in client.get("/api/v1/optimize/shipping").json()
        assert any(p["provider"] == "fixturestore" for p in client.get("/api/v1/providers/health").json())
        from robo_market_api.app.services.watchlist import offer_url

        assert offer_url("fixturestore", FixtureStore.website + "/lm358")
    finally:
        default_registry.unregister(FixtureStore.name)


def test_rest_search_filters_reach_service_and_validate_ranges():
    service = SimpleNamespace(search=AsyncMock(return_value=[]))
    app.dependency_overrides[get_search_service] = lambda: service
    try:
        client = TestClient(app)
        response = client.post(
            "/api/v1/search",
            json={
                "query": "resistor",
                "filters": {"package": "0603", "specifications": {"resistance_ohm": {"minimum": 9000, "maximum": 11000}}},
            },
        )
        assert response.status_code == 200
        assert service.search.await_args.kwargs["filters"].package == "0603"
        assert (
            client.post(
                "/api/v1/search",
                json={"query": "x", "filters": {"specifications": {"voltage_v": {"minimum": 10, "maximum": 1}}}},
            ).status_code
            == 422
        )
    finally:
        app.dependency_overrides.clear()


def test_rest_cart_optional_budget_currency_and_proof(monkeypatch):
    sdk = UnifiedSearchClient(use_cache=False)
    monkeypatch.setattr(
        sdk,
        "search",
        lambda query, *args, **kwargs: [Product(query, 2, "USD", "https://www.robotistan.com/" + query, "Robotistan")],
    )
    app.dependency_overrides[get_search_service] = lambda: SimpleNamespace(unified_client=sdk)
    try:
        response = TestClient(app).post(
            "/api/v1/optimize",
            json={
                "items": [{"query": "required"}, {"query": "optional", "optional": True}],
                "budget": 11,
                "exchange_rates": {"USD": "5"},
                "exchange_rate_date": "2026-12-11",
                "shipping_overrides": {"robotistan": {"flat_rate": 0, "free_shipping_min": 0}},
            },
        )
        assert response.status_code == 200
        body = response.json()
        assert body["total_cost"] == 10
        assert body["details"]["optimization_status"] == "optimal"
        assert body["details"]["omitted_optional_line_indices"] == [1]
        offer = body["details"]["best_split"]["groups"][0]["items"][0]["product"]
        assert offer["original_currency"] == "USD"
        assert offer["exchange_rate_date"] == "2026-12-11"
    finally:
        app.dependency_overrides.clear()


def test_api_product_currency_is_preserved():
    product = FixtureStore().search("part")[0]
    converted = APISearchService()._convert_product(product)
    assert converted.currency == "USD" and converted.formatted_price.endswith("USD")
    assert converted.component.mpn == "LM358N"


def test_currency_request_pairing_and_explicit_feed_fetch(monkeypatch):
    for payload in (
        {"exchange_rates": {"USD": 5}},
        {"exchange_rate_date": "2026-12-11"},
        {"exchange_rates": {"USD": -1}, "exchange_rate_date": "2026-12-11"},
    ):
        with pytest.raises(ValueError):
            OptimizeRequest(items=["x"], **payload)
    from robo_market_search.shared.currency import TCMB_URL, fetch_tcmb

    class Response:
        text = '<Tarih_Date Tarih="11.12.2026"><Currency CurrencyCode="USD"><Unit>1</Unit><ForexSelling>5</ForexSelling></Currency></Tarih_Date>'

        def raise_for_status(self):
            pass

    calls = []
    monkeypatch.setattr("curl_cffi.requests.get", lambda url, **kwargs: calls.append((url, kwargs)) or Response())
    assert fetch_tcmb(today=date(2026, 12, 12)) == ExchangeRates(
        date(2026, 12, 11), {"TRY": Decimal(1), "TL": Decimal(1), "USD": Decimal(5)}, TCMB_URL
    )
    assert calls == [(TCMB_URL, {"timeout": 10})]


def test_cart_missing_rate_returns_validation_error(monkeypatch):
    sdk = UnifiedSearchClient(use_cache=False)
    monkeypatch.setattr(
        sdk, "search", lambda *args, **kwargs: [Product("part", 2, "EUR", "https://www.robotistan.com/part", "Robotistan")]
    )
    app.dependency_overrides[get_search_service] = lambda: SimpleNamespace(unified_client=sdk)
    try:
        response = TestClient(app).post(
            "/api/v1/optimize", json={"items": ["part"], "exchange_rates": {"USD": "5"}, "exchange_rate_date": "2026-12-11"}
        )
        assert response.status_code == 422
    finally:
        app.dependency_overrides.clear()
