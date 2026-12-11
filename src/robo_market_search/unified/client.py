"""
Unified search client with async support (asyncio/aiohttp/threadpool), SQLite caching, event hooks, and store capability resolution.
"""

from __future__ import annotations

import asyncio
from collections import Counter
import concurrent.futures
import logging
from math import isfinite
import time
from typing import Callable, Dict, List, Mapping, Optional, Tuple

from robo_market_search.direncnet.client import DirencnetClient
from robo_market_search.motorobit.client import MotorobitClient
from robo_market_search.ozdisan.client import OzdisanClient
from robo_market_search.robo90.client import Robo90Client
from robo_market_search.robolink.client import RobolinkClient
from robo_market_search.robotistan.client import RobotistanClient
from robo_market_search.shared.breaker import get_breaker
from robo_market_search.shared.cache import make_cache
from robo_market_search.shared.events import (
    ErrorCallback,
    EventDispatcher,
    ProductCallback,
    RequestCallback,
    ResultCallback,
)
from robo_market_search.shared.models import (
    CartItemResult,
    CartSearchResult,
    Product,
    ShippingInfo,
    SplitAssignment,
    SplitCombination,
    SplitStoreGroup,
    StoreCartSummary,
)

logger = logging.getLogger("robo_market_search.unified")


def _guarded(store_name: str, fn: Callable[[], List[Product]]) -> List[Product]:
    """Skip a store whose circuit is open. Record the outcome otherwise."""
    breaker = get_breaker(store_name)
    if not breaker.allow():
        logger.warning("Circuit open for %s, skipping", store_name)
        return []
    try:
        prods = fn()
    except Exception:
        breaker.record_failure()
        raise
    breaker.record_success()
    return prods


STORE_NAMES = ["Robolink", "Robotistan", "Robo90", "Direncnet", "Ozdisan", "Motorobit"]

SHIPPING_DEFAULTS: Dict[str, ShippingInfo] = {
    "Robolink": ShippingInfo(flat_rate=39.90, free_shipping_min=1500.0),
    "Robotistan": ShippingInfo(flat_rate=34.90, free_shipping_min=1500.0),
    "Robo90": ShippingInfo(flat_rate=39.90, free_shipping_min=1500.0),
    "Direncnet": ShippingInfo(flat_rate=29.90, free_shipping_min=1500.0),
    "Ozdisan": ShippingInfo(flat_rate=50.00, free_shipping_min=2000.0),
    "Motorobit": ShippingInfo(flat_rate=39.90, free_shipping_min=1500.0),
}


class UnifiedSearchClient:
    """
    Tüm marketlerde (Robolink, Robotistan, Robo90, Direncnet, Ozdisan, Motorobit) eşzamanlı ve önbellekli arama yapar.
    Sözleşmeli BaseStore mimarisi ve Event Dispatcher altyapısını destekler.
    """

    def __init__(self, use_cache: bool = True, cache_ttl_seconds: int = 7200) -> None:
        self.robolink = RobolinkClient()
        self.robotistan = RobotistanClient()
        self.robo90 = Robo90Client()
        self.direncnet = DirencnetClient()
        self.ozdisan = OzdisanClient()
        self.motorobit = MotorobitClient()
        self.use_cache = use_cache
        self.cache = make_cache(default_ttl_seconds=cache_ttl_seconds) if use_cache else None
        self.events = EventDispatcher()

    # Convenience Hook Registrations
    def on_request(self, callback: RequestCallback) -> RequestCallback:
        return self.events.on_request(callback)

    def on_product(self, callback: ProductCallback) -> ProductCallback:
        return self.events.on_product(callback)

    def on_error(self, callback: ErrorCallback) -> ErrorCallback:
        return self.events.on_error(callback)

    def on_result(self, callback: ResultCallback) -> ResultCallback:
        return self.events.on_result(callback)

    async def search_async(self, query: str, limit_per_store: int = 10) -> List[Product]:
        """
        Asenkron (asyncio) arama metodu. 4 marketi asyncio.gather ile eşzamanlı tarar.
        """
        if self.use_cache and self.cache:
            cached = self.cache.get(query, limit_per_store)
            if cached is not None:
                logger.info("Cache HIT for query=%r limit=%d", query, limit_per_store)
                self.events.emit_result(query, cached)
                return cached

        loop = asyncio.get_event_loop()

        async def _fetch(store_name: str, fn: Callable[[], List[Product]]) -> List[Product]:
            self.events.emit_request(store_name, query)
            start_time = time.perf_counter()
            try:
                prods = await loop.run_in_executor(None, lambda: _guarded(store_name, fn))
                elapsed = (time.perf_counter() - start_time) * 1000
                logger.debug("Store: %s Elapsed: %.1fms Products: %d", store_name, elapsed, len(prods))
                for p in prods:
                    self.events.emit_product(p)
                return prods
            except Exception as exc:
                logger.error("Error searching %s: %s", store_name, exc)
                self.events.emit_error(store_name, exc)
                return []

        tasks = [
            _fetch("Robolink", lambda: self.robolink.search(query, limit_per_store)),
            _fetch("Robotistan", lambda: self.robotistan.search(query, limit_per_store)),
            _fetch("Robo90", lambda: self.robo90.search(query, limit_per_store)),
            _fetch("Direncnet", lambda: self.direncnet.search(query, limit_per_store)),
            _fetch("Ozdisan", lambda: self.ozdisan.search(query, limit_per_store)),
            _fetch("Motorobit", lambda: self.motorobit.search(query, limit_per_store)),
        ]

        store_results_list = await asyncio.gather(*tasks)

        results: List[Product] = []
        for store_results in store_results_list:
            results.extend(store_results)

        results.sort(key=lambda x: x.price)

        if self.use_cache and self.cache and results:
            self.cache.set(query, limit_per_store, results)

        self.events.emit_result(query, results)
        return results

    def search(self, query: str, limit_per_store: int = 10, *, use_cache: bool = True) -> List[Product]:
        """
        Senkron arama metodu (Thread pool + Cache).
        """
        if use_cache and self.use_cache and self.cache:
            cached = self.cache.get(query, limit_per_store)
            if cached is not None:
                logger.info("Cache HIT for query=%r limit=%d", query, limit_per_store)
                self.events.emit_result(query, cached)
                return cached

        results: List[Product] = []

        def _run_store(store_name: str, fn: Callable[[], List[Product]]) -> List[Product]:
            self.events.emit_request(store_name, query)
            start_time = time.perf_counter()
            prods = _guarded(store_name, fn)
            elapsed = (time.perf_counter() - start_time) * 1000
            logger.debug("Store: %s Elapsed: %.1fms Products: %d", store_name, elapsed, len(prods))
            for p in prods:
                self.events.emit_product(p)
            return prods

        with concurrent.futures.ThreadPoolExecutor(max_workers=6) as executor:
            future_to_store = {
                executor.submit(_run_store, "Robolink", lambda: self.robolink.search(query, limit_per_store)): "Robolink",
                executor.submit(
                    _run_store, "Robotistan", lambda: self.robotistan.search(query, limit_per_store)
                ): "Robotistan",
                executor.submit(_run_store, "Robo90", lambda: self.robo90.search(query, limit_per_store)): "Robo90",
                executor.submit(_run_store, "Direncnet", lambda: self.direncnet.search(query, limit_per_store)): "Direncnet",
                executor.submit(_run_store, "Ozdisan", lambda: self.ozdisan.search(query, limit_per_store)): "Ozdisan",
                executor.submit(_run_store, "Motorobit", lambda: self.motorobit.search(query, limit_per_store)): "Motorobit",
            }

            for future in concurrent.futures.as_completed(future_to_store):
                store_name = future_to_store[future]
                try:
                    store_results = future.result()
                    results.extend(store_results)
                except Exception as exc:
                    logger.error("%s aramasında sorun oluştu: %s", store_name, exc)
                    self.events.emit_error(store_name, exc)

        results.sort(key=lambda x: x.price)

        if use_cache and self.use_cache and self.cache and results:
            self.cache.set(query, limit_per_store, results)

        self.events.emit_result(query, results)
        return results

    def cart_search(
        self,
        queries: List[str],
        limit_per_store: int = 5,
        shipping_overrides: Optional[Dict[str, ShippingInfo]] = None,
        *,
        quantities: Optional[List[int]] = None,
        offer_filters: Optional[Mapping[int, Callable[[Product], bool]]] = None,
        use_cache: bool = True,
    ) -> CartSearchResult:
        """Build purchase plans using one quantity and one offer per input line."""
        if quantities is None:
            quantities = [1] * len(queries)
        if len(quantities) != len(queries) or any(type(qty) is not int or qty < 1 for qty in quantities):
            raise ValueError("Each cart line must have a positive integer quantity")

        shipping = {**SHIPPING_DEFAULTS, **(shipping_overrides or {})}
        offers_by_query: Dict[str, List[Product]] = {}
        stock: Dict[Tuple[str, str], int] = {}
        for query in dict.fromkeys(queries):
            if use_cache:
                products = self.search(query, limit_per_store)
            else:
                products = self.search(query, limit_per_store, use_cache=False)
            for product in products:
                if product.store not in SHIPPING_DEFAULTS:
                    continue
                observed = product.stock_quantity if product.in_stock else 0
                if observed is not None:
                    key = (product.store, product.url)
                    stock[key] = min(stock.get(key, observed), observed)
            offers_by_query[query] = sorted(
                (
                    product
                    for product in products
                    if product.store in SHIPPING_DEFAULTS
                    and product.in_stock
                    and product.url
                    and product.currency.upper() in {"TL", "TRY"}
                    and isfinite(product.price)
                    and round(product.price, 2) > 0
                ),
                key=lambda product: product.price,
            )

        offers = []
        for index, query in enumerate(queries):
            candidates = offers_by_query[query]
            predicate = offer_filters.get(index) if offer_filters else None
            if predicate is not None:
                candidates = [product for product in candidates if predicate(product)]
                for product in candidates:
                    # Share a conservative one-unit limit when a verified listing gives no exact stock count.
                    stock.setdefault((product.store, product.url), 1)
            offers.append(candidates)

        offers = [
            [product for product in candidates if stock.get((product.store, product.url), quantity) >= quantity]
            for candidates, quantity in zip(offers, quantities)
        ]
        summaries = [
            self._summarize_store(store, queries, quantities, offers, stock, shipping[store]) for store in STORE_NAMES
        ]
        cheapest = min(
            (summary for summary in summaries if summary.has_all_items),
            key=lambda summary: summary.total_with_shipping,
            default=None,
        )
        picked = self._pick_cart_offers(offers, quantities, stock, retry_partial=True)
        unassigned = [index for index in range(len(queries)) if index not in picked]
        best_split = None
        if queries and not unassigned:
            best_split = self._optimize_split(queries, quantities, offers, stock, shipping, picked)
        return CartSearchResult(
            queries=queries,
            store_summaries=summaries,
            cheapest_store=cheapest,
            best_split=best_split,
            unassigned_line_indices=unassigned if cheapest is None else [],
        )

    @staticmethod
    def _pick_cart_offers(
        offers: List[List[Product]],
        quantities: List[int],
        stock: Dict[Tuple[str, str], int],
        *,
        retry_partial: bool = False,
    ) -> Dict[int, Product]:
        used: Counter[Tuple[str, str]] = Counter()
        picked: Dict[int, Product] = {}
        line_order = sorted(range(len(offers)), key=lambda i: (len(offers[i]), -quantities[i]))
        for index in line_order:
            quantity = quantities[index]
            for product in offers[index]:
                key = (product.store, product.url)
                if key in stock and used[key] + quantity > stock[key]:
                    continue
                picked[index] = product
                used[key] += quantity
                break

        if retry_partial and len(picked) < len(offers) <= 50 and all(offers):
            # Greedy allocation can strand a line even when a different use of the same stock fits.
            used.clear()
            retry: Dict[int, Product] = {}
            attempts_left = 2_000

            def allocate(position: int) -> bool:
                nonlocal attempts_left
                if position == len(line_order):
                    return True
                index = line_order[position]
                quantity = quantities[index]
                seen: set[Tuple[str, str]] = set()
                for product in offers[index]:
                    key = (product.store, product.url)
                    if key in seen or (key in stock and used[key] + quantity > stock[key]):
                        continue
                    if attempts_left == 0:
                        return False
                    attempts_left -= 1
                    seen.add(key)
                    retry[index] = product
                    used[key] += quantity
                    if allocate(position + 1):
                        return True
                    used[key] -= quantity
                    del retry[index]
                return False

            if allocate(0):
                return retry
        return picked

    @staticmethod
    def _line_price(product: Product, quantity: int) -> float:
        return round(round(product.price, 2) * quantity, 2)

    def _summarize_store(
        self,
        store: str,
        queries: List[str],
        quantities: List[int],
        offers: List[List[Product]],
        stock: Dict[Tuple[str, str], int],
        shipping: ShippingInfo,
    ) -> StoreCartSummary:
        store_offers = [[product for product in line if product.store == store] for line in offers]
        picked = self._pick_cart_offers(store_offers, quantities, stock, retry_partial=True)
        items = []
        for index, (query, quantity) in enumerate(zip(queries, quantities)):
            product = picked.get(index)
            items.append(
                CartItemResult(
                    query=query,
                    product=product,
                    price=self._line_price(product, quantity) if product else 0.0,
                    found=product is not None,
                    line_index=index,
                    quantity=quantity,
                )
            )
        subtotal = round(sum(item.price for item in items), 2)
        missing = [item.query for item in items if not item.found]
        delivery = shipping.cost(subtotal) if picked else 0.0
        return StoreCartSummary(
            store=store,
            items=items,
            total_price=subtotal,
            shipping_cost=delivery,
            total_with_shipping=round(subtotal + delivery, 2),
            missing_items=missing,
            has_all_items=bool(queries) and not missing,
            free_shipping_min=shipping.free_shipping_min,
        )

    def _build_split(
        self,
        queries: List[str],
        quantities: List[int],
        picked: Dict[int, Product],
        shipping: Dict[str, ShippingInfo],
    ) -> SplitCombination:
        groups: Dict[str, List[SplitAssignment]] = {}
        for index, product in sorted(picked.items()):
            quantity = quantities[index]
            groups.setdefault(product.store, []).append(
                SplitAssignment(
                    query=queries[index],
                    store=product.store,
                    price=self._line_price(product, quantity),
                    product=product,
                    line_index=index,
                    quantity=quantity,
                )
            )
        store_groups = []
        for store, items in groups.items():
            subtotal = round(sum(item.price for item in items), 2)
            delivery = shipping[store].cost(subtotal)
            store_groups.append(
                SplitStoreGroup(
                    store=store, items=items, subtotal=subtotal, shipping=delivery, total=round(subtotal + delivery, 2)
                )
            )
        return SplitCombination(groups=store_groups, grand_total=round(sum(group.total for group in store_groups), 2))

    def _optimize_split(
        self,
        queries: List[str],
        quantities: List[int],
        offers: List[List[Product]],
        stock: Dict[Tuple[str, str], int],
        shipping: Dict[str, ShippingInfo],
        picked: Dict[int, Product],
    ) -> SplitCombination:
        best = self._build_split(queries, quantities, picked, shipping)
        while True:
            assignment = [picked[index].store for index in range(len(queries))]
            store_lines = [[index for index, store in enumerate(assignment) if store == source] for source in STORE_NAMES]
            improved = False
            for lines in (*store_lines, *([index] for index in range(len(queries)))):
                if not lines:
                    continue
                for destination in STORE_NAMES:
                    if destination == assignment[lines[0]]:
                        continue
                    candidate = list(assignment)
                    for index in lines:
                        candidate[index] = destination
                    candidate_offers = [
                        [product for product in line if product.store == store] for line, store in zip(offers, candidate)
                    ]
                    next_pick = self._pick_cart_offers(candidate_offers, quantities, stock)
                    if len(next_pick) != len(queries):
                        continue
                    split = self._build_split(queries, quantities, next_pick, shipping)
                    if split.grand_total < best.grand_total:
                        picked, best = next_pick, split
                        improved = True
            if not improved:
                return best
