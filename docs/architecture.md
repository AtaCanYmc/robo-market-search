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

`UnifiedSearchClient` discovers registered store classes and lazily constructs their clients, then dispatches store calls with `ThreadPoolExecutor`. A private `StoreRegistry` can isolate a client from global registration. Cache hits avoid store requests. Circuit breakers skip unavailable stores; completed calls feed the provider-health collector, which `robo-api` persists across restarts. Results become enriched `Product` objects. Prices are ordered within currency groups; raw USD and TRY amounts are not compared as one currency.

All searches routed through `run_provider_search` share a process-local admission pool with two simultaneous searches per store. This covers synchronous/asynchronous unified search, functional provider search and watchlist checks. Different stores have separate pools. A queued call checks the breaker only after admission, so it cannot use a stale pre-wait decision. The slot is returned on success, an empty result or an exception. Executor and admission waits are excluded from provider latency.

This bounds search executions rather than HTTP requests per second. Individual scrapers may make several requests within one search. Separate API workers have independent pools unless `ROBO_REDIS_URL` enables the shared `RedisProviderAdmission`; direct store-class calls and constructor token discovery are outside the common admission boundary.

`search_multiple` iterates queries in order; the stores within each query run concurrently. `SearchService.search_concurrent` runs separate queries in a bounded worker pool (`max_workers=4` by default), still subject to the per-store admission limit. HTTP retries and TLS profiles belong to individual clients or the shared `HTTPClient`. TLS impersonation reduces fingerprint differences but does not guarantee access through a marketplace WAF.

## Caches and durable state

| State | Location and lifetime |
| :--- | :--- |
| Unified search cache | Redis when `ROBO_REDIS_URL` is set; otherwise SQLite under `~/.cache/robo_market_search/`, with temporary/in-memory fallbacks |
| `ServiceCache` | SQLite `search_cache.db` in the working directory by default |
| Provider health | Last 100 events per store; Redis or SQLite (`ROBO_HEALTH_DB_PATH`) in `robo-api`, process-local for direct SDK use |
| Watchlist | Server SQLite configured by `ROBO_WATCH_DB_PATH`; Compose uses a named volume |
| BOM projects, inventory, deliveries | Browser profile storage by default; optional sync to server workspaces (SQLite, or PostgreSQL via `ROBO_DATABASE_URL`) |
| Optional agent checkpoint | Explicit SDK/CLI path; requirements, BOM and compatibility only, with an OS file lock |
| Agent CLI credentials | OS credential store, with a `0600` file fallback; `~/.config/robo-market-agent/config.json` holds non-secret preferences |

Cache TTL defaults to 7200 seconds; Özdisan and Motorobit source TTLs are 3600 seconds. [Configuration](configuration.md)

## Cart and agent behavior

Cart lines retain quantity and input order. Shared offer inventory constrains duplicate lines. Each line is assigned to one offer; shipping applies once per store after quantity-adjusted subtotals. The split optimizer uses integer-kuruş branch-and-bound over retrieved candidates. It maximizes included optional lines, then minimizes merchandise plus shipping, subject to required lines, stock, MOQ, pack multiples and budget. `optimal` proves the result only for these candidates and constraints; node exhaustion returns `feasible` or `limit_reached`. Core keeps its two dependencies: no MILP runtime is added.

SDK/CLI planning checkpoints persist completed first-three-stage outputs under an atomic, versioned JSON contract. Input/prompt/schema fingerprints reject incompatible resumes. Price, stock, cart assignments and reports are not restored: checkpoint runs bypass marketplace caches. REST does not expose filesystem checkpoints. [Checkpoint contract](../src/robo_market_agent/README.md#kesilen-çalışmadan-devam-etme)

`RoboMarketAgent` defaults to `MockLLMProvider`; a full run can still call stores. REST analysis uses bounded worker threads, and BOM streaming uses SSE. [API worker and stream contracts](api.md#agent-worker-behavior)

## Deterministic engineering data

`robo_market_service.circuit` checks explicit DC nets and supplied operating-point limits against the reviewed part pin/supply catalog. It returns compatible, incompatible or unknown; missing data is not filled by the LLM. `robo_market_service.datasheets` extracts recognized manufacturer-text table rows with hashes and line evidence, without fetching URLs or changing the catalog. These modules remain AI-free. PDF/OCR and image geometry use optional `documents` dependencies; the base SDK retains its two dependencies.

The API exposes separate offline engineering routes. SDK agent callers can supply a circuit to merge the rule result into their compatibility report; checkpoints include that input in their identity. PDFium jobs run in bounded subprocesses; Tesseract OCR preserves page/token evidence. Orthogonal wire tracing emits reviewable net proposals, and an explicit review call converts selected signal nets into circuit inputs. No image result is treated as electrical proof. [Engineering contracts](sdk.md#deterministic-circuit-checks)

## Extension points

`BaseStore` defines `search` and capability metadata. `@register_store` registers by the exact `BaseStore.name` when its module is imported. Unified sync/async search, functional `search_provider`, API metadata/health, watchlist validation and web search filters discover this registry. Shipping rules live on each provider class. [Plugin integration checklist](plugin-development.md)

`EventDispatcher` exposes `on_request`, `on_product`, `on_error` and `on_result`. Unified searches aggregate store failures, so use error hooks for raised exceptions and provider-health telemetry for swallowed parser failures. [SDK examples](sdk.md)

## Exception hierarchy

```text
RoboMarketError
├── NetworkError
│   ├── StoreUnavailableError
│   ├── CaptchaDetectedError
│   ├── RateLimitError
│   └── TimeoutError
└── ParsingError
    ├── SchemaDriftError
    └── PartialResponseError
```

[Concurrency decision](adr/0001-use-threadpool-and-curl-cffi.md) · [Layering decision](adr/0002-four-layered-architecture.md)

## Persistent data authority

Each persistent store owns a distinct boundary so local-first clients (`bomTR`, web/desktop UI) and server-side services (`robo-api`) do not silently conflict:

| Data domain | Store & default location | Authority & lifecycle |
| :--- | :--- | :--- |
| BOM projects & local inventory | Browser profile (`localStorage` / `chrome.storage.local` in `bomTR`) | Authoritative on the user's client; exported explicitly as JSON/CSV. |
| Core search cache | Redis (`ROBO_REDIS_URL`) or SQLite (`~/.cache/robo_market_search/search_cache.db`) | Ephemeral TTL cache (`robo:v2` SHA-256 keys); safe to purge at any time. |
| Service search cache | SQLite (`search_cache.db` in working directory) | Ephemeral TTL cache for synonym-expanded and filtered service queries. |
| Saved offers, price observations & notifications | Server SQLite (`ROBO_WATCH_DB_PATH`, default `~/.local/share/robo_market_search/watchlist.db`) | Single source of truth for tracked offers and `PriceObservation` history across API and `bomTR`. |
| Provider health telemetry | Redis (`ROBO_REDIS_URL`) or SQLite (`ROBO_HEALTH_DB_PATH`, default `~/.local/share/robo_market_search/provider_health.db`) | Rolling window (`WINDOW_SIZE=100`) per provider; survives API restarts. |
| Agent CLI credentials | OS credential store (`keyring` / macOS Keychain; `0600` fallback) | Authoritative for `robo-agent` CLI keys; `config.json` stores non-secret preferences only. |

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
