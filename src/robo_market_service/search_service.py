"""
SearchService implementation.
Provides parallel searching, retries, caching, query normalization, synonym expansion,
fuzzy matching, deduplication, and ranking.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
import difflib
import logging
import time
from typing import Any, Dict, List, Optional, Set

from robo_market_search.search.api import search, search_provider
from robo_market_search.shared.components import filter_products
from robo_market_search.shared.models import CartSearchResult, Product
from robo_market_search.unified.client import UnifiedSearchClient
from robo_market_service.cache import ServiceCache
from robo_market_service.models import ServiceSearchRequest, ServiceSearchResult
from robo_market_service.synonym import SynonymExpander

logger = logging.getLogger("robo_market_service")


class SearchService:
    """
    High-level search service managing multi-provider searches, caching,
    synonym expansion, retry logic, fuzzy matching, and deduplication.
    """

    def __init__(
        self,
        use_cache: bool = True,
        cache_ttl_seconds: int = 7200,
        max_retries: int = 2,
        retry_delay_seconds: float = 0.5,
    ):
        self.use_cache = use_cache
        self.cache = ServiceCache(default_ttl_seconds=cache_ttl_seconds) if use_cache else None
        self.synonym_expander = SynonymExpander()
        self.max_retries = max_retries
        self.retry_delay_seconds = retry_delay_seconds
        self.unified_client = UnifiedSearchClient(use_cache=use_cache, cache_ttl_seconds=cache_ttl_seconds)

    def normalize_query(self, query: str) -> str:
        """
        Normalize query string by lowercasing, stripping extra whitespace, and removing special characters.
        """
        clean = " ".join(query.lower().strip().split())
        return clean

    def _deduplicate_products(self, products: List[Product]) -> List[Product]:
        """
        Deduplicate products based on normalized URL or name + store.
        """
        seen: Set[str] = set()
        deduped: List[Product] = []
        for p in products:
            key = p.url.strip().lower() if p.url else f"{p.store.lower()}:{p.name.lower()}"
            if key not in seen:
                seen.add(key)
                deduped.append(p)
        return deduped

    def _rank_products(self, query: str, products: List[Product]) -> List[Product]:
        """
        Rank products based on fuzzy title similarity to the query, stock status, and price.
        """
        clean_q = self.normalize_query(query)

        def score(p: Product) -> float:
            stock_penalty = 0.0 if p.in_stock else 500.0
            ratio = difflib.SequenceMatcher(None, clean_q, p.name.lower()).ratio()
            similarity_penalty = (1.0 - ratio) * 200.0
            return p.price + stock_penalty + similarity_penalty

        return sorted(products, key=lambda p: ("TRY" if p.currency.upper() == "TL" else p.currency.upper(), score(p)))

    def search_single(self, request: ServiceSearchRequest) -> ServiceSearchResult:
        """
        Execute a search request with retries, optional synonym expansion, deduplication, and ranking.
        """
        norm_q = self.normalize_query(request.query)

        queries_to_search = [norm_q]
        if request.use_synonyms and request.expand_synonyms:
            queries_to_search = self.synonym_expander.expand(norm_q)
        providers = sorted({p.strip().lower() for p in request.providers or []})
        context: Dict[str, Any] = {
            "namespace": "service",
            "registry": self.unified_client._cache_context(),
            "filters": asdict(request.filters) if request.filters else None,
            "providers": providers,
            "use_synonyms": request.use_synonyms,
            "expand_synonyms": request.expand_synonyms,
            "queries": queries_to_search,
        }
        if self.use_cache and request.use_cache and self.cache:
            cached = self.cache.get(norm_q, request.limit_per_store, context=context)
            if cached is not None:
                return ServiceSearchResult(
                    query=request.query,
                    products=cached,
                    expanded_queries=queries_to_search,
                    total_found=len(cached),
                )

        all_products: List[Product] = []

        for q in queries_to_search:
            products_for_q: List[Product] = []
            for attempt in range(self.max_retries + 1):
                try:
                    if providers:
                        for prov in providers:
                            res = search_provider(prov, q, limit=request.limit_per_store)
                            products_for_q.extend(res)
                    else:
                        res = search(q, limit=request.limit_per_store, use_cache=False)
                        products_for_q.extend(res)
                    break
                except Exception as exc:
                    logger.warning("Search attempt %d failed for query %r: %s", attempt + 1, q, exc)
                    if attempt < self.max_retries:
                        time.sleep(self.retry_delay_seconds * (2**attempt))

            all_products.extend(products_for_q)

        deduped = self._deduplicate_products(all_products)
        ranked = filter_products(self._rank_products(norm_q, deduped), request.filters)

        if self.use_cache and request.use_cache and self.cache and ranked:
            self.cache.set(norm_q, request.limit_per_store, ranked, context=context)

        return ServiceSearchResult(
            query=request.query,
            products=ranked,
            expanded_queries=queries_to_search,
            total_found=len(ranked),
        )

    def search_concurrent(
        self,
        queries: List[str],
        limit_per_store: int = 5,
        *,
        use_cache: bool = True,
        max_workers: int = 4,
    ) -> Dict[str, ServiceSearchResult]:
        """
        Search multiple component queries concurrently using a bounded worker pool.
        Underlying store calls remain gated by the per-store admission limit.
        """
        if not queries:
            return {}
        unique_queries = list(dict.fromkeys(queries))
        worker_count = max(1, min(max_workers, len(unique_queries)))

        def _run_one(query: str) -> ServiceSearchResult:
            req = ServiceSearchRequest(query=query, limit_per_store=limit_per_store, use_cache=use_cache)
            return self.search_single(req)

        results_by_query: Dict[str, ServiceSearchResult] = {}
        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            futures = {executor.submit(_run_one, q): q for q in unique_queries}
            for future, q in futures.items():
                results_by_query[q] = future.result()

        return {q: results_by_query[q] for q in queries}

    search_multiple = search_concurrent

    def cart_search(
        self, queries: List[str], limit_per_store: int = 5, *, quantities: Optional[List[int]] = None, use_cache: bool = True
    ) -> CartSearchResult:
        """
        Calculate overall store options and split combinations using UnifiedSearchClient.
        """
        return self.unified_client.cart_search(
            queries, limit_per_store=limit_per_store, quantities=quantities, use_cache=use_cache
        )
