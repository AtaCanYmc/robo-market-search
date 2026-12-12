import logging

from fastapi.testclient import TestClient
import pytest

from robo_market_api.app.main import app
from robo_market_search.shared.models import Product
from robo_market_search.unified.client import UnifiedSearchClient
from robo_market_service.cache import ServiceCache
from robo_market_service.models import ServiceSearchRequest
from robo_market_service.search_service import SearchService


def test_service_cache_separates_providers_synonyms_and_bypass(monkeypatch, tmp_path):
    monkeypatch.setattr(UnifiedSearchClient, "__init__", lambda *a, **kw: None)
    service = SearchService(use_cache=False)
    service.use_cache = True
    service.cache = ServiceCache(str(tmp_path / "cache.db"))
    calls = []

    def search(provider, query, limit):
        calls.append((provider, query))
        return [Product(query, 10, "TL", f"https://{provider}.example/{query}", provider)]

    monkeypatch.setattr("robo_market_service.search_service.search_provider", search)
    monkeypatch.setattr(service.synonym_expander, "expand", lambda q: [q, "expanded"])
    first = service.search_single(ServiceSearchRequest("esp32", providers=["robotistan"]))
    second = service.search_single(ServiceSearchRequest("esp32", providers=["robolink"]))
    assert first.products[0].store != second.products[0].store
    expanded = service.search_single(ServiceSearchRequest("esp32", providers=["robotistan"], expand_synonyms=True))
    assert expanded.expanded_queries == ["esp32", "expanded"]
    assert (
        service.search_single(ServiceSearchRequest("esp32", providers=["robotistan"], expand_synonyms=True)).expanded_queries
        == expanded.expanded_queries
    )
    before = len(calls)
    service.search_single(ServiceSearchRequest("esp32", providers=["robotistan"], use_cache=False))
    assert len(calls) == before + 1


@pytest.mark.parametrize("route", ["analyze", "bom", "bom/stream"])
def test_byok_provider_failures_do_not_leak_to_response_or_logs(monkeypatch, caplog, route):
    secret = "dummy-byok-private-value"

    def fail(**options):
        logging.getLogger("provider.sdk").warning("Authorization: %s", options["api_key"])
        raise RuntimeError(f"Provider refused api_key={options['api_key']}")

    monkeypatch.setattr("robo_market_api.app.services.agent_service.create_llm_provider", fail)
    with caplog.at_level(logging.INFO):
        response = TestClient(app).post(f"/api/v1/agent/{route}", json={"prompt": "ESP32 control", "api_key": secret})
    assert secret not in response.text
    assert secret not in caplog.text


def test_validation_does_not_echo_byok_payload_or_headers(caplog):
    secret = "dummy-validation-private-value"
    with caplog.at_level(logging.WARNING):
        response = TestClient(app).post(
            "/api/v1/agent/bom", headers={"X-API-Key": secret}, json={"api_key": secret, "openai_config": {"api_key": secret}}
        )
    assert response.status_code == 422
    assert secret not in response.text
    assert secret not in caplog.text


def test_unknown_stock_is_not_a_cart_offer(monkeypatch):
    monkeypatch.setattr(UnifiedSearchClient, "__init__", lambda *a, **kw: None)
    client = UnifiedSearchClient(use_cache=False)
    monkeypatch.setattr(
        client,
        "search",
        lambda *a, **kw: [Product("Part", 10, "TL", "https://store.example/p", "Robotistan", stock_confirmed=False)],
    )
    result = client.cart_search(["Part"])
    assert result.best_split is None
    assert result.unassigned_line_indices == [0]


@pytest.mark.parametrize("status", ["preorder", "unknown", "out_of_stock"])
def test_stock_status_roundtrip_and_cart_exclusion(monkeypatch, tmp_path, status):
    from robo_market_search.shared.cache import RedisSearchCache, SearchCache

    class FakeRedis:
        def __init__(self):
            self.data = {}

        def get(self, key):
            return self.data.get(key)

        def setex(self, key, ttl, value):
            self.data[key] = value

    product = Product("Part", 10, "TL", "https://store.example/p", "Robotistan", stock_quantity=100, stock_status=status)
    for cache in (SearchCache(str(tmp_path / "cache.db")), RedisSearchCache(client=FakeRedis())):
        cache.set("Part", 5, [product])
        loaded = cache.get("Part", 5)[0]
        assert loaded.stock_status == status
        assert loaded.in_stock is False
        assert loaded.stock_quantity == 100
        monkeypatch.setattr(UnifiedSearchClient, "__init__", lambda *a, **kw: None)
        client = UnifiedSearchClient(use_cache=False)
        monkeypatch.setattr(client, "search", lambda *a, product=loaded, **kw: [product])
        assert client.cart_search(["Part"]).unassigned_line_indices == [0]


@pytest.mark.parametrize("store", ["robolink", "robotistan", "motorobit", "robo90", "direncnet"])
def test_provider_explicit_preorder_is_not_in_stock(monkeypatch, store):
    import importlib
    import json

    module = importlib.import_module(f"robo_market_search.{store}.client")
    row = {
        "name": "Part",
        "price": 10,
        "url": "/part",
        "total_sale_price": 10,
        "inStock": True,
        "available": True,
        "quantity": 100,
        "availability": "https://schema.org/PreOrder",
    }
    if store == "robolink":
        cls = module.RobolinkClient
        monkeypatch.setattr(cls, "_find_current_token", lambda self: "fixture-token")
        payload = {"products": [row]}
    elif store == "robotistan":
        cls = module.RobotistanClient
        monkeypatch.setattr(cls, "_find_current_token", lambda *a: "fixture-token")
        payload = {"search": [[{"products": [row]}]]}
    else:
        cls = {
            "motorobit": module.__dict__.get("MotorobitClient"),
            "robo90": module.__dict__.get("Robo90Client"),
            "direncnet": module.__dict__.get("DirencnetClient"),
        }[store]
        payload = {"data": [row]} if store == "direncnet" else [row]
    body = (
        json.dumps(payload)
        if store in {"robolink", "robotistan", "direncnet"}
        else f"PRODUCT_DATA.push(JSON.parse('{json.dumps(row)}'));"
    )

    class Response:
        status_code = 200
        text = body

        def json(self):
            return payload

        def raise_for_status(self):
            pass

    monkeypatch.setattr(module.requests, "get", lambda *a, **kw: Response())
    monkeypatch.setattr(module.requests, "post", lambda *a, **kw: Response())
    product = cls().search("Part")[0]
    assert product.stock_status == "preorder"
    assert product.stock_confirmed is True
    assert product.in_stock is False


def test_ozdisan_explicit_preorder_is_preserved(monkeypatch):
    import json

    from robo_market_search.ozdisan.client import OzdisanClient

    props = {"outOfStock": False, "data": {"availability": {"totalStock": 100, "preOrder": True}}}
    response = type(
        "Response", (), {"text": '<script id="__NEXT_DATA__">' + json.dumps({"props": {"pageProps": props}}) + "</script>"}
    )()
    monkeypatch.setattr("robo_market_search.ozdisan.client.requests.get", lambda *a, **kw: response)
    details = OzdisanClient()._fetch_product_details("https://store.example/part")
    assert details[-1] == "preorder"


@pytest.mark.parametrize("route", ["analyze", "bom"])
def test_json_agent_rejects_unconfigured_endpoint_before_provider_use(route):
    response = TestClient(app).post(
        f"/api/v1/agent/{route}",
        json={
            "prompt": "ESP32 control",
            "api_key": "dummy-private-key",
            "provider": "openai",
            "base_url": "http://127.0.0.1:9999/v1",
        },
    )
    assert response.status_code == 400
    assert response.json()["error"] == "AGENT_BASE_URL"


def test_api_search_passes_cache_control_and_sorts_without_mutating_service_results(monkeypatch):
    import anyio

    from robo_market_api.app.services.search_service import APISearchService
    from robo_market_service.models import ServiceSearchResult

    monkeypatch.setattr(UnifiedSearchClient, "__init__", lambda *a, **kw: None)
    service = APISearchService()
    products = [
        Product("expensive", 20, "TL", "https://store/a", "Robotistan"),
        Product("cheap", 10, "TL", "https://store/b", "Robotistan"),
    ]
    requests = []

    def search(request):
        requests.append(request)
        return ServiceSearchResult(request.query, products)

    monkeypatch.setattr(service.core_service, "search_single", search)

    async def exercise():
        assert [p.price for p in await service.search("part", use_cache=False)] == [10, 20]
        assert [p.price for p in await service.search("part", sort_by_price=False)] == [20, 10]

    anyio.run(exercise)
    assert requests[0].use_cache is False
    assert requests[1].use_cache is True
    assert [p.price for p in products] == [20, 10]


def test_agent_quantity_totals_and_duplicate_rows_share_stock(monkeypatch):
    from robo_market_agent.models.agent_models import Component, ComponentSearchResult
    from robo_market_agent.pipeline.optimizer import ShoppingOptimizerStep
    from robo_market_agent.providers import MockLLMProvider

    monkeypatch.setattr(UnifiedSearchClient, "__init__", lambda *a, **kw: None)
    service = SearchService(use_cache=False)
    offer = Product("Part", 10, "TL", "https://store/p", "Robotistan", stock_quantity=5)
    monkeypatch.setattr(service.unified_client, "search", lambda *a, **kw: [offer])
    step = ShoppingOptimizerStep(MockLLMProvider(), service)
    lines = [
        ComponentSearchResult(component=Component(name="Part", quantity=quantity), query_used="Part") for quantity in (2, 3)
    ]
    result = step.execute(lines)
    assert [item.quantity for item in result.store_groups[0].items] == [2, 3]
    assert [item.total_price for item in result.store_groups[0].items] == [20, 30]
    assert result.store_groups[0].subtotal == 50
    assert result.grand_total == 84.9
    lines[1].component.quantity = 4
    incomplete = step.execute(lines)
    assert incomplete.store_groups == []
    assert incomplete.missing_components == ["Part"]


def test_agent_does_not_recommend_unavailable_fallback_matches(monkeypatch):
    from robo_market_agent.models.agent_models import Component, ComponentSearchResult, MatchedProduct
    from robo_market_agent.pipeline.optimizer import ShoppingOptimizerStep
    from robo_market_agent.providers import MockLLMProvider

    monkeypatch.setattr(UnifiedSearchClient, "__init__", lambda *a, **kw: None)
    service = SearchService(use_cache=False)
    monkeypatch.setattr(service.unified_client, "search", lambda *a, **kw: [])
    stale_match = MatchedProduct(name="Part", price=1, store="Robotistan", url="https://store/p", in_stock=False)
    result = ShoppingOptimizerStep(MockLLMProvider(), service).execute(
        [ComponentSearchResult(component=Component(name="Part", quantity=2), query_used="Part", matches=[stale_match])]
    )
    assert result.store_groups == []
    assert result.missing_components == ["Part"]


def test_agent_request_search_does_not_enable_disk_cache(monkeypatch):
    from types import SimpleNamespace

    from robo_market_api.app.services import agent_service

    monkeypatch.setattr(UnifiedSearchClient, "__init__", lambda *a, **kw: None)
    monkeypatch.setattr(agent_service, "create_llm_provider", lambda **kw: object())
    seen = []

    def make_agent(**options):
        service = options["search_service"]
        seen.append(service)
        return SimpleNamespace(run=lambda prompt: "report")

    monkeypatch.setattr(agent_service, "RoboMarketAgent", make_agent)
    assert agent_service._run_agent("dummy-private-key", api_key="dummy-private-key") == "report"
    assert seen[0].cache is None
    assert seen[0].use_cache is False


def test_concurrent_byok_logs_are_redacted_and_context_is_reset(monkeypatch, caplog):
    import threading

    import anyio
    from httpx import ASGITransport, AsyncClient

    from robo_market_api.app.services import agent_service

    keys = ["dummy-private-request-A", "dummy-private-request-B"]
    barrier = threading.Barrier(2)

    def fail(**options):
        barrier.wait(timeout=3)
        logging.getLogger("provider.sdk").warning("SDK credential: %s", options["api_key"])
        raise ValueError(options["api_key"])

    monkeypatch.setattr(agent_service, "create_llm_provider", fail)

    async def exercise():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as http:

            async def request(key):
                response = await http.post("/api/v1/agent/bom", json={"prompt": "ESP32 control", "api_key": key})
                assert response.status_code == 500
                assert all(value not in response.text for value in keys)

            async with anyio.create_task_group() as group:
                for key in keys:
                    group.start_soon(request, key)

    with caplog.at_level(logging.WARNING):
        anyio.run(exercise)
    assert all(key not in caplog.text for key in keys)
    assert caplog.text.count("SDK credential: [REDACTED]") == 2
    from robo_market_api.app.core.credentials import redact

    assert redact(keys[0]) == keys[0]


def test_agent_split_plan_reports_unit_and_line_prices(monkeypatch):
    from robo_market_agent.models.agent_models import Component, ComponentSearchResult
    from robo_market_agent.pipeline.optimizer import ShoppingOptimizerStep
    from robo_market_agent.providers import MockLLMProvider

    monkeypatch.setattr(UnifiedSearchClient, "__init__", lambda *a, **kw: None)
    service = SearchService(use_cache=False)
    products = {
        "A": Product("A", 10, "TL", "https://r/a", "Robotistan", stock_quantity=2),
        "B": Product("B", 20, "TL", "https://l/b", "Robolink", stock_quantity=3),
    }
    monkeypatch.setattr(service.unified_client, "search", lambda query, *a, **kw: [products[query]])
    result = ShoppingOptimizerStep(MockLLMProvider(), service).execute(
        [
            ComponentSearchResult(component=Component(name=name, quantity=qty), query_used=name)
            for name, qty in (("A", 2), ("B", 3))
        ]
    )
    lines = [item for group in result.store_groups for item in group.items]
    assert [(item.unit_price, item.quantity, item.total_price) for item in lines] == [(10, 2, 20), (20, 3, 60)]
    assert result.grand_total == 154.8


def test_service_cache_synonym_switch_and_limit_are_independent(monkeypatch, tmp_path):
    monkeypatch.setattr(UnifiedSearchClient, "__init__", lambda *a, **kw: None)
    service = SearchService(use_cache=False)
    service.use_cache = True
    service.cache = ServiceCache(str(tmp_path / "cache.db"))
    calls = []

    def search(query, limit, **options):
        calls.append((query, limit))
        return [Product(query, 1, "TL", f"https://store/{query}", "Robotistan")]

    monkeypatch.setattr("robo_market_service.search_service.search", search)
    monkeypatch.setattr(service.synonym_expander, "expand", lambda q: [q, "expanded"])
    service.search_single(ServiceSearchRequest("part", limit_per_store=2, expand_synonyms=True))
    result = service.search_single(ServiceSearchRequest("part", limit_per_store=2, expand_synonyms=True, use_synonyms=False))
    assert result.expanded_queries == ["part"]
    service.search_single(ServiceSearchRequest("part", limit_per_store=3, expand_synonyms=True, use_synonyms=False))
    assert calls == [("part", 2), ("expanded", 2), ("part", 2), ("part", 3)]


def test_mixed_case_bearer_is_redacted_in_sdk_logs(monkeypatch, caplog):
    secret = "dummy-mixed-case-private-key"

    def fail(**options):
        logging.getLogger("provider.sdk").error("SDK failure: %s", options["api_key"])
        raise ValueError(options["api_key"])

    monkeypatch.setattr("robo_market_api.app.services.agent_service.create_llm_provider", fail)
    response = TestClient(app).post(
        "/api/v1/agent/bom", headers={"Authorization": f"bEaReR {secret}"}, json={"prompt": "ESP32 control"}
    )
    assert secret not in response.text
    assert secret not in caplog.text


@pytest.mark.parametrize("mode", ["--json", "--markdown", None])
def test_cli_distinguishes_unknown_stock_and_preorders(monkeypatch, mode):
    import json

    from typer.testing import CliRunner

    from robo_market_search.cli.main import app as cli

    monkeypatch.setattr(UnifiedSearchClient, "__init__", lambda *a, **kw: None)
    products = [
        Product("Unknown part", 1, "TL", "https://store/u", "Robotistan", stock_confirmed=False),
        Product("Preorder part", 2, "TL", "https://store/p", "Robotistan", stock_status="preorder"),
    ]
    monkeypatch.setattr(UnifiedSearchClient, "search", lambda *a, **kw: products)
    result = CliRunner().invoke(cli, ["search", "Part", *([mode] if mode else [])])
    assert result.exit_code == 0
    if mode == "--json":
        data = json.loads(result.stdout)
        assert [item["stock_status"] for item in data] == ["unknown", "preorder"]
        assert not any(item["in_stock"] for item in data)
    else:
        assert ("Stok doğrulanmadı" if mode == "--markdown" else "Belirsiz") in result.stdout
        assert "Ön sipariş" in result.stdout
