"""Bounded exact branch-and-bound over retrieved, indivisible cart lines."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Optional

from robo_market_search.shared.models import Product, ShippingInfo
from robo_market_search.shared.money import cents


@dataclass
class SolverResult:
    picked: Optional[dict[int, Product]]
    optimal: bool
    nodes: int


def solve_cart(
    offers: list[list[Product]],
    quantities: list[int],
    stock: dict[tuple[str, str], int],
    shipping: dict[str, ShippingInfo],
    *,
    optional: list[bool],
    budget: Optional[float] = None,
    max_nodes: int = 100_000,
) -> SolverResult:
    """Maximize optional lines within budget, then minimize delivered cost.

    Every required line must be filled. A line uses one offer; stock, MOQ and pack
    multiples apply to the aggregate units of a store URL across duplicate lines.
    Exhausting the node budget never turns a feasible solution into a proof.
    """
    if type(max_nodes) is not int or max_nodes < 1:
        raise ValueError("max_nodes must be positive")
    ceiling = cents(budget) if budget is not None else None
    fees = {store: (cents(rule.flat_rate), cents(rule.free_shipping_min)) for store, rule in shipping.items()}
    order = sorted(range(len(offers)), key=lambda i: (optional[i], len(offers[i]), -quantities[i]))
    options: list[list[Product]] = []
    for line in offers:
        seen: dict[tuple[str, str], Product] = {}
        for product in line:
            key = product.store, product.url
            if key not in seen or cents(product.price) < cents(seen[key].price):
                seen[key] = product
        options.append(sorted(seen.values(), key=lambda p: cents(p.price)))
    required_floor = [0] * (len(order) + 1)
    optional_left = [0] * (len(order) + 1)
    for pos in range(len(order) - 1, -1, -1):
        index = order[pos]
        if not optional[index] and not options[index]:
            return SolverResult(None, True, 0)
        required_floor[pos] = required_floor[pos + 1] + (
            min((cents(p.price) * quantities[index] for p in options[index]), default=0) if not optional[index] else 0
        )
        optional_left[pos] = optional_left[pos + 1] + int(optional[index])
    used: Counter[tuple[str, str]] = Counter()
    totals: Counter[str] = Counter()
    picked: dict[int, Product] = {}
    best: Optional[dict[int, Product]] = None
    best_score: Optional[tuple[int, int]] = None
    nodes = 0
    exhausted = False

    def visit(pos: int, merchandise: int, optional_count: int) -> None:
        nonlocal nodes, exhausted, best, best_score
        if nodes >= max_nodes:
            exhausted = True
            return
        nodes += 1
        lower = merchandise + required_floor[pos]
        potential = optional_count + optional_left[pos]
        if ceiling is not None and lower > ceiling:
            return
        if best_score is not None and (potential < -best_score[0] or (potential == -best_score[0] and lower >= best_score[1])):
            return
        if pos == len(order):
            for product in picked.values():
                count = used[product.store, product.url]
                if count < product.minimum_order_quantity or count % product.order_multiple:
                    return
            delivered = merchandise + sum(
                fees[store][0] if total < fees[store][1] else 0 for store, total in totals.items() if total
            )
            if ceiling is not None and delivered > ceiling:
                return
            score = -optional_count, delivered
            if best_score is None or score < best_score:
                best, best_score = dict(picked), score
            return
        index = order[pos]
        quantity = quantities[index]
        for product in options[index]:
            if exhausted:
                return
            key = product.store, product.url
            if key in stock and used[key] + quantity > stock[key]:
                continue
            line_price = cents(product.price) * quantity
            used[key] += quantity
            totals[product.store] += line_price
            picked[index] = product
            visit(pos + 1, merchandise + line_price, optional_count + int(optional[index]))
            del picked[index]
            totals[product.store] -= line_price
            used[key] -= quantity
        if optional[index] and not exhausted:
            visit(pos + 1, merchandise, optional_count)

    visit(0, 0, 0)
    return SolverResult(best, not exhausted, nodes)
