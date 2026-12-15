"""
Unified search client with async support (asyncio/aiohttp/threadpool), SQLite caching, event hooks, and store capability resolution.
"""

from __future__ import annotations

import asyncio
from collections import Counter
import concurrent.futures
from functools import partial
import logging
from math import isfinite
from threading import Lock
import time
from typing import Any, Callable, Dict, List, Literal, Mapping, Optional, Tuple

from robo_market_search.providers.base import BaseStore
from robo_market_search.providers.plugins import load_configured_store_plugins
from robo_market_search.providers.registry import StoreRegistry, default_registry
from robo_market_search.shared.cache import make_cache
from robo_market_search.shared.components import SearchFilters, filter_products
from robo_market_search.shared.currency import TCMB_URL, ExchangeRates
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
from robo_market_search.shared.money import cents
from robo_market_search.shared.optimizer import solve_cart
from robo_market_search.shared.provider_health import run_provider_search

logger = logging.getLogger("robo_market_search.unified")


STORE_NAMES = ["Robolink", "Robotistan", "Robo90", "Direncnet", "Ozdisan", "Motorobit"]


def shipping_defaults(registry: Optional[StoreRegistry] = None) -> Dict[str, ShippingInfo]:
    return {name: cls.shipping for name, cls in (registry or default_registry).get_all().items() if cls.shipping is not None}


SHIPPING_DEFAULTS = shipping_defaults()


class UnifiedSearchClient:
    """
    Tüm marketlerde (Robolink, Robotistan, Robo90, Direncnet, Ozdisan, Motorobit) eşzamanlı ve önbellekli arama yapar.
    Sözleşmeli BaseStore mimarisi ve Event Dispatcher altyapısını destekler.
    """

    def __init__(
        self, use_cache: bool = True, cache_ttl_seconds: int = 7200, *, registry: Optional[StoreRegistry] = None
    ) -> None:
        if registry is None:
            load_configured_store_plugins()
        self.registry = registry or default_registry
        self._classes: dict[str, type[BaseStore]] = {}
        self._instances: Dict[str, BaseStore] = {}
        self._client_lock = Lock()
        self.use_cache = use_cache
        self.cache = make_cache(default_ttl_seconds=cache_ttl_seconds) if use_cache else None
        self.events = EventDispatcher()

    def _iter_clients(self) -> Dict[str, BaseStore]:
        with getattr(self, "_client_lock", Lock()):
            return self._discover_clients()

    def _discover_clients(self) -> Dict[str, BaseStore]:
        registry = getattr(self, "registry", default_registry)
        registered = registry.get_all()
        instances = self._instances
        for name in list(instances):
            if name not in registered:
                removed = instances.pop(name)
                key = self._classes.pop(name).identifier()
                if getattr(self, key, None) is removed:
                    delattr(self, key)
        clients: Dict[str, BaseStore] = {}
        for name, cls in registered.items():
            key = cls.identifier()
            instance = instances.get(name)
            if instance is None or self._classes.get(name) is not cls:
                previous = instance
                instance = cls()
                instances[name] = instance
                # Legacy convenience aliases must never shadow SDK methods/state.
                if not hasattr(self, key) or (previous is not None and getattr(self, key) is previous):
                    setattr(self, key, instance)
                self._classes[name] = cls
            clients[name] = instance
        return clients

    def _cache_context(self) -> dict[str, object]:
        return {
            "providers": [
                (name, cls.__module__ + "." + cls.__qualname__)
                for name, cls in getattr(self, "registry", default_registry).get_all().items()
            ]
        }

    # Convenience Hook Registrations
    def on_request(self, callback: RequestCallback) -> RequestCallback:
        return self.events.on_request(callback)

    def on_product(self, callback: ProductCallback) -> ProductCallback:
        return self.events.on_product(callback)

    def on_error(self, callback: ErrorCallback) -> ErrorCallback:
        return self.events.on_error(callback)

    def on_result(self, callback: ResultCallback) -> ResultCallback:
        return self.events.on_result(callback)

    async def search_async(
        self, query: str, limit_per_store: int = 10, *, use_cache: bool = True, filters: Optional[SearchFilters] = None
    ) -> List[Product]:
        """
        Kayıtlı mağazaları asyncio.gather ile eşzamanlı tarar.
        """
        if use_cache and self.use_cache and self.cache:
            cached = self.cache.get(query, limit_per_store, context=self._cache_context())
            if cached is not None:
                logger.info("Cache HIT for query=%r limit=%d", query, limit_per_store)
                cached = filter_products(cached, filters)
                self.events.emit_result(query, cached)
                return cached

        loop = asyncio.get_event_loop()

        async def _fetch(store_name: str, fn: Callable[[], List[Product]]) -> List[Product]:
            self.events.emit_request(store_name, query)
            start_time = time.perf_counter()
            try:
                prods = await loop.run_in_executor(None, lambda: run_provider_search(store_name, fn, guarded=True))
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
            _fetch(name, partial(instance.search, query, limit_per_store)) for name, instance in self._iter_clients().items()
        ]

        store_results_list = await asyncio.gather(*tasks)

        results: List[Product] = []
        for store_results in store_results_list:
            results.extend(store_results)

        results.sort(key=lambda x: ("TRY" if x.currency.upper() == "TL" else x.currency.upper(), x.price))

        if use_cache and self.use_cache and self.cache and results:
            self.cache.set(query, limit_per_store, results, context=self._cache_context())

        results = filter_products(results, filters)
        self.events.emit_result(query, results)
        return results

    def search(
        self, query: str, limit_per_store: int = 10, *, use_cache: bool = True, filters: Optional[SearchFilters] = None
    ) -> List[Product]:
        """
        Senkron arama metodu (Thread pool + Cache).
        """
        if use_cache and self.use_cache and self.cache:
            cached = self.cache.get(query, limit_per_store, context=self._cache_context())
            if cached is not None:
                logger.info("Cache HIT for query=%r limit=%d", query, limit_per_store)
                cached = filter_products(cached, filters)
                self.events.emit_result(query, cached)
                return cached

        results: List[Product] = []

        def _run_store(store_name: str, fn: Callable[[], List[Product]]) -> List[Product]:
            self.events.emit_request(store_name, query)
            start_time = time.perf_counter()
            prods = run_provider_search(store_name, fn, guarded=True)
            elapsed = (time.perf_counter() - start_time) * 1000
            logger.debug("Store: %s Elapsed: %.1fms Products: %d", store_name, elapsed, len(prods))
            for p in prods:
                self.events.emit_product(p)
            return prods

        clients = self._iter_clients()
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, len(clients))) as executor:
            future_to_store = {
                executor.submit(_run_store, name, partial(instance.search, query, limit_per_store)): name
                for name, instance in clients.items()
            }

            for future in concurrent.futures.as_completed(future_to_store):
                store_name = future_to_store[future]
                try:
                    store_results = future.result()
                    results.extend(store_results)
                except Exception as exc:
                    logger.error("%s aramasında sorun oluştu: %s", store_name, exc)
                    self.events.emit_error(store_name, exc)

        results.sort(key=lambda x: ("TRY" if x.currency.upper() == "TL" else x.currency.upper(), x.price))

        if use_cache and self.use_cache and self.cache and results:
            self.cache.set(query, limit_per_store, results, context=self._cache_context())

        results = filter_products(results, filters)
        self.events.emit_result(query, results)
        return results

    def search_multiple(
        self,
        queries: List[str],
        limit_per_store: int = 10,
        *,
        use_cache: bool = True,
        filters: Optional[SearchFilters] = None,
        max_workers: int = 4,
    ) -> Dict[str, List[Product]]:
        """Search multiple queries concurrently with deduplication and deterministic key order."""
        if not queries:
            return {}
        unique_queries = list(dict.fromkeys(queries))
        worker_count = max(1, min(max_workers, len(unique_queries)))
        results_by_query: Dict[str, List[Product]] = {}

        def _run_one(query: str) -> List[Product]:
            try:
                return self.search(query, limit_per_store=limit_per_store, use_cache=use_cache, filters=filters)
            except Exception as exc:
                logger.error("Query %r failed during search_multiple: %s", query, exc)
                return []

        with concurrent.futures.ThreadPoolExecutor(max_workers=worker_count) as executor:
            futures = {executor.submit(_run_one, q): q for q in unique_queries}
            for future, q in futures.items():
                results_by_query[q] = future.result()

        return {q: results_by_query[q] for q in queries}

    async def search_many_async(
        self,
        queries: List[str],
        limit_per_store: int = 10,
        *,
        use_cache: bool = True,
        filters: Optional[SearchFilters] = None,
        concurrency: int = 4,
        timeout: Optional[float] = None,
    ) -> Dict[str, List[Product]]:
        """Search multiple queries asynchronously with bounded concurrency and optional per-query timeout."""
        if not queries:
            return {}
        unique_queries = list(dict.fromkeys(queries))
        semaphore = asyncio.Semaphore(max(1, concurrency))

        async def _run_one(query: str) -> tuple[str, List[Product]]:
            async with semaphore:
                coro = self.search_async(query, limit_per_store=limit_per_store, use_cache=use_cache, filters=filters)
                try:
                    products = await asyncio.wait_for(coro, timeout=timeout) if timeout is not None else await coro
                    return query, products
                except asyncio.TimeoutError:
                    logger.warning("Async search timed out for query=%r after %ss", query, timeout)
                    return query, []
                except Exception as exc:
                    logger.error("Async search failed for query=%r: %s", query, exc)
                    return query, []

        pairs = await asyncio.gather(*(_run_one(q) for q in unique_queries))
        results_by_query = dict(pairs)
        return {q: results_by_query[q] for q in queries}

    def cart_search(
        self,
        queries: List[str],
        limit_per_store: int = 5,
        shipping_overrides: Optional[Dict[str, ShippingInfo]] = None,
        *,
        quantities: Optional[List[int]] = None,
        offer_filters: Optional[Mapping[int, Callable[[Product], bool]]] = None,
        use_cache: bool = True,
        budget: Optional[float] = None,
        optional_lines: Optional[List[bool]] = None,
        exchange_rates: Optional[ExchangeRates] = None,
        max_nodes: int = 100_000,
    ) -> CartSearchResult:
        """Build purchase plans using one quantity and one offer per input line."""
        if len(queries) > 50:
            raise ValueError("Cart supports at most 50 lines")
        if quantities is None:
            quantities = [1] * len(queries)
        if len(quantities) != len(queries) or any(type(qty) is not int or qty < 1 for qty in quantities):
            raise ValueError("Each cart line must have a positive integer quantity")

        optional_lines = optional_lines if optional_lines is not None else [False] * len(queries)
        if len(optional_lines) != len(queries) or any(type(value) is not bool for value in optional_lines):
            raise ValueError("Each line needs a boolean optional flag")
        if budget is not None:
            cents(budget)
        shipping = {**shipping_defaults(getattr(self, "registry", None)), **(shipping_overrides or {})}
        offers_by_query: Dict[str, List[Product]] = {}
        stock: Dict[Tuple[str, str], int] = {}
        converted_currencies: set[str] = set()
        for query in dict.fromkeys(queries):
            if use_cache:
                products = self.search(query, limit_per_store)
            else:
                products = self.search(query, limit_per_store, use_cache=False)
            if exchange_rates is not None:
                converted: List[Product] = []
                for product in products:
                    converted_product = exchange_rates.to_try(product)
                    if converted_product.original_currency:
                        converted_currencies.add(converted_product.original_currency.upper())
                    converted.append(converted_product)
                products = converted
            for product in products:
                if product.store not in shipping:
                    continue
                observed = product.stock_quantity if product.in_stock else 0
                if observed is not None:
                    key = (product.store, product.url)
                    stock[key] = min(stock.get(key, observed), observed)
            offers_by_query[query] = sorted(
                (
                    product
                    for product in products
                    if product.store in shipping
                    and product.in_stock
                    and product.stock_confirmed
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
            for candidates, quantity in zip(offers, quantities, strict=True)
        ]
        summaries = [self._summarize_store(store, queries, quantities, offers, stock, shipping[store]) for store in shipping]
        cheapest = min(
            (
                summary
                for summary in summaries
                if summary.has_all_items and (budget is None or cents(summary.total_with_shipping) <= cents(budget))
            ),
            key=lambda summary: summary.total_with_shipping,
            default=None,
        )
        solution = solve_cart(offers, quantities, stock, shipping, optional=optional_lines, budget=budget, max_nodes=max_nodes)
        picked = solution.picked
        if picked is None and cheapest is not None:
            picked = {item.line_index: item.product for item in cheapest.items if item.product is not None}
        diagnostic = self._pick_cart_offers(offers, quantities, stock, retry_partial=True) if picked is None else picked
        unassigned = [i for i in range(len(queries)) if not optional_lines[i] and i not in diagnostic]
        if picked is None and not unassigned:
            unassigned = [i for i in range(len(queries)) if not optional_lines[i]]
        status: Literal["optimal", "feasible", "infeasible", "limit_reached"] = (
            ("optimal" if picked is not None else "infeasible")
            if solution.optimal
            else ("feasible" if picked is not None else "limit_reached")
        )
        searched_stores = list(shipping.keys())
        candidate_counts = [len(candidates) for candidates in offers]
        exchange_rate_info: Optional[Dict[str, Any]] = None
        if exchange_rates is not None:
            exchange_rate_info = {
                "source": exchange_rates.source,
                "as_of": exchange_rates.as_of.isoformat(),
                "method": "ForexSelling/Unit (ROUND_HALF_UP)"
                if exchange_rates.source == TCMB_URL
                else "snapshot_rate (ROUND_HALF_UP)",
                "currencies_converted": sorted(converted_currencies),
            }
        scope_notes = {
            "optimal": (
                f"Proven optimal over {sum(candidate_counts)} retrieved in-stock candidate(s) "
                f"across {len(searched_stores)} store(s); does not cover unretrieved catalog items."
            ),
            "feasible": (
                f"Node limit ({max_nodes}) reached across {len(searched_stores)} store(s); "
                "returned the best feasible plan found so far."
            ),
            "limit_reached": (
                f"Node limit ({max_nodes}) reached across {len(searched_stores)} store(s) before finding a complete plan."
            ),
            "infeasible": (
                f"No complete plan satisfied stock, MOQ, or budget constraints over "
                f"{sum(candidate_counts)} retrieved candidate(s) across {len(searched_stores)} store(s)."
            ),
        }
        return CartSearchResult(
            queries=queries,
            store_summaries=summaries,
            cheapest_store=cheapest,
            best_split=self._build_split(queries, quantities, picked, shipping) if picked is not None and queries else None,
            unassigned_line_indices=unassigned if cheapest is None else [],
            omitted_optional_line_indices=[
                i for i in range(len(queries)) if optional_lines[i] and (picked is None or i not in picked)
            ],
            optimization_status=status,
            explored_nodes=solution.nodes,
            budget=budget,
            searched_stores=searched_stores,
            candidate_counts=candidate_counts,
            exchange_rate_info=exchange_rate_info,
            scope_note=scope_notes[status],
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
        return cents(product.price) * quantity / 100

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
        solution = solve_cart(store_offers, quantities, stock, {store: shipping}, optional=[False] * len(queries))
        picked = (
            solution.picked
            if solution.picked is not None
            else self._pick_cart_offers(store_offers, quantities, stock, retry_partial=True)
        )
        counts: Counter[Tuple[str, str]] = Counter()
        for index, offer in picked.items():
            counts[offer.store, offer.url] += quantities[index]
        picked = {
            index: product
            for index, product in picked.items()
            if counts[product.store, product.url] >= product.minimum_order_quantity
            and counts[product.store, product.url] % product.order_multiple == 0
        }
        items = []
        for index, (query, quantity) in enumerate(zip(queries, quantities, strict=True)):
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
            store_lines = [[index for index, store in enumerate(assignment) if store == source] for source in shipping]
            improved = False
            for lines in (*store_lines, *([index] for index in range(len(queries)))):
                if not lines:
                    continue
                for destination in shipping:
                    if destination == assignment[lines[0]]:
                        continue
                    candidate = list(assignment)
                    for index in lines:
                        candidate[index] = destination
                    candidate_offers = [
                        [product for product in line if product.store == store]
                        for line, store in zip(offers, candidate, strict=True)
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
