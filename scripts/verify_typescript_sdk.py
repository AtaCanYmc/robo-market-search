"""Run the built TypeScript client against a real FastAPI server with offline fixtures."""

from __future__ import annotations

from contextlib import asynccontextmanager
import os
from pathlib import Path
import socket
import subprocess
import tempfile
from threading import Thread
import time

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    # Stop user plugin configuration from affecting this dedicated fixture server.
    from robo_market_api.app.core.config import settings

    settings.ROBO_STORE_PLUGINS = ""
    settings.API_V1_PREFIX = "/api/v1"
    settings.LOG_LEVEL = "ERROR"

    import uvicorn

    from robo_market_api.app.dependencies.services import get_agent_service, get_search_service
    from robo_market_api.app.main import create_app
    from robo_market_api.app.services.search_service import APISearchService
    from robo_market_api.app.services.watchlist import Watchlist
    from robo_market_search import BaseStore, Client, Product, ShippingInfo, StoreRegistry
    from robo_market_search.providers import default_registry

    class FixtureStore(BaseStore):
        name = "SdkFixture"
        display_name = "SDK offline fixture"
        website = "https://sdk.example"
        shipping = ShippingInfo(10, 100)

        def search(self, query: str, limit: int = 10) -> list[Product]:
            return [
                Product(
                    name=query,
                    price=12.5,
                    currency="TL",
                    url=self.website + "/part",
                    store=self.name,
                    in_stock=True,
                    stock_confirmed=True,
                    stock_quantity=10,
                    mpn="LM358N",
                )
            ][: max(0, limit)]

    registry = StoreRegistry()
    registry.register(FixtureStore)

    class FixtureSearch(APISearchService):
        def __init__(self):
            self.unified_client = Client(use_cache=False, registry=registry)

        async def search(self, query, limit=None, **kwargs):
            return [self._convert_product(product) for product in self.unified_client.search(query, limit or 10)]

        async def search_provider(self, provider, query, limit=None):
            assert provider == "sdkfixture", "Only the offline fixture may be searched"
            return await self.search(query, limit)

    class FixtureAgent:
        def stream_bom(self, **kwargs):
            yield "progress", {"message": "Çevrimdışı örnek"}
            yield "complete", {"fixture": True}

    default_registry.register(FixtureStore)
    with tempfile.TemporaryDirectory(prefix="robo-ts-sdk-") as temp_dir:

        @asynccontextmanager
        async def fixture_lifespan(app):
            app.state.watchlist = Watchlist(Path(temp_dir) / "watch.db", 60)
            yield

        app = create_app()
        app.router.lifespan_context = fixture_lifespan
        app.dependency_overrides[get_search_service] = FixtureSearch
        app.dependency_overrides[get_agent_service] = FixtureAgent
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            base_url = f"http://127.0.0.1:{listener.getsockname()[1]}"
            server = uvicorn.Server(uvicorn.Config(app, log_level="error"))
            worker = Thread(target=server.run, kwargs={"sockets": [listener]}, daemon=True)
            worker.start()
            try:
                deadline = time.monotonic() + 15
                while not server.started:
                    if not worker.is_alive() or time.monotonic() >= deadline:
                        raise RuntimeError("SDK fixture server failed to start")
                    time.sleep(0.02)
                subprocess.run(
                    ["node", "tests/api-smoke.mjs"],
                    cwd=ROOT / "sdks/typescript",
                    env={**os.environ, "SDK_TEST_API_URL": base_url},
                    check=True,
                    timeout=60,
                )
            finally:
                server.should_exit = True
                worker.join(timeout=10)
                default_registry.unregister(FixtureStore.name)


if __name__ == "__main__":
    main()
