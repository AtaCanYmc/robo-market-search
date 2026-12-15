from dataclasses import replace
from itertools import product as combinations
from random import Random

import pytest

from robo_market_search import Product, ShippingInfo, UnifiedSearchClient
from robo_market_search.shared.money import cents
from robo_market_search.shared.optimizer import solve_cart


def offer(store, price, key="x", **kwargs):
    return Product(key, price, "TL", f"https://{store}.example/{key}", store, stock_quantity=20, **kwargs)


def test_exact_solver_matches_independent_exhaustive_oracle():
    rng = Random(72)
    shipping = {"a": ShippingInfo(13, 40), "b": ShippingInfo(8, 35)}
    for _ in range(40):
        offers = [[offer(s, rng.randint(1, 20), str(i)) for s in shipping] for i in range(4)]
        quantities = [rng.randint(1, 3) for _ in offers]
        totals = []
        for assignment in combinations(*offers):
            subtotals = {
                store: sum(cents(p.price) * q for p, q in zip(assignment, quantities, strict=True) if p.store == store)
                for store in shipping
            }
            totals.append(sum(value + cents(shipping[store].cost(value / 100)) for store, value in subtotals.items() if value))
        solved = solve_cart(offers, quantities, {}, shipping, optional=[False] * 4)
        assert solved.optimal and solved.picked is not None
        subtotals = {
            store: sum(cents(p.price) * quantities[i] for i, p in solved.picked.items() if p.store == store)
            for store in shipping
        }
        assert sum(value + cents(shipping[store].cost(value / 100)) for store, value in subtotals.items() if value) == min(
            totals
        )


def test_duplicate_lines_share_moq_multiples_and_stock():
    p = offer("a", 1, minimum_order_quantity=5, order_multiple=5)
    shipping = {"a": ShippingInfo(0, 0)}
    for quantities, feasible in (([2, 3], True), ([2, 2], False), ([3, 3], False)):
        solved = solve_cart([[p], [p]], quantities, {(p.store, p.url): 5}, shipping, optional=[False, False])
        assert (solved.picked is not None) == feasible
        assert solved.optimal


def test_budget_preserves_required_and_maximizes_optional_count():
    p = offer("a", 10)
    result = solve_cart(
        [[p], [replace(p, price=9)], [replace(p, price=5)]],
        [1, 1, 1],
        {},
        {"a": ShippingInfo(2, 100)},
        optional=[False, True, True],
        budget=17,
    )
    assert result.picked is not None and set(result.picked) == {0, 2}
    assert result.optimal
    assert solve_cart([[p]], [1], {}, {"a": ShippingInfo(2, 100)}, optional=[False], budget=11).picked is None


def test_search_limit_never_claims_proven_optimum():
    offers = [[offer("a", 1), offer("b", 2)]] * 4
    shipping = {s: ShippingInfo(0, 0) for s in ("a", "b")}
    limited = solve_cart(offers, [1] * 4, {}, shipping, optional=[False] * 4, max_nodes=1)
    assert limited.picked is None and not limited.optimal
    feasible = solve_cart(offers, [1] * 4, {}, shipping, optional=[False] * 4, max_nodes=5)
    assert feasible.picked is not None and not feasible.optimal


def test_sdk_exposes_budget_omissions_and_limit_status(monkeypatch):
    client = UnifiedSearchClient(use_cache=False)
    monkeypatch.setattr(
        client, "search", lambda query, *args, **kwargs: [offer("Robotistan", 10 if query == "required" else 20, query)]
    )
    result = client.cart_search(
        ["required", "optional"],
        budget=15,
        optional_lines=[False, True],
        shipping_overrides={"Robotistan": ShippingInfo(0, 0)},
    )
    assert result.optimization_status == "optimal"
    assert result.best_split.grand_total == 10
    assert result.omitted_optional_line_indices == [1]
    limited = client.cart_search(["required"], max_nodes=1, shipping_overrides={"Robotistan": ShippingInfo(0, 0)})
    assert limited.optimization_status == "feasible"
    assert limited.best_split is not None
    assert limited.searched_stores
    assert limited.candidate_counts == [1]
    assert limited.scope_note and "Node limit" in limited.scope_note
    with pytest.raises(ValueError):
        client.cart_search(["x"], optional_lines=[])


def test_cart_search_surfaces_exchange_rate_provenance_and_scope():
    from datetime import date
    from decimal import Decimal

    from robo_market_search.shared.currency import TCMB_URL, ExchangeRates

    client = UnifiedSearchClient(use_cache=False)
    client.search = lambda query, limit=5, **kwargs: [
        Product("ESP32", 4.0, "USD", "https://ozdisan.com/esp32", "Ozdisan"),
    ]
    rates = ExchangeRates(date(2026, 4, 10), {"USD": Decimal("35.00")}, TCMB_URL)
    result = client.cart_search(
        ["mcu"],
        exchange_rates=rates,
        shipping_overrides={"Ozdisan": ShippingInfo(0, 0)},
    )
    assert result.optimization_status == "optimal"
    assert "Ozdisan" in result.searched_stores
    assert result.candidate_counts == [1]
    assert result.exchange_rate_info == {
        "source": TCMB_URL,
        "as_of": "2026-04-10",
        "method": "ForexSelling/Unit (ROUND_HALF_UP)",
        "currencies_converted": ["USD"],
    }
    assert result.scope_note and "Proven optimal" in result.scope_note
    picked_product = result.best_split.groups[0].items[0].product
    assert picked_product.exchange_rate_source == TCMB_URL
    assert picked_product.exchange_rate_method == "ForexSelling/Unit (ROUND_HALF_UP)"
