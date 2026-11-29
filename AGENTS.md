# AGENTS.md

Guidance for coding agents in this repo. Prefer executable sources (`pyproject.toml`, `Makefile`, `.pre-commit-config.yaml`, `.github/workflows/`, the code) over prose docs; known stale docs are listed at the end.

## What this is

`robo-market-search` — a Python library + app stack that searches 6 Turkish electronics/robotics marketplaces (**Robolink, Robotistan, Robo90, Direnç.net, Özdisan, Motorobit**; `STORE_NAMES`, `default_registry` keyed by `BaseStore.name`, `search_provider` takes lowercase keys `robolink/robotistan/robo90/direncnet/ozdisan/motorobit`) in parallel, plus cart/shipping optimization, an AI hardware agent, CLI/MCP/Telegram/REST frontends, and a Tauri+React app. User-facing strings and most docs are Turkish; prices are TL. Requires **Python ≥3.10** (CI: 3.10–3.12; pre-commit pins python3.11; mypy `python_version=3.10`; repo `.venv` is 3.11).

## Setup

- `make setup` = `pip install -e ".[all,dev]"` + `pre-commit install` + `pre-commit install --hook-type commit-msg`. Core only: `pip install -e .`. Optional extras (not installed by default): `cli`, `mcp`, `bot`, `agent`, `api`, `redis`, `all`, `dev`. Console scripts are always registered, but need matching extra: `robo-search`→`[cli]`, `robo-mcp`→`[mcp]`, `robo-bot`→`[bot]`, `robo-agent`→`[agent]`, `robo-api`→`[api]`. `uv` is available and `uv.lock` is committed; `uv build` for builds.
- Repo has `.venv/`; `make` auto-uses `.venv/bin/*` when `.venv/bin/python` exists. No `.env` is committed; `robo-api` reads `.env` if present (see Configuration). `.env`/`.env.*` are gitignored.
- Live searches hit real marketplaces (scraping; `curl_cffi` TLS impersonation + retries + per-store circuit breaker); no network needed for tests.

## Commands (verified)

Order in CI (`.github/workflows/test.yml`): **lint → test**; `test` job `needs: lint`. Lint job = `pre-commit run --all-files` (ruff + ruff-format + mypy + file hygiene; `SKIP=conventional-pre-commit` in CI) then pytest. Locally, run `make check` (= `format-check` + `lint` + `typecheck`) then `make test`.

- `make check` / `make fix` (`format` + `lint-fix`)
- `make lint` = `ruff check src tests app scripts`; `make lint-fix`; `make format` = `ruff format src tests app scripts`; `make format-check`
- `make typecheck` = `pre-commit run mypy --all-files` (mypy mirror hook; only `^src/` files; `--config-file=pyproject.toml`) — not plain `mypy`, though `[tool.mypy]` in pyproject also configures direct `mypy`. Run `pre-commit run mypy --all-files`.
- `make pre-commit` = `pre-commit run --all-files`
- `make test` = `pytest`; `make test-v`; `make test-cov`. `make` picks `.venv/bin/pytest`.
- Single test: `pytest tests/test_resilience.py::test_breaker_opens_after_threshold_and_recovers`; `pytest tests/test_store_contract.py`. `pythonpath=["src"]`, `testpaths=["tests"]`, no markers, no `conftest.py`.
- Services: `make run-api` (`uvicorn robo_market_api.app.main:app --reload :8000`); `robo-api`; `make run-mcp` (`robo-mcp`); `make run-bot` (`robo-bot`, needs `BOT_TOKEN`); `make run-agent` (`robo-agent`); `make run-cli`. Docker: `make docker-up` / `make app-up` (`app/docker-compose.yml`). Bruno API tests: `make test-api` needs `bru` (`npm i -g @usebruno/cli`) + running API. `make build`, `make clean`, `make help`.
- `app/frontend` is separate npm (`npm run dev`, `build`, `lint`, `tauri`; Vite :3000); not covered by pytest. Ruff/Python checks still run over `app/` (e.g. `app/backend/main.py`, which prepends `src` to `sys.path`). `app/frontend/node_modules` present.

## Layout / package boundaries

Single distribution `robo-market-search`, **src layout**, four packages under `src/` (all shipped; mypy/ruff treat `robo_market_search`, `robo_market_service`, `robo_market_agent`, `robo_market_api` as first-party):

1. **`robo_market_search`** — core scraping SDK; keep minimal deps (only `curl_cffi`, `beautifulsoup4`; ADR 0002). Per-store clients `robolink/`, `robotistan/`, `robo90/`, `direncnet/`, `ozdisan/`, `motorobit/`; `unified/` (`UnifiedSearchClient`, `Client` alias; `STORE_NAMES`; `SHIPPING_DEFAULTS`; `ThreadPoolExecutor`; `use_cache`); `search/api.py` (`search`, `search_multiple`, `search_provider`); `cart/`; `providers/` (`BaseStore`, `StoreCapability`, `StoreRegistry`, `default_registry`, `@register_store`); `shared/` (`models` incl. `Product`, `ShippingInfo`, `CartSearchResult`; `exceptions` `RoboMarketError→NetworkError→…`, `ParsingError`; `cache`; `http.HTTPClient`; `breaker`; `events`); `cli/`, `mcp/`, `bot/`. New marketplaces: subclass `BaseStore`, `@register_store`, see `docs/plugin-development.md`. Console scripts: `robo-search`, `robo-mcp`, `robo-bot`.
2. **`robo_market_service`** — no-AI layer between core and consumers: `SearchService` (`use_cache`, `cache_ttl_seconds`, `max_retries`, `retry_delay_seconds`; `search_single`, `cart_search`; synonym expansion, dedup, ranking; retry), `ServiceCache`, `ServiceSearchRequest/Result`, `SynonymExpander`. SQLite-only `ServiceCache` + inner `UnifiedSearchClient` cache (`ROBO_REDIS_URL`). Consumed by `robo_market_agent` + `robo_market_api`; core `robo-search` uses `UnifiedSearchClient` directly.
3. **`robo_market_agent`** — AI hardware agent (BYOK); `RoboMarketAgent(llm_provider=..., search_service=...)`; 7-step `pipeline/`; `BaseLLMProvider`; providers `OpenAIProvider`, `GeminiProvider`, `AnthropicProvider`, `DeepSeekProvider`, `GroqProvider`, `OllamaProvider`, `MockLLMProvider`; `RoboMarketAgent` default is `MockLLMProvider`; provider names `openai|anthropic|gemini|groq|deepseek|ollama|mock`; prompts are `prompts/*.txt` **package data**; `robo-agent` CLI uses `--provider`, per-provider env keys (`OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `GROQ_API_KEY`, `DEEPSEEK_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL`) + saved `~/.config/robo-market-agent/config.json`, defaulting to `openai`/`mock`. (`ROBO_AGENT_PROVIDER`/`ROBO_AGENT_KEY`/`ROBO_AGENT_BASE_URL`/`ROBO_AGENT_MODEL` are read by `robo_market_api`, not the `robo-agent` CLI.) `robo-agent` extra pulls in `openai`, `groq`, `anthropic`, `google-generativeai`, `ollama`.
4. **`robo_market_api`** — FastAPI; `create_app()`, `app = create_app()`, `robo_market_api.app.main:app`; `robo-api` → `cli_main`; `/api/v1`, `/docs`, `/redoc`, `/openapi.json`, `/health`; BYOK (below); `robo_market_api.app.core.config.settings`; `app/` container wraps it.

`app/` = Tauri v2 + React + Vite + TS frontend + FastAPI backend container (not Python package `robo_market_api.app`); `website/` static; `bruno/` Bruno collection; `Formula/` Homebrew; `scripts/build_sidecar.py`; `examples/`; `deploy/hf-spaces`; `docs/`.

## Architecture notes

- 4-layer decoupled design (`docs/adr/0002-four-layered-architecture.md`); layer 1 must stay AI- and framework-free; `robo_market_service` must stay AI-free.
- Concurrency: `ThreadPoolExecutor` across stores + `asyncio` variant `search_async`; HTTP via `curl_cffi` TLS impersonation; auto retry on 403/429/timeout; `CircuitBreaker` per store; per-store `SOURCE_TTLS` (`Ozdisan`/`Motorobit` 3600s; default 7200s); `EventDispatcher` hooks `on_request/on_product/on_error/on_result`.
- `UnifiedSearchClient(use_cache=True, cache_ttl_seconds=7200)`. Cache backend via `make_cache`: **Redis if `ROBO_REDIS_URL` set (needs `[redis]`), else SQLite** at `~/.cache/robo_market_search/search_cache.db` (fallback `/tmp/robo_market_search`, then `:memory:`). `robo_market_service.ServiceCache` is **SQLite-only**, wraps `SearchCache`, `db_path="search_cache.db"` (CWD; repo-root `search_cache.db` is a gitignored runtime artifact), `default_ttl_seconds=7200`; `SearchService` also builds an inner `UnifiedSearchClient` cache (`ROBO_REDIS_URL`).
- Shipping/cart: `SHIPPING_DEFAULTS`, `ShippingInfo`, `cart_search`, `shipping_overrides`; defaults/flags in `docs/configuration.md` but **code wins**.
- `RoboMarketAgent` itself stores no keys; BYOK; `robo-api` accepts per-request keys; only the `robo-agent` CLI persists keys (`~/.config/robo-market-agent/config.json`).

## Testing

- `pytest`, no custom markers/conftest; `pytest-cov` only for `make test-cov`; **tests are mock-based and run offline**; provider tests `monkeypatch` the provider module's `requests.get/post` (e.g. `robo_market_search.motorobit.client.requests.get`); patch `UnifiedSearchClient.search`; `MockLLMProvider`; `SearchService(use_cache=False)`; `RedisSearchCache(client=FakeRedis,...)`; `CircuitBreaker(clock=...)`.
- `tests/test_store_contract.py` asserts all 6 stores registered + `BaseStore` contract; `tests/test_api/` FastAPI; `tests/test_agent_pipeline.py`, `test_llm_providers.py`, `test_search_service.py`, `test_resilience.py`, `test_framework_features.py`, `test_search_library.py`. Currently `pytest -q` → all pass. (CONTRIBUTING warns some integration tests may be skipped in CI because marketplaces block CI IPs; none in current tree.)
- `make test-api` (Bruno) is separate; needs `bru` + live API; not part of pytest/CI.

## Lint / format / typecheck

Ruff + mypy, all config in `pyproject.toml`. **Ruff runs on `src tests app scripts`** (`examples` excluded; per-file-ignores e.g. `app/*`/`bot`/`cli`/`cart` `B008`, `src/robo_market_api/*` `B008`, `src/robo_market_agent/cli.py` `B008`, `src/robo_market_search/cli/*` `UP`, `cart/*` `UP`). `target-version = "py38"`. Line length **127**; double quotes; 4-space; LF; magic trailing comma kept. isort `force-sort-within-sections`, `split-on-trailing-comma`, first-party `robo_market_search/robo_market_service/robo_market_agent/robo_market_api`. Lint `select = E,W,F,I,UP,B,C4,SIM,TCH,RUF` with ignores incl. `UP006/UP007/UP045/UP035`, `E501`, `E722`, `RUF012`, `SIM108`, `B904`, `TC001`, `RUF001-3`.

- **Mypy strictness**: `robo_market_search.shared.*`, `robo_market_search.unified.*`, `robo_market_service.*` require `disallow_untyped_defs`, `disallow_incomplete_defs`, `warn_return_any`. Type hints required in `shared/` + `unified/`, encouraged everywhere; Google-style docstrings; `mypy_path=src`, `ignore_missing_imports`, `warn_unused_configs`, `warn_redundant_casts`, `check_untyped_defs`.
- Pre-commit hooks: trailing-whitespace, end-of-file-fixer, check-yaml/toml/json, check-merge-conflict, check-added-large-files (1000KB), check-case-conflict, debug-statements, mixed-line-ending→LF, ruff `--fix --exit-non-zero-on-fix`, ruff-format, mypy (`^src/`, extra types+pydantic), conventional-pre-commit on `commit-msg`. `make typecheck`/`make pre-commit` run hooks; note hook revs may auto-update (`pre-commit-autoupdate.yml`).

## Conventions

- **Conventional Commits** (enforced by commit-msg hook + CI skip; types `feat,fix,perf,refactor,docs,test,build,ci,chore,revert` [+`style` hook]); `!`/`BREAKING CHANGE:` = major; scopes like `feat(cli):`, `fix(robotistan):`. `CONTRIBUTING.md` table.
- Language/style: Google docstrings; `from __future__ import annotations`; `typing.Dict/List/Optional` used widely (not banned); keep package `__init__.py` `__all__` in sync with exports.

## Releases & versioning (do not hand-edit)

- **release-please** automated (`.github/workflows/release-please.yml`, `release-please-config.json`, `.release-please-manifest.json`). Conventional-Commit PRs → Release PR bumps version + `CHANGELOG.md`; merge → tag + GitHub Release + PyPI (OIDC). Don't bump versions, edit `CHANGELOG.md`, or rename `# x-release-please-version` markers. Managed files include `pyproject.toml`, `.release-please-manifest.json`, `src/robo_market_search/__init__.py`, `src/robo_market_api/__init__.py`, `src/robo_market_api/app/core/config.py`, `src/robo_market_search/cli/main.py`, `app/frontend/package.json`, `app/frontend/src-tauri/tauri.conf.json`, `app/frontend/src-tauri/Cargo.toml`, `website/index.html`. `__version__` falls back to `"1.13.0"`.

## Configuration (runtime)

- Core cache env: **`ROBO_REDIS_URL`**.
- Agent env: `ROBO_AGENT_PROVIDER`, `ROBO_AGENT_KEY`, `ROBO_AGENT_BASE_URL`, `ROBO_AGENT_MODEL`, `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL`, `BOT_TOKEN`, `LOG_LEVEL`. `ROBO_AGENT_*` are read by `robo-api`; the `robo-agent` CLI reads per-provider env + saved config, not `ROBO_AGENT_PROVIDER`.
- `robo-api` (`robo_market_api.app.core.config.Settings`, pydantic-settings): reads process env **and `.env`** (case-sensitive, `extra=ignore`, `env_file=".env"`); `HOST`, `PORT`, `DEBUG`, `LOG_LEVEL`, `CORS_ORIGINS`, `API_V1_PREFIX`, `OPENAI_*`, `ROBO_AGENT_*`.
- **BYOK REST headers** (`/api/v1/agent/*`): `X-API-Key`, `X-OpenAI-API-Key`, `X-OpenAI-Base-URL`, `X-Base-URL`, `X-OpenAI-Model`, `X-Gemini-API-Key`, `X-Anthropic-API-Key`, `X-Provider`, `Authorization: Bearer …`; precedence payload > `X-OpenAI-API-Key` > Bearer > `X-API-Key` > provider-specific.
- Full table + shipping overrides: `docs/configuration.md`.

## Known stale docs / gotchas

- **`docs/configuration.md` lists `CACHE_ENABLED` and `CACHE_TTL_SECONDS` — NOT implemented in code.** Cache control is constructor args (`use_cache`, `cache_ttl_seconds`) + `ROBO_REDIS_URL`. Its shipping numbers also differ from `SHIPPING_DEFAULTS`.
- **`CONTRIBUTING.md`**: says `flake8` (actually **ruff**); says Python **3.8+** (actually **≥3.10**); `make lint`/`ruff check .` simplified (actual dirs `src tests app scripts`); "hooks run all checks on every commit"; `docs/development.md` layout omits `src/`, lists 4 stores (6 now), and is missing `ozdisan`, `motorobit`, `providers`, `shared`, `search`. Trust `Makefile`/`pyproject.toml`.
- `docs/adr/0001…` says `impersonate="chrome"`; code uses `curl_cffi` `safari15_5`/`chrome120`.
- `.gitignore` lists `uv.lock` but it **is tracked**. `app/frontend` has its own `package-lock.json`.
- Not AI-agent instruction sources: `.aider.conf.yml.example` (template only), `anti-slop/`, `brag-output/`, `.idea/`, `dist/`, `app/frontend/dist`. No `opencode.json`.

## Where to look

`docs/` (`architecture`, `plugin-development`, `providers`, `development`, `configuration`, `sdk`, `cli`, `mcp`, `api`, `telegram`, `adr/`, `troubleshooting`, `faq`, `hosting`, `integrations`, `getting-started`, `roadmap`), `CONTRIBUTING.md`, per-package `README.md`s (`src/robo_market_*/`, `app/README.md`, `bruno/README.md`), `docs/adr/0001-use-threadpool-and-curl-cffi.md`, `docs/adr/0002-four-layered-architecture.md`.
