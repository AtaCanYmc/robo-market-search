"""SQLite-backed offer observations and transactional in-app notifications."""

from collections.abc import Iterator
from contextlib import contextmanager
import logging
from math import isfinite
from pathlib import Path
import sqlite3
import time
from typing import Optional
from urllib.parse import urlsplit, urlunsplit

from robo_market_api.app.models.watchlist import WatchNotification, WatchObservation, WatchOffer, WatchRequest
from robo_market_search.providers.registry import default_registry
from robo_market_search.unified.client import STORE_NAMES

logger = logging.getLogger(__name__)

STORE_HOSTS = {
    "robotistan": "robotistan.com",
    "robolink": "robolinkmarket.com",
    "robo90": "robo90.com",
    "direncnet": "direnc.net",
    "ozdisan": "ozdisan.com",
    "motorobit": "motorobit.com",
}
STORES = {store.lower(): store for store in STORE_NAMES}

SCHEMA = """
CREATE TABLE IF NOT EXISTS watched_offers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    owner TEXT NOT NULL,
    store TEXT NOT NULL,
    url TEXT NOT NULL,
    title TEXT NOT NULL,
    query TEXT NOT NULL,
    target_price REAL,
    checked_at INTEGER,
    observed_at INTEGER,
    next_check INTEGER NOT NULL DEFAULT 0,
    UNIQUE(owner, store, url)
);
CREATE INDEX IF NOT EXISTS watch_due ON watched_offers(next_check, id);
CREATE TABLE IF NOT EXISTS watch_observations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    offer_id INTEGER NOT NULL REFERENCES watched_offers(id) ON DELETE CASCADE,
    observed_at INTEGER NOT NULL,
    price REAL,
    in_stock INTEGER
);
CREATE INDEX IF NOT EXISTS watch_history ON watch_observations(offer_id, id DESC);
CREATE TABLE IF NOT EXISTS watch_notifications (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    observation_id INTEGER NOT NULL REFERENCES watch_observations(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,
    is_read INTEGER NOT NULL DEFAULT 0,
    UNIQUE(observation_id, kind)
);
"""


def offer_url(store: str, url: str) -> str:
    """Normalize URL identity without fetching it."""
    parts = urlsplit(url)
    host = (parts.hostname or "").removeprefix("www.")
    if (
        parts.scheme not in {"http", "https"}
        or host != STORE_HOSTS[store]
        or parts.username is not None
        or parts.port is not None
        or not parts.path.strip("/")
    ):
        raise ValueError("Provide a product URL from the selected store")
    return urlunsplit(("https", f"www.{host}", parts.path.rstrip("/"), parts.query, ""))


class Watchlist:
    def __init__(self, path: Path, interval: int):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        self.interval = interval
        with self.connection() as db:
            db.executescript(SCHEMA)

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys = ON")
            with db:
                yield db
        finally:
            db.close()

    def save(self, owner: str, request: WatchRequest) -> int:
        url = offer_url(request.store, request.url)
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                "SELECT id FROM watched_offers WHERE owner = ? AND store = ? AND url = ?",
                (owner, request.store, url),
            ).fetchone()
            if existing:
                return int(existing["id"])
            count = db.execute("SELECT count(*) FROM watched_offers WHERE owner = ?", (owner,)).fetchone()[0]
            if count >= 50:
                raise OverflowError("A watchlist can hold up to 50 offers")
            cursor = db.execute(
                "INSERT INTO watched_offers (owner, store, url, title, query, target_price) VALUES (?, ?, ?, ?, ?, ?)",
                (owner, request.store, url, request.title, request.query, request.target_price),
            )
            return int(cursor.lastrowid or 0)

    def offers(self, owner: str) -> list[WatchOffer]:
        with self.connection() as db:
            rows = db.execute(
                """SELECT w.id, w.store, w.url, w.title, w.target_price, w.checked_at, w.observed_at,
                    (SELECT price FROM watch_observations WHERE offer_id = w.id AND price IS NOT NULL ORDER BY id DESC LIMIT 1) AS price,
                    (SELECT in_stock FROM watch_observations WHERE offer_id = w.id AND in_stock IS NOT NULL ORDER BY id DESC LIMIT 1) AS in_stock
                    FROM watched_offers w WHERE owner = ? ORDER BY w.id DESC""",
                (owner,),
            )
            return [WatchOffer(**dict(row)) for row in rows]

    def history(self, owner: str, offer_id: int) -> Optional[list[WatchObservation]]:
        with self.connection() as db:
            if not db.execute("SELECT 1 FROM watched_offers WHERE owner = ? AND id = ?", (owner, offer_id)).fetchone():
                return None
            rows = db.execute(
                """SELECT observed_at, price, in_stock FROM watch_observations
                    WHERE offer_id = ? ORDER BY id DESC LIMIT 100""",
                (offer_id,),
            )
            return [WatchObservation(**dict(row)) for row in rows]

    def set_target(self, owner: str, offer_id: int, target: Optional[float]) -> bool:
        with self.connection() as db:
            return bool(
                db.execute(
                    "UPDATE watched_offers SET target_price = ? WHERE owner = ? AND id = ?", (target, owner, offer_id)
                ).rowcount
            )

    def remove(self, owner: str, offer_id: int) -> bool:
        with self.connection() as db:
            return bool(db.execute("DELETE FROM watched_offers WHERE owner = ? AND id = ?", (owner, offer_id)).rowcount)

    def notifications(self, owner: str) -> list[WatchNotification]:
        with self.connection() as db:
            rows = db.execute(
                """SELECT n.id, w.id AS offer_id, w.title, n.kind, o.price, o.observed_at, n.is_read
                    FROM watch_notifications n JOIN watch_observations o ON o.id = n.observation_id
                    JOIN watched_offers w ON w.id = o.offer_id
                    WHERE w.owner = ? ORDER BY n.id DESC LIMIT 100""",
                (owner,),
            )
            return [WatchNotification(**dict(row)) for row in rows]

    def mark_read(self, owner: str, notification_id: int) -> bool:
        with self.connection() as db:
            return bool(
                db.execute(
                    """UPDATE watch_notifications SET is_read = 1 WHERE id = ? AND observation_id IN (
                    SELECT o.id FROM watch_observations o JOIN watched_offers w ON w.id = o.offer_id WHERE w.owner = ?)""",
                    (notification_id, owner),
                ).rowcount
            )

    def claim_due(self, now: int) -> Optional[sqlite3.Row]:
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT id, store, url, query FROM watched_offers WHERE next_check <= ? ORDER BY next_check, id LIMIT 1",
                (now,),
            ).fetchone()
            if row:
                db.execute("UPDATE watched_offers SET next_check = ? WHERE id = ?", (now + self.interval, row["id"]))
            return row

    def record(self, offer_id: int, observed_at: int, price: Optional[float], in_stock: Optional[bool]) -> None:
        if price is not None:
            price = round(price, 2) if isfinite(price) and 0 < price <= 1_000_000_000 else None
            if price == 0:
                price = None
        with self.connection() as db:
            db.execute("BEGIN IMMEDIATE")
            offer = db.execute("SELECT target_price, checked_at FROM watched_offers WHERE id = ?", (offer_id,)).fetchone()
            if not offer or (offer["checked_at"] is not None and observed_at <= offer["checked_at"]):
                return
            db.execute(
                """UPDATE watched_offers SET checked_at = ?, observed_at = COALESCE(?, observed_at)
                    WHERE id = ?""",
                (observed_at, observed_at if price is not None or in_stock is not None else None, offer_id),
            )
            previous_price = db.execute(
                "SELECT price FROM watch_observations WHERE offer_id = ? AND price IS NOT NULL ORDER BY id DESC LIMIT 1",
                (offer_id,),
            ).fetchone()
            previous_stock = db.execute(
                "SELECT in_stock FROM watch_observations WHERE offer_id = ? AND in_stock IS NOT NULL ORDER BY id DESC LIMIT 1",
                (offer_id,),
            ).fetchone()
            old_price = previous_price["price"] if previous_price else None
            old_stock = previous_stock["in_stock"] if previous_stock else None
            if (price is None or price == old_price) and (in_stock is None or in_stock == old_stock):
                return
            cursor = db.execute(
                "INSERT INTO watch_observations (offer_id, observed_at, price, in_stock) VALUES (?, ?, ?, ?)",
                (offer_id, observed_at, price, in_stock),
            )
            target = offer["target_price"]
            if target is not None and old_price is not None and price is not None and price <= target < old_price:
                db.execute(
                    "INSERT INTO watch_notifications (observation_id, kind) VALUES (?, 'target_price')", (cursor.lastrowid,)
                )
            if old_stock == 0 and in_stock is True:
                db.execute("INSERT INTO watch_notifications (observation_id, kind) VALUES (?, 'restock')", (cursor.lastrowid,))

    def check_due(self, limit: int = 10) -> None:
        for _ in range(limit):
            now = int(time.time())
            offer = self.claim_due(now)
            if not offer:
                return
            price = None
            stock = None
            try:
                store = offer["store"]
                provider = default_registry.get(STORES[store])()
                for product in provider.search(offer["query"], limit=20):
                    try:
                        matches = offer_url(store, product.url) == offer["url"]
                    except ValueError:
                        continue
                    if matches:
                        if product.currency.upper() in {"TRY", "TL"}:
                            price = product.price
                        if product.stock_confirmed:
                            stock = product.in_stock is True
                        break
            except Exception:
                logger.warning("Could not check tracked offer %s", offer["id"], exc_info=True)
            self.record(offer["id"], now, price, stock)
