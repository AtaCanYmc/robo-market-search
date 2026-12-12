"""
API Search Service wrapping core robo_market_service and robo_market_search functions.
"""

import asyncio
from typing import Dict, List, Optional

from robo_market_api.app.models.responses import ProductModel, ProviderInfo
from robo_market_search import Product, UnifiedSearchClient, search_provider
from robo_market_search.providers.registry import default_registry
from robo_market_search.shared.components import SearchFilters, enrich_product
from robo_market_service import SearchService as CoreSearchService
from robo_market_service import ServiceSearchRequest


class APISearchService:
    """
    Search service interface for REST API layer.
    Executes synchronous core scraping and caching logic off the main async event loop.
    """

    def __init__(self) -> None:
        self.core_service = CoreSearchService()
        self.unified_client = UnifiedSearchClient()

    def _convert_product(self, product: Product) -> ProductModel:
        """
        Convert core Product dataclass to API ProductModel Pydantic model.
        """
        product = enrich_product(product)
        price_val = float(product.price) if product.price is not None else 0.0
        formatted_price = f"{price_val:,.2f} {product.currency}".replace(",", "X").replace(".", ",").replace("X", ".")

        # Resolve store string safely
        store_str = getattr(product.store, "value", str(product.store)).lower()

        return ProductModel(
            title=product.name or getattr(product, "title", "") or "",
            price=price_val,
            formatted_price=formatted_price,
            url=product.url or "",
            image_url=getattr(product, "image_url", None) or getattr(product, "image", None),
            store=store_str,
            in_stock=product.in_stock,
            stock_status=product.stock_status or "unknown",
            stock_confirmed=product.stock_confirmed,
            stock_quantity=product.stock_quantity,
            sku=product.sku,
            currency=product.currency,
            mpn=product.mpn,
            manufacturer=product.manufacturer,
            package=product.package,
            footprint=product.footprint,
            specifications=product.specifications,
            component=product.component,
            minimum_order_quantity=product.minimum_order_quantity,
            order_multiple=product.order_multiple,
        )

    async def search(
        self,
        query: str,
        limit: Optional[int] = None,
        sort_by_price: bool = True,
        use_cache: bool = True,
        expand_synonyms: bool = True,
        filters: Optional[SearchFilters] = None,
    ) -> List[ProductModel]:
        """
        Perform product search off-thread.
        """

        def _exec() -> List[Product]:
            req = ServiceSearchRequest(
                query=query,
                limit_per_store=limit or 10,
                expand_synonyms=expand_synonyms,
                use_cache=use_cache,
                filters=filters,
            )
            res = self.core_service.search_single(req)
            return res.products

        products = await asyncio.to_thread(_exec)
        if sort_by_price:
            products = sorted(
                products,
                key=lambda product: ("TRY" if product.currency.upper() == "TL" else product.currency.upper(), product.price),
            )
        return [self._convert_product(p) for p in products]

    async def batch_search(
        self,
        queries: List[str],
        limit: Optional[int] = 5,
    ) -> Dict[str, List[ProductModel]]:
        """
        Perform batch search for multiple queries.
        """
        results: Dict[str, List[ProductModel]] = {}
        for q in queries:
            results[q] = await self.search(query=q, limit=limit)
        return results

    async def search_provider(
        self,
        provider: str,
        query: str,
        limit: Optional[int] = None,
    ) -> List[ProductModel]:
        """
        Search targeting a single store provider.
        """

        def _exec() -> List[Product]:
            return search_provider(provider=provider, query=query, limit=limit or 10)

        products = await asyncio.to_thread(_exec)
        return [self._convert_product(p) for p in products]

    def get_providers(self) -> List[ProviderInfo]:
        """
        Return supported store providers.
        """
        return [
            ProviderInfo(
                name=cls.identifier(), display_name=cls.display_name or cls.name, base_url=cls.website, status="active"
            )
            for cls in default_registry.get_all().values()
        ]
