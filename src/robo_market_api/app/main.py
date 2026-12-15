"""
FastAPI application factory and server entry point.
"""

import asyncio
from contextlib import asynccontextmanager, suppress
import logging
import sqlite3

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from robo_market_api.app.api.router import api_router
from robo_market_api.app.api.v1.health import router as root_health_router
from robo_market_api.app.core.config import settings
from robo_market_api.app.core.errors import register_exception_handlers
from robo_market_api.app.core.logging import setup_logging
from robo_market_api.app.middleware.logging import RequestLoggingMiddleware
from robo_market_api.app.middleware.workspace_auth import WorkspaceAuthAndMeteringMiddleware
from robo_market_api.app.models.responses import ErrorResponse
from robo_market_api.app.services.metering import UsageMeter
from robo_market_api.app.services.watch_delivery import WatchDelivery
from robo_market_api.app.services.watchlist import Watchlist
from robo_market_api.app.services.workspace_sync import WorkspaceSyncStore
from robo_market_api.app.services.workspaces import WorkspaceStore
from robo_market_search.providers import load_store_plugins
from robo_market_search.shared.provider_health import configure_health_store, make_health_store
from robo_market_service.component_alternatives import load_catalog_json

logger = logging.getLogger(__name__)


async def poll_watchlist(watchlist: Watchlist) -> None:
    while True:
        try:
            await asyncio.to_thread(watchlist.deliver_due)
            await asyncio.to_thread(watchlist.check_due)
        except sqlite3.Error:
            logger.exception("Could not process the watchlist")
        await asyncio.sleep(30)


@asynccontextmanager
async def lifespan(app: FastAPI):
    previous_health_store = None
    health_configured = False
    try:
        previous_health_store = configure_health_store(make_health_store(db_path=settings.ROBO_HEALTH_DB_PATH))
        health_configured = True
    except (OSError, sqlite3.Error):
        logger.exception("Could not initialize the persistent provider health store")
    try:
        app.state.workspaces = WorkspaceStore(settings.ROBO_WORKSPACE_DB_PATH)
        app.state.usage_meter = UsageMeter(settings.ROBO_WORKSPACE_DB_PATH)
        app.state.workspace_sync = WorkspaceSyncStore(
            settings.ROBO_WORKSPACE_DB_PATH,
            database_url=settings.ROBO_DATABASE_URL,
        )
    except (OSError, sqlite3.Error, ImportError):
        logger.exception("Could not initialize the workspace database")
        app.state.workspaces = None
        app.state.usage_meter = None
        app.state.workspace_sync = None
    try:
        delivery = WatchDelivery.from_settings(settings)
    except ValueError as exc:
        logger.error("Watch notification delivery disabled: %s", exc)
        delivery = None
    try:
        watchlist = Watchlist(settings.ROBO_WATCH_DB_PATH, settings.ROBO_WATCH_INTERVAL_SECONDS, delivery)
    except (OSError, sqlite3.Error):
        logger.exception("Could not initialize the watchlist database")
        app.state.watchlist = None
        try:
            yield
        finally:
            if health_configured:
                configure_health_store(previous_health_store)
        return
    app.state.watchlist = watchlist
    task = asyncio.create_task(poll_watchlist(watchlist))
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task
        if health_configured:
            configure_health_store(previous_health_store)


def create_app() -> FastAPI:
    """
    Construct and configure FastAPI application instance.
    """
    setup_logging()
    load_store_plugins(name.strip() for name in settings.ROBO_STORE_PLUGINS.split(",") if name.strip())
    if settings.ROBO_COMPONENT_CATALOG_PATH and settings.ROBO_COMPONENT_CATALOG_PATH.exists():
        try:
            load_catalog_json(settings.ROBO_COMPONENT_CATALOG_PATH)
        except (OSError, ValueError) as exc:
            logger.error("Could not load external component catalog %s: %s", settings.ROBO_COMPONENT_CATALOG_PATH, exc)

    app = FastAPI(
        title=settings.API_TITLE,
        description=settings.API_DESCRIPTION,
        version=settings.API_VERSION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
        responses={
            422: {"model": ErrorResponse, "description": "Request validation failed"},
            500: {"model": ErrorResponse, "description": "Internal server error"},
            "default": {"model": ErrorResponse, "description": "API error"},
        },
    )

    # CORS Middleware
    allow_origins = settings.CORS_ORIGINS
    allow_credentials = allow_origins != ["*"]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=allow_origins,
        allow_credentials=allow_credentials,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Request Logging & Tracing Middleware
    app.add_middleware(RequestLoggingMiddleware)
    app.add_middleware(WorkspaceAuthAndMeteringMiddleware)

    # Global Exception Handlers
    register_exception_handlers(app)

    # Root level health endpoint
    app.include_router(root_health_router)

    # API Versioned Routers (/api/v1/...)
    app.include_router(api_router)

    return app


app = create_app()


def cli_main() -> None:
    """
    CLI command entry point for 'robo-api'.
    Runs Uvicorn web server.
    """
    import uvicorn

    uvicorn.run(
        "robo_market_api.app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower(),
    )


if __name__ == "__main__":
    cli_main()
