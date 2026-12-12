from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest

from robo_market_search import ExchangeRates, Product, SearchFilters, ValueRange, parse_tcmb
from robo_market_search.shared.cache import SearchCache
from robo_market_search.shared.components import enrich_product, filter_products, mpn_match, normalize_specifications
from robo_market_search.shared.models import vendor_metadata
from robo_market_service import SearchService, ServiceSearchRequest
from robo_market_service.cache import ServiceCache


def part(name="10 kOhm 0603 1% resistor", **kwargs):
    return Product(name, 2.5, "TL", "https://example.com/r", "Robotistan", **kwargs)


@pytest.mark.parametrize(
    "text,expected",
    [
        ("4k7 direnç", {"resistance_ohm": 4700}),
        ("100 nF 50 V 5%", {"capacitance_f": 1e-7, "voltage_v": 50, "tolerance_percent": 5}),
        ("2.2 uF 500 mA", {"capacitance_f": 2.2e-6, "current_a": 0.5}),
        ("1 MOhm", {"resistance_ohm": 1e6}),
        ("1 mOhm", {"resistance_ohm": 0.001}),
        ("10 kOhm / 20 kOhm", {}),
        ("ESP32 10K", {}),
    ],
)
def test_si_units_are_explicit_and_ambiguous_values_stay_unknown(text, expected):
    assert normalize_specifications(text) == pytest.approx(expected)


def test_identity_is_vendor_independent_and_offer_preserves_supplier_data(tmp_path):
    a = enrich_product(part(mpn="R-10K", manufacturer="Example", minimum_order_quantity=5, order_multiple=5))
    b = enrich_product(replace(a, store="Robolink", price=3, url="https://elsewhere.example/r"))
    assert a.component == b.component
    assert a.to_offer().component == a.component
    assert a.to_offer().price == Decimal("2.5")
    assert a.to_offer().minimum_order_quantity == 5
    cache = SearchCache(str(tmp_path / "cache.db"))
    cache.set("r", 5, [a])
    assert cache.get("r", 5) == [a]
    assert enrich_product(part("mystery board")).component is None


def test_mpn_exact_fuzzy_and_package_boundaries():
    assert mpn_match("LM358", "LM358N amplifier") == "fuzzy"
    assert mpn_match("LM358N", "LM358N amplifier") == "exact"
    assert mpn_match("STM32F401RET6", "STM32F401RCT6 MCU") == "fuzzy"
    products = [part("LM358N DIP-8", mpn="LM358N"), part("LM358N SOIC-8", mpn="LM358N")]
    assert [p.package for p in filter_products(products, SearchFilters(mpn="LM358N", package="DIP8"))] == ["PDIP-8"]
    assert not filter_products(products, SearchFilters(mpn="LM358"))


def test_parametric_filters_reject_unknown_values():
    filters = SearchFilters(package="0603", specifications={"resistance_ohm": ValueRange(9999, 10001)})
    assert len(filter_products([part(), part("mystery 0603"), part("20 kOhm 0603")], filters)) == 1
    with pytest.raises(ValueError):
        ValueRange(10, 1)
    with pytest.raises(ValueError):
        ValueRange(float("nan"))


def test_service_filter_context_isolated_in_cache(monkeypatch, tmp_path):
    service = SearchService(use_cache=False)
    service.use_cache = True
    service.cache = ServiceCache(db_path=str(tmp_path / "service.db"))
    calls = []
    monkeypatch.setattr("robo_market_service.search_service.search", lambda *args, **kwargs: calls.append(1) or [part()])
    req = ServiceSearchRequest("resistor", filters=SearchFilters(package="0603"))
    assert service.search_single(req).total_found == 1
    assert service.search_single(replace(req, filters=SearchFilters(package="0805"))).total_found == 0
    assert service.search_single(req).total_found == 1
    assert len(calls) == 2


def test_currency_snapshot_unit_date_rounding_and_provenance(monkeypatch):
    xml = '<Tarih_Date Tarih="11.12.2026"><Currency CurrencyCode="JPY"><Unit>100</Unit><ForexSelling>25.00</ForexSelling></Currency></Tarih_Date>'
    snapshot = parse_tcmb(xml, today=date(2026, 12, 12))
    converted = snapshot.to_try(replace(part(), price=10.02, currency="JPY"))
    assert converted.price == 2.51
    assert (converted.original_price, converted.original_currency, converted.exchange_rate_date) == (
        10.02,
        "JPY",
        "2026-12-11",
    )
    assert snapshot.try_per_unit["JPY"] == Decimal(".25")
    with pytest.raises(ValueError, match="Missing"):
        snapshot.to_try(replace(part(), currency="EUR"))
    for day in (date(2026, 12, 10), date(2026, 12, 20)):
        with pytest.raises(ValueError):
            parse_tcmb(xml, today=day)
    with pytest.raises(ValueError):
        ExchangeRates(date.today(), {"USD": Decimal("NaN")}, "test")
    with pytest.raises(ValueError):
        parse_tcmb("<!DOCTYPE x>" + xml, today=date(2026, 12, 12))


def test_supplier_metadata_keeps_sku_separate_and_rejects_invalid_moq():
    data = vendor_metadata({"sku": "LOCAL123", "manufacturerPartNumber": "LM358N", "moq": "10", "orderMultiple": 5})
    assert data["sku"] == "LOCAL123" and data["mpn"] == "LM358N"
    assert data["minimum_order_quantity"] == 10
    for value in (0, -1, True, "unknown", 1.5):
        with pytest.raises(ValueError):
            vendor_metadata({"moq": value})


def test_local_sku_is_not_treated_as_a_manufacturer_code():
    assert not filter_products([part("unknown board", sku="LM358N")], SearchFilters(mpn="LM358N"))


def test_sdk_reuses_raw_cache_without_reusing_previous_filters(monkeypatch, tmp_path):
    from robo_market_search import UnifiedSearchClient
    from robo_market_search.providers.base import BaseStore
    from robo_market_search.providers.registry import StoreRegistry

    calls = []

    class Fixture(BaseStore):
        name = "FilterFixture"

        def search(self, query, limit=10):
            calls.append(query)
            return [replace(part(), store=self.name)]

    registry = StoreRegistry()
    registry.register(Fixture)
    client = UnifiedSearchClient(use_cache=False, registry=registry)
    client.use_cache = True
    client.cache = SearchCache(str(tmp_path / "raw.db"))
    assert len(client.search("resistor", filters=SearchFilters(package="0603"))) == 1
    assert not client.search("resistor", filters=SearchFilters(package="0805"))
    assert len(calls) == 1
