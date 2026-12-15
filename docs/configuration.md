# Configuration

Configuration has three separate entry points: Python constructor arguments, REST API settings, and agent CLI options/configuration. They do not read all the same environment variables.

## REST API settings

`Settings` in `src/robo_market_api/app/core/config.py` reads process environment and an optional `.env` in the working directory (start from [`.env.example`](../.env.example)). Names are case-sensitive; unknown `.env` fields are ignored. Keep real secrets out of Git. Compose explicitly passes selected settings, so export its listed variables before starting containers.

| Variable | Default | Scope |
| :--- | :--- | :--- |
| `HOST`, `PORT` | `0.0.0.0`, `8000` | `robo-api` bind address |
| `DEBUG`, `LOG_LEVEL` | `false`, `INFO` | Reload and API logging |
| `API_V1_PREFIX` | `/api/v1` | Versioned API route prefix |
| `CORS_ORIGINS` | `["*"]` | JSON array of allowed origins; wildcard disables credentialed CORS |
| `OPENAI_API_KEY` | Unset | Default OpenAI key |
| `OPENAI_BASE_URL` | Unset | Configured OpenAI-compatible endpoint |
| `OPENAI_MODEL` | `gpt-4o` | Server OpenAI model default |
| `ROBO_AGENT_PROVIDER` | `openai` | Default REST LLM provider |
| `ROBO_AGENT_KEY` | Unset | Configured provider key |
| `ROBO_AGENT_BASE_URL` | Unset | Configured provider endpoint |
| `ROBO_AGENT_MODEL` | Unset | Configured provider model |

Per-request BYOK options override configured defaults. See [API headers](api.md#byok-headers). These settings configure provider calls rather than authenticating API users.

## Search cache

| Control | Default | Behavior |
| :--- | :--- | :--- |
| `UnifiedSearchClient(use_cache=...)` | `True` | Enable unified cache |
| `cache_ttl_seconds` constructor argument | `7200` | Default cache TTL in seconds |
| `ROBO_REDIS_URL` | Unset | Select Redis for unified cache; requires `[redis]` |
| `SearchService(use_cache=...)` | `True` | Enable its SQLite service cache and configure the inner client |

Unified SQLite defaults to `~/.cache/robo_market_search/search_cache.db`, falling back to temporary storage then memory if needed. Özdisan and Motorobit have 3600-second source TTLs. `ServiceCache` is SQLite-only and defaults to `search_cache.db` in the working directory. It is separate from unified cache. `CACHE_ENABLED` and `CACHE_TTL_SECONDS` environment variables are not implemented.

Cache keys use a versioned `robo:v2` namespace and canonical SHA-256 identities. Service entries distinguish provider registrations, limits, synonym switches, expanded query lists and technical filters. Older entries are not read by the new key format and can expire normally. REST `use_cache=false` bypasses both reading and writing of service results. Sorting is applied after the cached result is retrieved.

REST agent analysis and BOM generation use `SearchService(use_cache=False)` so LLM-derived queries do not enter the disk cache. The standalone Python/CLI agent's explicit cache settings remain available.

REST cart calculations and watchlist checks obtain fresh store results. For an SDK call requiring fresh results, set `use_cache=False` on the client or supported call.

## External store plugins

`ROBO_STORE_PLUGINS` is an explicit comma-separated entry-point allowlist, for example `mystore,anotherstore`. It defaults to empty. Default `UnifiedSearchClient`/`Client` construction reads the process environment; clients given a private registry ignore it. The REST factory also reads this setting from process environment or its `.env` file. The value is a string, not a JSON array.

Install trusted provider packages first. A missing, ambiguous or invalid selected plugin raises `StorePluginError`; it is not silently skipped. Installing a package or discovering metadata alone does not execute its provider module. Registration is additive and process-local; removing a name from configuration requires a restart or explicit unregister to remove an already-loaded provider. [Authoring, loading and limits](plugin-development.md)

## Optional document tools

`[documents]` installs Pillow and pypdfium2; `[all]` includes them too. The base package and `[api]` do not require these libraries. Install a local `tesseract` executable with English language data for OCR. It is discovered on `PATH`; the REST API cannot select an arbitrary executable or input filesystem path. No OCR/API key is required. Missing optional tools return HTTP 503 on document routes while other routes remain available.

PDF parsing/rendering uses a subprocess per job, with two admitted PDF jobs per API process. OCR admits two local subprocesses independently and sets `OMP_THREAD_LIMIT=1`. Fixed byte, pixel, page, text and time limits are listed in the [document SDK contract](sdk.md#pdf-ocr-and-schematic-images). Inputs use private temporary directories and are removed on normal completion or handled failure. No upload store or remote document fetch is configured. The PyInstaller sidecar dispatches PDF worker subprocesses through a private startup flag and collects the optional PDF/Pillow libraries at build time; Tesseract remains an external runtime tool.

## Local agent checkpoints

`RoboMarketAgent.run(..., checkpoint_path=...)` and CLI `--checkpoint PATH` explicitly select a local JSON path. There is no checkpoint environment setting. Completed planning outputs are plaintext and may contain project details. Provider credentials and raw endpoint settings are excluded; identity settings are hashed. POSIX-created checkpoint files use mode `0600`; Windows uses the directory's ACL. Atomic replacement retains the previous completed stage if writing fails.

A sibling `.lock` file supplies process exclusion and may remain after completion. Do not remove it while a run is active. Both files can be deleted after the run ends. The example suffixes `*.checkpoint.json` and `*.checkpoint.json.lock` are ignored by Git. REST JSON/SSE has no local checkpoint path option. [Resume contract](../src/robo_market_agent/README.md#kesilen-çalışmadan-devam-etme)

## Saved offers and notifications

| Variable | Default | Purpose |
| --- | --- | --- |
| `ROBO_WATCH_DB_PATH` | `~/.local/share/robo_market_search/watchlist.db` | SQLite file containing offers, observations, and notification state |
| `ROBO_HEALTH_DB_PATH` | `~/.local/share/robo_market_search/provider_health.db` | SQLite file for persistent provider health telemetry (used when `ROBO_REDIS_URL` is not set) |
| `ROBO_WORKSPACE_DB_PATH` | `~/.local/share/robo_market_search/workspaces.db` | SQLite file for multi-user workspaces, hashed API keys, usage metering, and workspace sync |
| `ROBO_DATABASE_URL` | *(unset)* | Optional PostgreSQL DSN (`postgresql://...`, requires `[postgres]` extra) for workspace BOM/inventory/delivery sync |
| `ROBO_COMPONENT_CATALOG_PATH` | *(unset)* | Optional path to a JSON file registering additional datasheet-backed components into `ComponentCatalog` |
| `ROBO_REQUIRE_WORKSPACE_AUTH` | `false` | When `true`, requires a valid `X-Workspace-Key` header on `/api/v1/*` routes (excluding `/health`) |
| `ROBO_WATCH_INTERVAL_SECONDS` | `900` | Minimum time between checks for each offer. The minimum setting is 60 seconds. |
| `ROBO_WATCH_DELIVERY_KEY` | Unset | The UUID used in `X-Watch-Key` for the one watchlist whose notifications are forwarded by this API instance. Keep it private. |
| `ROBO_WATCH_WEBHOOK_URL` | Unset | Operator-configured HTTPS destination. Redirects are treated as delivery failures. |
| `ROBO_WATCH_WEBHOOK_SECRET` | Unset | Shared signing secret required when a webhook URL is configured. |
| `ROBO_WATCH_TELEGRAM_TOKEN` | Unset | Bot token used for outbound watchlist notifications. |
| `ROBO_WATCH_TELEGRAM_CHAT_ID` | Unset | Numeric destination ID. Start a chat with the bot or add it to the designated group first. |

Keep the API process running to monitor offers. Its worker checks for due work every 30 seconds after each batch. Slow store responses can delay notifications. Both Docker Compose configurations put the database under `/data` on a named volume so it persists across container replacements.

Set the delivery key and both variables for at least one channel on the API server. For Compose, export the variables before starting the API container. The worker queues new alerts only and retries unsuccessful attempts up to five times per channel with exponential backoff. A timeout or crash after remote acceptance can cause a retry. Webhook receivers can deduplicate by event ID. Telegram messages may repeat in that case.


---

## Shipping defaults and overrides

These are provider-class defaults exposed by `shipping_defaults()` (`SHIPPING_DEFAULTS` remains a compatibility snapshot), not a guarantee of the stores' current checkout policies. Confirm the checkout amount before purchasing.

### Default Thresholds (TL)

| Store | Flat shipping fee (TRY) | Free shipping threshold (TRY) |
| --- | ---: | ---: |
| Robotistan | 34.90 | 1500.00 |
| Robolink | 39.90 | 1500.00 |
| Robo90 | 39.90 | 1500.00 |
| Direnç.net | 29.90 | 1500.00 |
| Özdisan | 50.00 | 2000.00 |
| Motorobit | 39.90 | 1500.00 |

The web cart reads these defaults from `GET /api/v1/optimize/shipping`. Shipping is calculated once per store using the quantity-adjusted merchandise subtotal. [Cart settings and CSV output](bom-workflow.md#sepeti-ve-kargo-hesabını-kontrol-etme)

### Overriding via CLI

```bash
robo-search cart "ESP32" "Relay Module" \
  --free-robotistan 1000 \
  --free-robolink 1200 \
  --shipping-robotistan 50
```

### Overriding via Python SDK

```python
from robo_market_search import UnifiedSearchClient, ShippingInfo

client = UnifiedSearchClient()

overrides = {
    "Robotistan": ShippingInfo(flat_rate=50.0, free_shipping_min=1000.0),
    "Robolink": ShippingInfo(flat_rate=40.0, free_shipping_min=1200.0),
}

result = client.cart_search(queries=["ESP32", "0.96 OLED"], shipping_overrides=overrides)
```

---

## Agent CLI credentials

The CLI reads provider-specific `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `GROQ_API_KEY` and `DEEPSEEK_API_KEY`. Key precedence is explicit `--api-key`, provider environment, then saved configuration. `--model` and `--base-url` take precedence over `OPENAI_MODEL` and `OPENAI_BASE_URL`, then saved provider values. `ROBO_AGENT_*` server settings are not read by this CLI.

Non-secret preferences (`default_provider`, `*_model`, `*_base_url`) are stored in `Path.home() / ".config/robo-market-agent/config.json"`. API keys are stored in the OS credential store (`keyring` if installed, or macOS Keychain via `/usr/bin/security`; on headless hosts without a keychain, a `0600`-permission fallback file is used with a warning). Legacy plaintext `*_api_key` entries in `config.json` are automatically migrated to the credential store and stripped from JSON on load.

```json
{
  "default_provider": "deepseek",
  "deepseek_model": "deepseek-chat"
}
```

Use `robo-agent config set`, `robo-agent config show` and `robo-agent config clear` to manage it. `RoboMarketAgent` itself does not persist keys. Its Python default is mock; CLI default selection uses saved provider configuration, an available OpenAI key, or mock.

## Telegram polling bot

`robo-bot` reads `--token` first, then `TELEGRAM_BOT_TOKEN`. It does not read `BOT_TOKEN`. Watchlist outbound Telegram uses the separate settings above. [Bot guide](telegram.md)

<!-- explanatory-diagram:start -->

## Explanatory diagram

REST reads .env and ROBO_AGENT_*; agent CLI reads provider environment keys and its flat JSON configuration.

![Configuration scopes](diagrams/configuration.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["Choose the consumer<br/>SDK / REST API / agent CLI"]
    N1["Resolve consumer settings<br/>constructors / Settings / CLI options"]
    N0 -->|"CONFIGURE"| N1
    N2["Create cache or provider<br/>SQLite / optional Redis / LLM"]
    N1 -->|"SELECT"| N2
    N3["Handle the request<br/>search / agent analysis / monitoring"]
    N2 -->|"EXECUTE"| N3
```

</details>

[Standalone HTML diagram](diagrams/configuration.html)
<!-- explanatory-diagram:end -->
