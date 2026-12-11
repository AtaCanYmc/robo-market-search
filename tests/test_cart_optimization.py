import json
import sqlite3

import pytest

from robo_market_search.shared.cache import SearchCache
from robo_market_search.shared.models import Product, ShippingInfo
from robo_market_search.unified.client import UnifiedSearchClient


def offer(name, store, price, count=None, *, in_stock=True, currency="TL"):
    return Product(name, price, currency, f"https://{store}.example/{name}", store, in_stock=in_stock, stock_quantity=count)


def test_duplicate_lines_share_inventory_and_use_quantity_for_shipping(monkeypatch):
    offers = [
        offer("sold-out", "Robotistan", 1, 0, in_stock=False),
        offer("too-few", "Robotistan", 2, 1),
        offer("cheapest", "Robotistan", 50, 3),
        offer("other", "Robolink", 60, 2),
    ]
    calls = []

    def search(query, limit):
        calls.append(query)
        return offers

    client = UnifiedSearchClient(use_cache=False)
    monkeypatch.setattr(client, "search", search)
    result = client.cart_search(
        ["ESP32", "ESP32"],
        quantities=[2, 2],
        shipping_overrides={"Robotistan": ShippingInfo(20, 100), "Robolink": ShippingInfo(10, 121)},
    )

    assert calls == ["ESP32"]
    assert result.cheapest_store is None
    assert result.unassigned_line_indices == []
    assert result.best_split is not None
    assert result.best_split.grand_total == 230
    assert [(g.store, g.subtotal, g.shipping) for g in result.best_split.groups] == [
        ("Robotistan", 100, 0),
        ("Robolink", 120, 10),
    ]
    assert [(i.line_index, i.quantity) for g in result.best_split.groups for i in g.items] == [(0, 2), (1, 2)]


def test_shared_offer_is_not_counted_twice_across_different_queries(monkeypatch):
    client = UnifiedSearchClient(use_cache=False)
    monkeypatch.setattr(client, "search", lambda *args: [offer("same-product", "Robotistan", 2, 3)])

    result = client.cart_search(["A", "B"], quantities=[2, 2])

    assert result.cheapest_store is None
    assert result.best_split is None
    assert result.unassigned_line_indices == [1]


def test_threshold_at_kurus_boundary_and_invalid_offers(monkeypatch):
    client = UnifiedSearchClient(use_cache=False)
    monkeypatch.setattr(
        client,
        "search",
        lambda *args: [
            offer("zero-price", "Robotistan", 0, 100),
            offer("foreign-currency", "Robotistan", 0.01, 100, currency="USD"),
            offer("unknown-quantity", "Robotistan", 0.10),
        ],
    )

    result = client.cart_search(["A"], quantities=[3], shipping_overrides={"Robotistan": ShippingInfo(10, 0.30)})

    assert result.cheapest_store is not None
    assert result.cheapest_store.shipping_cost == 0
    assert result.cheapest_store.total_with_shipping == 0.30
    product = result.cheapest_store.items[0].product
    assert product is not None and product.stock_quantity is None


def test_shipping_can_make_a_higher_unit_price_offer_cheaper(monkeypatch):
    client = UnifiedSearchClient(use_cache=False)
    products = {
        "A": [offer("a", "Robotistan", 1, 1), offer("a", "Robolink", 4, 1)],
        "B": [offer("b", "Robotistan", 2, 1), offer("b", "Robolink", 5, 1)],
        "C": [offer("c", "Robolink", 10, 1)],
    }
    monkeypatch.setattr(client, "search", lambda query, limit: products[query])
    result = client.cart_search(
        ["A", "B", "C"], shipping_overrides={"Robotistan": ShippingInfo(20, 100), "Robolink": ShippingInfo(10, 19)}
    )

    assert result.best_split is not None
    assert result.best_split.grand_total == 19
    assert [group.store for group in result.best_split.groups] == ["Robolink"]


def test_feasible_duplicate_lines_are_reallocated_when_first_stock_allocation_fails(monkeypatch):
    client = UnifiedSearchClient(use_cache=False)
    monkeypatch.setattr(
        client,
        "search",
        lambda *args: [offer("esp32", "Robotistan", 10, 10), offer("esp32", "Robolink", 10, 10)],
    )

    result = client.cart_search(["ESP32"] * 6, quantities=[6, 5, 3, 2, 2, 2])

    assert result.unassigned_line_indices == []
    assert result.best_split is not None
    assert sorted(sum(item.quantity for item in group.items) for group in result.best_split.groups) == [10, 10]


def test_cache_preserves_exact_inventory_and_reads_old_rows(tmp_path):
    cache = SearchCache(db_path=str(tmp_path / "cart.db"))
    item = offer("A", "Robotistan", 42, 5)
    cache.set("A", 5, [item])

    assert cache.get("A", 5) == [item]
    with sqlite3.connect(cache.db_path) as connection:
        old_offer = {key: value for key, value in vars(item).items() if key != "stock_quantity"}
        connection.execute("UPDATE search_cache SET results_json = ?", (json.dumps([old_offer]),))
    assert cache.get("A", 5)[0].stock_quantity is None


@pytest.mark.parametrize("quantities", [[0], [True], [0.5], [1, 2]])
def test_cart_rejects_invalid_quantities(quantities):
    with pytest.raises(ValueError):
        UnifiedSearchClient(use_cache=False).cart_search(["A"], quantities=quantities)
