"""
SQLite and memory-backed TTL caching layer for Robo Market Search.
"""

from __future__ import annotations

from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import time
from typing import TYPE_CHECKING, Any, Dict, List, Optional, Union

from robo_market_search.shared.models import Product

if TYPE_CHECKING:
    from collections.abc import Mapping

# Seconds. Stores that change prices often get a shorter TTL. Others use the cache default.
SOURCE_TTLS: Dict[str, int] = {"Ozdisan": 3600, "Motorobit": 3600}


def _dump(products: List[Product]) -> str:
    return json.dumps(
        [
            {
                "name": p.name,
                "price": p.price,
                "currency": p.currency,
                "url": p.url,
                "store": p.store,
                "image_url": p.image_url,
                "in_stock": p.in_stock,
                "stock_quantity": p.stock_quantity,
                "stock_confirmed": p.stock_confirmed,
                "stock_status": p.stock_status,
            }
            for p in products
        ],
        ensure_ascii=False,
    )


def _load(raw: Any) -> Optional[List[Product]]:
    try:
        return [
            Product(
                name=i["name"],
                price=float(i["price"]),
                currency=i.get("currency", "TL"),
                url=i["url"],
                store=i["store"],
                image_url=i.get("image_url", ""),
                in_stock=i.get("in_stock", True),
                stock_quantity=i.get("stock_quantity"),
                stock_confirmed=i.get("stock_confirmed", False),
                stock_status=i.get("stock_status"),
            )
            for i in json.loads(raw)
        ]
    except Exception:
        return None


def _ttl_for(products: List[Product], default: int, source_ttls: Dict[str, int]) -> int:
    return min([source_ttls.get(p.store, default) for p in products] or [default])


def search_cache_key(query: str, limit: int, context: Optional[Mapping[str, Any]] = None) -> str:
    """Hash only search identity; versioning keeps older result semantics isolated."""
    payload = {"query": query.strip().lower(), "limit": limit, "context": dict(context or {})}
    canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return "robo:v2:" + sha256(canonical.encode("utf-8")).hexdigest()


class SearchCache:
    """
    SQLite tabanlı TTL önbellekleme katmanı.
    Arama sorgularının sonuçlarını belirletilen TTL (örneğin 1-2 saat) süresince saklar.
    """

    def __init__(
        self,
        db_path: Optional[str] = None,
        default_ttl_seconds: int = 7200,
        source_ttls: Optional[Dict[str, int]] = None,
    ) -> None:
        self.source_ttls = SOURCE_TTLS if source_ttls is None else source_ttls
        if db_path is None:
            # Varsayılan olarak kullanıcının cache dizininde sakla, read-only ortamlarda (Vercel/AWS Lambda) /tmp veya :memory:'ye düş
            try:
                cache_dir = Path.home() / ".cache" / "robo_market_search"
                cache_dir.mkdir(parents=True, exist_ok=True)
                db_path = str(cache_dir / "search_cache.db")
            except (OSError, PermissionError):
                try:
                    tmp_dir = Path("/tmp") / "robo_market_search"
                    tmp_dir.mkdir(parents=True, exist_ok=True)
                    db_path = str(tmp_dir / "search_cache.db")
                except (OSError, PermissionError):
                    db_path = ":memory:"

        self.db_path = db_path
        self.default_ttl_seconds = default_ttl_seconds
        self._init_db()

    def _init_db(self) -> None:
        """Tabloları oluştur."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS search_cache (
                    cache_key TEXT PRIMARY KEY,
                    query TEXT NOT NULL,
                    results_json TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL
                )
                """
            )
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_expires_at ON search_cache(expires_at)")
            conn.commit()

    def ttl_for(self, products: List[Product]) -> int:
        """Shortest TTL among the stores that contributed to this result."""
        return _ttl_for(products, self.default_ttl_seconds, self.source_ttls)

    @staticmethod
    def _make_key(query: str, limit_per_store: int, context: Optional[Mapping[str, Any]] = None) -> str:
        return search_cache_key(query, limit_per_store, context)

    def get(self, query: str, limit_per_store: int, *, context: Optional[Mapping[str, Any]] = None) -> Optional[List[Product]]:
        """
        Önbellekten sonuç getir. Süresi dolmuşsa None döner.
        """
        key = self._make_key(query, limit_per_store, context)
        now = time.time()

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT results_json, expires_at FROM search_cache WHERE cache_key = ?",
                (key,),
            )
            row = cursor.fetchone()
            if not row:
                return None

            results_json, expires_at = row
            if now > expires_at:
                # Expired
                cursor.execute("DELETE FROM search_cache WHERE cache_key = ?", (key,))
                conn.commit()
                return None

            return _load(results_json)

    def set(
        self,
        query: str,
        limit_per_store: int,
        products: List[Product],
        ttl_seconds: Optional[int] = None,
        *,
        context: Optional[Mapping[str, Any]] = None,
    ) -> None:
        """
        Sonuçları önbelleğe kaydet.
        """
        key = self._make_key(query, limit_per_store, context)
        ttl = ttl_seconds if ttl_seconds is not None else self.ttl_for(products)
        now = time.time()
        expires_at = now + ttl

        results_json = _dump(products)

        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute(
                """
                INSERT OR REPLACE INTO search_cache (cache_key, query, results_json, created_at, expires_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (key, query.strip().lower(), results_json, now, expires_at),
            )
            conn.commit()

    def clear_expired(self) -> int:
        """Süresi dolmuş tüm önbellek kayıtlarını temizle."""
        now = time.time()
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM search_cache WHERE expires_at < ?", (now,))
            deleted = cursor.rowcount
            conn.commit()
            return deleted


class RedisSearchCache:
    """Redis-backed drop-in for SearchCache. Redis expires keys itself, so there is no clear_expired."""

    def __init__(
        self,
        url: Optional[str] = None,
        client: Any = None,
        default_ttl_seconds: int = 7200,
        source_ttls: Optional[Dict[str, int]] = None,
    ) -> None:
        if client is None:
            import redis  # optional dependency: pip install "robo-market-search[redis]"

            client = redis.Redis.from_url(url or os.environ["ROBO_REDIS_URL"])
        self._r = client
        self.default_ttl_seconds = default_ttl_seconds
        self.source_ttls = SOURCE_TTLS if source_ttls is None else source_ttls

    def ttl_for(self, products: List[Product]) -> int:
        return _ttl_for(products, self.default_ttl_seconds, self.source_ttls)

    @staticmethod
    def _make_key(query: str, limit_per_store: int, context: Optional[Mapping[str, Any]] = None) -> str:
        return search_cache_key(query, limit_per_store, context)

    def get(self, query: str, limit_per_store: int, *, context: Optional[Mapping[str, Any]] = None) -> Optional[List[Product]]:
        raw = self._r.get(self._make_key(query, limit_per_store, context))
        return None if raw is None else _load(raw)

    def set(
        self,
        query: str,
        limit_per_store: int,
        products: List[Product],
        ttl_seconds: Optional[int] = None,
        *,
        context: Optional[Mapping[str, Any]] = None,
    ) -> None:
        ttl = ttl_seconds if ttl_seconds is not None else self.ttl_for(products)
        self._r.setex(self._make_key(query, limit_per_store, context), ttl, _dump(products))


def make_cache(db_path: Optional[str] = None, default_ttl_seconds: int = 7200) -> Union[SearchCache, RedisSearchCache]:
    """Redis when ROBO_REDIS_URL is set, otherwise SQLite."""
    if os.environ.get("ROBO_REDIS_URL"):
        return RedisSearchCache(default_ttl_seconds=default_ttl_seconds)
    return SearchCache(db_path=db_path, default_ttl_seconds=default_ttl_seconds)
