"""
Core functional search interface for robo_market_search.
Zero AI dependencies - direct search helper functions.
"""

from typing import Dict, List

from robo_market_search.providers.registry import default_registry
from robo_market_search.shared.models import Product
from robo_market_search.shared.provider_health import run_provider_search
from robo_market_search.unified.client import UnifiedSearchClient


def search(query: str, limit: int = 10, use_cache: bool = True) -> List[Product]:
    """
    Search across all supported electronic component stores.

    Args:
        query: Search term (e.g. 'esp32 devkit')
        limit: Max results per store
        use_cache: Enable SQLite search cache

    Returns:
        List of matching Product objects sorted by price ascending.
    """
    client = UnifiedSearchClient(use_cache=use_cache)
    return client.search(query, limit_per_store=limit)


def search_multiple(
    queries: List[str],
    limit: int = 10,
    use_cache: bool = True,
    *,
    max_workers: int = 4,
) -> Dict[str, List[Product]]:
    """
    Search for multiple queries concurrently using a bounded worker pool.

    Args:
        queries: List of search queries
        limit: Max results per store for each query
        use_cache: Enable SQLite search cache
        max_workers: Maximum number of queries executed in parallel

    Returns:
        Dictionary mapping query to list of matching Products.
    """
    client = UnifiedSearchClient(use_cache=use_cache)
    return client.search_multiple(queries, limit_per_store=limit, use_cache=use_cache, max_workers=max_workers)


def search_provider(provider: str, query: str, limit: int = 10) -> List[Product]:
    """
    Search a specific store provider by name.

    Args:
        provider: Store name ('robolink', 'robotistan', 'robo90', 'direncnet', 'ozdisan', 'motorobit')
        query: Search term
        limit: Max results

    Returns:
        List of matching Product objects.
    """
    try:
        cls = default_registry.get_by_key(provider)
    except KeyError:
        raise ValueError(
            f"Unknown provider '{provider}'. Supported providers: {[store.identifier() for store in default_registry.get_all().values()]}"
        ) from None
    return run_provider_search(cls.name, lambda: cls().search(query, limit))


__all__ = ["search", "search_multiple", "search_provider"]
