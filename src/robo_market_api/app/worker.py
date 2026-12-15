"""Standalone background worker for watchlist polling and notification delivery."""

from __future__ import annotations

import logging
import sqlite3
import time

from robo_market_api.app.core.config import settings
from robo_market_api.app.core.logging import setup_logging
from robo_market_api.app.services.watch_delivery import WatchDelivery
from robo_market_api.app.services.watchlist import Watchlist
from robo_market_search.providers import load_store_plugins
from robo_market_search.shared.admission import make_admission
from robo_market_search.shared.provider_health import configure_admission, configure_health_store, make_health_store

logger = logging.getLogger("robo_market_api.worker")


def run_once(watchlist: Watchlist) -> None:
    """Execute one delivery and watchlist-check cycle."""
    watchlist.deliver_due()
    watchlist.check_due()


def main(*, poll_interval_seconds: int = 30) -> None:
    setup_logging()
    load_store_plugins(name.strip() for name in settings.ROBO_STORE_PLUGINS.split(",") if name.strip())
    configure_health_store(make_health_store(db_path=settings.ROBO_HEALTH_DB_PATH))
    configure_admission(make_admission())
    try:
        delivery = WatchDelivery.from_settings(settings)
    except ValueError as exc:
        logger.error("Watch notification delivery disabled: %s", exc)
        delivery = None
    watchlist = Watchlist(settings.ROBO_WATCH_DB_PATH, settings.ROBO_WATCH_INTERVAL_SECONDS, delivery)
    logger.info("Background watchlist worker started (interval=%ss)", poll_interval_seconds)
    while True:
        try:
            run_once(watchlist)
        except sqlite3.Error:
            logger.exception("Worker cycle failed due to SQLite error")
        time.sleep(poll_interval_seconds)


if __name__ == "__main__":
    main()
