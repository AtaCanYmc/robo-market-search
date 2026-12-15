from concurrent.futures import ThreadPoolExecutor
import json
import logging
import re
from typing import Any, List, Optional, Set

from curl_cffi import requests

from robo_market_search.providers.base import BaseStore, StoreCapability
from robo_market_search.providers.registry import register_store
from robo_market_search.shared.models import (
    Product,
    ShippingInfo,
    StockStatus,
    parse_stock_quantity,
    stock_status_from_data,
    vendor_metadata,
)
from robo_market_search.shared.parsing import product_rows
from robo_market_search.shared.provider_health import mark_search_failure

logger = logging.getLogger("robo_market_search.ozdisan")


@register_store
class OzdisanClient(BaseStore):
    name: str = "Ozdisan"
    display_name = "Özdisan"
    website = "https://www.ozdisan.com"
    shipping = ShippingInfo(50, 2000)
    capabilities: Set[StoreCapability] = {
        StoreCapability.SEARCH,
        StoreCapability.STOCK_STATUS,
        StoreCapability.IMAGE_URL,
    }

    def __init__(self) -> None:
        self.api_url = "https://www.ozdisan.com/api/layout/header"
        self.base_url = "https://www.ozdisan.com"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
            "Accept": "application/json, text/plain, */*",
            "Referer": "https://www.ozdisan.com/",
        }

    def search(self, query: str, limit: int = 10) -> List[Product]:
        if limit <= 0 or not query.strip():
            return []
        return self.search_component(query=query, limit=limit)

    def _resolve_category_slug(self, category: dict) -> str:
        slugs = category.get("slugs", [])
        for s in slugs:
            if isinstance(s, dict) and (s.get("langCode") == "tr" or s.get("isDefault")):
                slug = s.get("slug")
                if isinstance(slug, str):
                    return slug
        if slugs and isinstance(slugs[0], dict):
            slug = slugs[0].get("slug")
            if isinstance(slug, str):
                return slug
        slug = category.get("slug")
        return str(slug) if slug else ""

    def _fetch_product_details(self, product_url: str) -> tuple[float, str, bool, Optional[int], bool, Optional[StockStatus]]:
        """Fetch individual product page to extract real-time price, currency and stock."""
        try:
            resp = requests.get(product_url, headers=self.headers, impersonate="safari15_5", timeout=5)
            match = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', resp.text, re.DOTALL)
            if not match:
                return 0.0, "TL", False, None, False, None

            page_data = json.loads(match.group(1))
            props = page_data.get("props", {}).get("pageProps", {})
            out_of_stock = props.get("outOfStock")
            init_price = props.get("initialPrice")
            avail = props.get("data", {}).get("availability", {})
            quantity = parse_stock_quantity(avail.get("totalStock"))

            price = 0.0
            currency = "TL"
            if init_price and isinstance(init_price, dict):
                p_data = init_price.get("response", {}).get("data", {})
                packages = p_data.get("packages", [])
                if packages and packages[0].get("priceBreaks"):
                    prices = packages[0]["priceBreaks"][0].get("prices", [])
                    for prc in prices:
                        if prc.get("currency") in ("TRY", "TL"):
                            price = float(prc.get("totalPrice") or prc.get("price") or 0.0)
                            currency = "TL"
                            break
                    if price == 0.0 and prices:
                        price = float(prices[0].get("totalPrice") or prices[0].get("price") or 0.0)
                        currency = prices[0].get("currency", "TL")

            in_stock = out_of_stock is not True and (quantity > 0 if quantity is not None else out_of_stock is False)
            return (
                price,
                currency,
                in_stock,
                quantity,
                isinstance(out_of_stock, bool) or quantity is not None,
                stock_status_from_data({**props, **avail}),
            )
        except Exception as e:
            logger.debug("Ozdisan product detail fetch failed for %s: %s", product_url, e)
            return 0.0, "TL", False, None, False, None

    def search_component(self, query: str, limit: int = 10, fetch_details: bool = True) -> List[Product]:
        """
        Ozdisan üzerinde arama yapar ve ürünleri döndürür.
        """
        try:
            resp = requests.get(
                self.api_url,
                params={"text": query},
                headers=self.headers,
                impersonate="safari15_5",
                timeout=10,
            )
            resp.raise_for_status()
            data = resp.json()
            variants = list(product_rows(data.get("variants"), name_fields=("sku",)))[:limit]

            # ponytail: concurrency via standard ThreadPoolExecutor up to min(limit, 5) workers
            items_to_fetch: List[dict[str, Any]] = []
            for v in variants:
                sku = v.get("sku", "")
                description = v.get("description", "")
                name = f"{sku} - {description}" if description else sku or "Ürün Adı Yok"

                cat_slug = self._resolve_category_slug(v.get("category", {}))
                var_slug = v.get("slug", "")
                url = f"{self.base_url}/p/{cat_slug}/{var_slug}" if cat_slug and var_slug else f"{self.base_url}/p/{var_slug}"

                image_url = ""
                for media in v.get("medias", []):
                    if media.get("field") == "Picture":
                        image_url = media.get("path", "")
                        break

                items_to_fetch.append(
                    {
                        "name": name,
                        "url": url,
                        "image_url": image_url,
                        "metadata": vendor_metadata(v),
                    }
                )

            if not fetch_details or not items_to_fetch:
                return [
                    Product(
                        name=item["name"],
                        price=0.0,
                        currency="TL",
                        url=item["url"],
                        image_url=item["image_url"],
                        store="Ozdisan",
                        in_stock=False,
                        stock_confirmed=False,
                        **item["metadata"],
                    )
                    for item in items_to_fetch
                ]

            max_workers = min(len(items_to_fetch), 5)
            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                details = list(executor.map(lambda item: self._fetch_product_details(item["url"]), items_to_fetch))

            results = []
            for item, (price, currency, in_stock, quantity, stock_confirmed, stock_status) in zip(
                items_to_fetch, details, strict=True
            ):
                results.append(
                    Product(
                        name=item["name"],
                        price=price,
                        currency=currency,
                        url=item["url"],
                        image_url=item["image_url"],
                        store="Ozdisan",
                        in_stock=in_stock,
                        stock_quantity=quantity,
                        stock_confirmed=stock_confirmed,
                        stock_status=stock_status,
                        **item["metadata"],
                    )
                )
            return results

        except Exception as e:
            logger.error("Ozdisan aramasında hata oluştu: %s", e)
            mark_search_failure(e)
            return []
