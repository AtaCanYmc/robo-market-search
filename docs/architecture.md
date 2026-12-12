# Architecture

The distribution contains four Python packages under `src/`. They share one release version but keep different responsibilities and optional dependencies.

## Package boundaries

| Package | Responsibility | Dependency boundary |
| :--- | :--- | :--- |
| `robo_market_search` | Store clients, registry, HTTP, events, caching, cart models and optimization | Core dependencies: `curl_cffi`, `beautifulsoup4` |
| `robo_market_service` | Query normalization, synonyms, retries, deduplication and ranking | AI-free; wraps core search |
| `robo_market_agent` | Requirements, BOM, compatibility, search, normalization, optimization and report pipeline | Uses `BaseLLMProvider` and `SearchService` |
| `robo_market_api` | FastAPI routes, request validation, BYOK, streaming, watchlist worker | Adapts service and agent results for HTTP |

CLI, MCP and Telegram live under the core package but require their corresponding extras. They call the SDK directly. The separately built React/Vite frontend talks to the API; FastAPI does not serve that SPA. Tauri packages the frontend with a Python sidecar. See [app](../app/README.md).

## Search lifecycle

`UnifiedSearchClient` explicitly constructs the six built-in clients and dispatches their store calls with `ThreadPoolExecutor`. Cache hits avoid store requests. Circuit breakers skip unavailable stores; completed calls feed the process-local provider-health collector. Results become `Product` objects and are sorted by price.

All searches routed through `run_provider_search` share a process-local admission pool with two simultaneous searches per store. This covers synchronous/asynchronous unified search, functional provider search and watchlist checks. Different stores have separate pools. A queued call checks the breaker only after admission, so it cannot use a stale pre-wait decision. The slot is returned on success, an empty result or an exception. Executor and admission waits are excluded from provider latency.

This bounds search executions rather than HTTP requests per second. Individual scrapers may make several requests within one search. Separate API workers have independent pools; direct store-class calls and constructor token discovery are outside the common admission boundary.

`search_multiple` iterates queries in order; the stores within each query run concurrently. `SearchService.search_concurrent` supplies query-level concurrency. HTTP retries and TLS profiles belong to individual clients or the shared `HTTPClient`. TLS impersonation reduces fingerprint differences but does not guarantee access through a marketplace WAF.

## Caches and durable state

| State | Location and lifetime |
| :--- | :--- |
| Unified search cache | Redis when `ROBO_REDIS_URL` is set; otherwise SQLite under `~/.cache/robo_market_search/`, with temporary/in-memory fallbacks |
| `ServiceCache` | SQLite `search_cache.db` in the working directory by default |
| Provider health | Last 100 events per store in each API process; resets on restart |
| Watchlist | Server SQLite configured by `ROBO_WATCH_DB_PATH`; Compose uses a named volume |
| BOM projects, inventory, deliveries | Browser profile storage; separate from server watchlist state |
| Agent CLI credentials | Plain JSON under `~/.config/robo-market-agent/` after explicit `config set` |

Cache TTL defaults to 7200 seconds; Özdisan and Motorobit source TTLs are 3600 seconds. [Configuration](configuration.md)

## Cart and agent behavior

Cart lines retain quantity and input order. Shared offer inventory constrains duplicate lines. Each line is assigned to one offer; shipping applies once per store after quantity-adjusted subtotals. The split optimizer searches local improvements and does not prove a global optimum.

`RoboMarketAgent` defaults to `MockLLMProvider`; a full run can still call stores. REST analysis uses bounded worker threads, and BOM streaming uses SSE. [API worker and stream contracts](api.md#agent-worker-behavior)

## Extension points

`BaseStore` defines `search` and capability metadata. `@register_store` registers by the exact `BaseStore.name` when its module is imported. Registry lookup is available directly, while `UnifiedSearchClient`, functional `search_provider` and UI/API store lists still use explicit built-in mappings. [Plugin integration checklist](plugin-development.md)

`EventDispatcher` exposes `on_request`, `on_product`, `on_error` and `on_result`. Unified searches aggregate store failures, so use error hooks to observe partial failures. [SDK examples](sdk.md)

## Exception hierarchy

```text
RoboMarketError
├── NetworkError
│   ├── StoreUnavailableError
│   ├── CaptchaDetectedError
│   ├── RateLimitError
│   └── TimeoutError
└── ParsingError
```

[Concurrency decision](adr/0001-use-threadpool-and-curl-cffi.md) · [Layering decision](adr/0002-four-layered-architecture.md)

<!-- explanatory-diagram:start -->

## Explanatory diagram

This spine shows the agent path. REST search uses the service directly; CLI, MCP and bot can call core directly.

![Four package boundaries](diagrams/architecture-layers.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["REST API<br/>robo_market_api"]
    N1["Hardware agent<br/>robo_market_agent"]
    N0 -->|"DELEGATES"| N1
    N2["Search service<br/>robo_market_service"]
    N1 -->|"SEARCHES"| N2
    N3["Core SDK<br/>robo_market_search"]
    N2 -->|"CALLS"| N3
```

</details>

[Standalone HTML diagram](diagrams/architecture-layers.html)
<!-- explanatory-diagram:end -->
