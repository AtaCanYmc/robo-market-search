# Copilot Instructions

## Repository shape

This is a Python `src`-layout package and application stack for Turkish electronics
marketplaces. Python 3.10+ is required.

- `src/robo_market_search/`: core, framework-free scraping SDK. It contains the six
  store providers, unified search/client, shared models, cache/resilience, cart
  calculations, CLI, MCP, and Telegram bot.
- `src/robo_market_service/`: AI-free orchestration between the core SDK and higher-level
  consumers. `SearchService` adds normalization, synonym expansion, retries,
  deduplication, ranking, service caching, and cart access.
- `src/robo_market_agent/`: hardware planning agent with dependency-injected LLM
  providers and a seven-step pipeline.
- `src/robo_market_api/`: FastAPI application and BYOK REST API.
- `app/frontend/`: separate Vite/React/TypeScript Tauri frontend.
- `tests/`: mock-based pytest suite; live marketplace calls are not required.
- `docs/`: architecture and integration documentation. `Makefile`, `pyproject.toml`,
  `.pre-commit-config.yaml`, and `.github/workflows/test.yml` are authoritative over
  older prose where they differ.

## Working with the architecture

Keep dependency direction inward: API and agent code depend on the service/core layers;
`robo_market_service` must remain AI-free; `robo_market_search` must remain free of
FastAPI and AI dependencies.

Search flow:

1. `UnifiedSearchClient` fans out across Robolink, Robotistan, Robo90, Direncnet,
   Ozdisan, and Motorobit.
2. Store clients return normalized `Product` objects.
3. `ThreadPoolExecutor` is used for synchronous search and `asyncio`/`run_in_executor`
   for asynchronous search.
4. Results are cached and sorted by price; failed store calls are isolated through
   per-store circuit breakers and event hooks.
5. `SearchService` adds its own cache, retries, synonym expansion, deduplication, and
   ranking before agent/API consumers receive results.

When adding a marketplace, subclass `BaseStore`, implement `search`, set `name` and
`capabilities`, and register it with `@register_store`. Also update the six-store
contracts and public exports. See `docs/plugin-development.md`.

Do not add HTTP/FastAPI/LLM concerns to shared search models or core store clients.
Keep provider-specific parsing inside the provider package.

## Setup and verification

Use the repository virtual environment and Make targets:

```bash
make setup
make check
make test
```

`make setup` installs `".[all,dev]"` and both pre-commit hook types. `make check` runs
format checking, Ruff, and mypy through pre-commit. `make fix` applies Ruff formatting
and fixes.

Relevant checks:

```bash
make lint
make lint-fix
make format
make format-check
make typecheck
make pre-commit
make test
make test-v
make test-cov
make build
```

Run one test file or test case directly:

```bash
pytest tests/test_store_contract.py
pytest tests/test_resilience.py::test_breaker_opens_after_threshold_and_recovers
```

CI runs pre-commit before pytest and tests Python 3.10, 3.11, and 3.12. Frontend checks
are separate:

```bash
cd app/frontend
npm run lint
npm run build
npm run dev
npm run desktop:dev
```

Bruno API tests require a running API and the Bruno CLI:

```bash
make run-api
make test-api
```

## Code conventions

- Ruff and mypy configuration live in `pyproject.toml`; Ruff covers `src`, `tests`,
  `app`, and `scripts`. Formatting uses double quotes, 4 spaces, LF endings, and a
  127-character line length.
- Strict mypy rules apply to `robo_market_search.shared.*`,
  `robo_market_search.unified.*`, and `robo_market_service.*`.
- Public package exports must stay synchronized with `__all__` in package `__init__.py`
  files.
- User-facing text and much existing documentation are Turkish. Preserve that language
  in user-visible strings and add Turkish-facing docs consistently.
- Prices and shipping thresholds use TL; use the constants in `SHIPPING_DEFAULTS` and
  `ShippingInfo` for cart behavior rather than duplicating thresholds.
- The core cache uses SQLite by default and Redis only when `ROBO_REDIS_URL` is set.
  `UnifiedSearchClient(use_cache=True, cache_ttl_seconds=7200)` is the cache entry
  point; `ServiceCache` is a separate SQLite service cache.
- `RoboMarketAgent` does not own API keys. REST requests accept BYOK headers and process
  configuration, while the CLI may persist its own configuration under
  `~/.config/robo-market-agent/config.json`.
- Provider names are lowercase CLI/API keys:
  `robolink`, `robotistan`, `robo90`, `direncnet`, `ozdisan`, `motorobit`.
  LLM provider names are `openai`, `anthropic`, `gemini`, `groq`, `deepseek`,
  `ollama`, and `mock`.
- Store and resilience behavior is tested with mocks and `FakeRedis`-style doubles.
  Patch `UnifiedSearchClient.search`, provider `requests.get/post`, or `MockLLMProvider`
  rather than relying on live marketplace or LLM traffic.
- For release automation, use Conventional Commit types and scopes. Do not hand-edit
  versions, `CHANGELOG.md`, or `# x-release-please-version` markers.

## Before changing a subsystem

- Store providers: read `docs/providers.md`, `docs/plugin-development.md`, and
  `tests/test_store_contract.py`.
- Caching/resilience: inspect `shared/cache.py`, `shared/breaker.py`, and
  `tests/test_resilience.py`.
- Search service behavior: inspect `SearchService`, `SynonymExpander`, and
  `tests/test_search_service.py`.
- Agent changes: inspect the pipeline stages and mock provider tests before changing
  orchestration or prompts.
- REST endpoints: inspect FastAPI routers, Pydantic request/response models, service
  dependencies, and `tests/test_api/`.
- Frontend changes: work in `app/frontend/`; Python make targets do not validate the
  TypeScript app.
