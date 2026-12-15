"""Deterministic procurement cost, shipping, and stock-risk analytics."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, Optional

from robo_market_search.shared.models import CartSearchResult


@dataclass(frozen=True)
class StoreSpendSummary:
    store: str
    item_count: int
    subtotal: float
    shipping: float
    total: float
    share_of_total: float
    missing_items_count: int = 0


@dataclass(frozen=True)
class StockRiskItem:
    line_index: int
    query: str
    candidate_count: int
    risk_level: Literal["high", "medium", "low"]
    reason: str


@dataclass(frozen=True)
class ProcurementReport:
    total_lines: int
    covered_lines: int
    uncovered_lines: int
    coverage_ratio: float
    recommended_strategy: Literal["single_store", "split", "none"]
    grand_total: Optional[float]
    subtotal_total: Optional[float]
    shipping_total: Optional[float]
    shipping_share: Optional[float]
    store_breakdown: list[StoreSpendSummary] = field(default_factory=list)
    stock_risk_lines: list[StockRiskItem] = field(default_factory=list)
    optimization_status: str = "feasible"
    scope_note: Optional[str] = None


def build_procurement_report(cart_result: CartSearchResult) -> ProcurementReport:
    """Build a cost, shipping, and stock-risk summary from a CartSearchResult."""
    total_lines = len(cart_result.queries)
    uncovered = len(cart_result.unassigned_line_indices)
    covered = max(0, total_lines - uncovered)
    coverage_ratio = round(covered / total_lines, 4) if total_lines > 0 else 1.0

    recommended: Literal["single_store", "split", "none"] = "none"
    if cart_result.best_split and (
        cart_result.omitted_optional_line_indices
        or cart_result.cheapest_store is None
        or cart_result.best_split.grand_total < cart_result.cheapest_store.total_with_shipping
    ):
        recommended = "split"
    elif cart_result.cheapest_store is not None:
        recommended = "single_store"

    grand_total: Optional[float] = None
    subtotal_total: Optional[float] = None
    shipping_total: Optional[float] = None
    shipping_share: Optional[float] = None
    store_breakdown: list[StoreSpendSummary] = []

    missing_by_store = {s.store: len(s.missing_items) for s in cart_result.store_summaries}

    if recommended == "split" and cart_result.best_split is not None:
        grand_total = round(cart_result.best_split.grand_total, 2)
        subtotal_total = round(sum(g.subtotal for g in cart_result.best_split.groups), 2)
        shipping_total = round(sum(g.shipping for g in cart_result.best_split.groups), 2)
        shipping_share = round(shipping_total / grand_total, 4) if grand_total > 0 else 0.0
        for g in cart_result.best_split.groups:
            store_breakdown.append(
                StoreSpendSummary(
                    store=g.store,
                    item_count=len(g.items),
                    subtotal=round(g.subtotal, 2),
                    shipping=round(g.shipping, 2),
                    total=round(g.total, 2),
                    share_of_total=round(g.total / grand_total, 4) if grand_total > 0 else 0.0,
                    missing_items_count=missing_by_store.get(g.store, 0),
                )
            )
    elif recommended == "single_store" and cart_result.cheapest_store is not None:
        store = cart_result.cheapest_store
        grand_total = round(store.total_with_shipping, 2)
        subtotal_total = round(store.total_price, 2)
        shipping_total = round(store.shipping_cost, 2)
        shipping_share = round(shipping_total / grand_total, 4) if grand_total > 0 else 0.0
        store_breakdown.append(
            StoreSpendSummary(
                store=store.store,
                item_count=sum(1 for item in store.items if item.found),
                subtotal=subtotal_total,
                shipping=shipping_total,
                total=grand_total,
                share_of_total=1.0 if grand_total > 0 else 0.0,
                missing_items_count=len(store.missing_items),
            )
        )

    stock_risk_lines: list[StockRiskItem] = []
    counts = cart_result.candidate_counts
    for idx, query in enumerate(cart_result.queries):
        cand_count = counts[idx] if idx < len(counts) else (0 if idx in cart_result.unassigned_line_indices else 1)
        if cand_count == 0 or idx in cart_result.unassigned_line_indices:
            stock_risk_lines.append(
                StockRiskItem(
                    line_index=idx,
                    query=query,
                    candidate_count=cand_count,
                    risk_level="high",
                    reason="No verified in-stock candidates available",
                )
            )
        elif cand_count == 1:
            stock_risk_lines.append(
                StockRiskItem(
                    line_index=idx,
                    query=query,
                    candidate_count=cand_count,
                    risk_level="medium",
                    reason="Single-source candidate only",
                )
            )

    return ProcurementReport(
        total_lines=total_lines,
        covered_lines=covered,
        uncovered_lines=uncovered,
        coverage_ratio=coverage_ratio,
        recommended_strategy=recommended,
        grand_total=grand_total,
        subtotal_total=subtotal_total,
        shipping_total=shipping_total,
        shipping_share=shipping_share,
        store_breakdown=store_breakdown,
        stock_risk_lines=stock_risk_lines,
        optimization_status=cart_result.optimization_status,
        scope_note=cart_result.scope_note,
    )
