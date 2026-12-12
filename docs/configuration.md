# Configuration Guide

Robo Market Search can be configured via environment variables, configuration files (`config.json`), or programmatic parameter overrides.

---

## ⚙️ Environment Variables Table

| Variable | Type | Default | Description |
| :--- | :--- | :--- | :--- |
| `LOG_LEVEL` | String | `INFO` | Logging level (`DEBUG`, `INFO`, `WARNING`, `ERROR`) |
| `ROBO_REDIS_URL` | String | None | Redis URL (for example `redis://localhost:6379/0`). When set, search results are cached in Redis instead of SQLite. Requires `pip install "robo-market-search[redis]"` |
| `ROBO_AGENT_PROVIDER` | String | `openai` | Default LLM provider for AI Agent (`openai`, `gemini`, `anthropic`, `deepseek`, `groq`, `ollama`, `mock`) |
| `ROBO_AGENT_KEY` | String | None | Default API Key for LLM provider |
| `OPENAI_API_KEY` | String | None | Direct OpenAI API Key |
| `OPENAI_BASE_URL` | String | `https://api.openai.com/v1` | Target OpenAI-compatible endpoint URL (OpenAI, OpenRouter, Ollama, DeepSeek, etc.) |
| `OPENAI_MODEL` | String | `gpt-4o` | Default model identifier |
| `HOST` | String | `0.0.0.0` | REST API server binding host |
| `PORT` | Integer | `8000` | REST API server port |
| `BOT_TOKEN` | String | None | Telegram Bot token from @BotFather |

---

## Search cache

Set `use_cache` and `cache_ttl_seconds` on `UnifiedSearchClient` or `SearchService`. The default TTL is 7200 seconds. The unified cache uses shorter source TTLs for Özdisan and Motorobit and can use Redis through `ROBO_REDIS_URL`. Cart optimization through REST and watchlist checks obtain fresh store results.

## Saved offers and notifications

| Variable | Default | Purpose |
| --- | --- | --- |
| `ROBO_WATCH_DB_PATH` | `~/.local/share/robo_market_search/watchlist.db` | SQLite file containing offers, observations, and notification state |
| `ROBO_WATCH_INTERVAL_SECONDS` | `900` | Minimum time between checks for each offer. The minimum setting is 60 seconds. |
| `ROBO_WATCH_DELIVERY_KEY` | Unset | The UUID used in `X-Watch-Key` for the one watchlist whose notifications are forwarded by this API instance. Keep it private. |
| `ROBO_WATCH_WEBHOOK_URL` | Unset | Operator-configured HTTPS destination. Redirects are treated as delivery failures. |
| `ROBO_WATCH_WEBHOOK_SECRET` | Unset | Shared signing secret required when a webhook URL is configured. |
| `ROBO_WATCH_TELEGRAM_TOKEN` | Unset | Bot token used for outbound watchlist notifications. |
| `ROBO_WATCH_TELEGRAM_CHAT_ID` | Unset | Numeric destination ID. Start a chat with the bot or add it to the designated group first. |

Keep the API process running to monitor offers. Its worker checks for due work every 30 seconds after each batch. Slow store responses can delay notifications. Both Docker Compose configurations put the database under `/data` on a named volume so it persists across container replacements.

Set the delivery key and both variables for at least one channel on the API server. For Compose, export the variables before starting the API container. The worker queues new alerts only and retries unsuccessful attempts up to five times per channel with exponential backoff. A timeout or crash after remote acceptance can cause a retry. Webhook receivers can deduplicate by event ID. Telegram messages may repeat in that case.


---

## 🚚 Free Shipping Thresholds & Overrides

Shipping costs and free shipping threshold limits can be configured per store.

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

## 🔑 AI Agent BYOK Config File

The `robo-agent` CLI tool persists configured API keys locally at:
- **macOS / Linux**: `~/.config/robo-market-agent/config.json`
- **Windows**: `%APPDATA%\robo-market-agent\config.json`

Example `config.json`:

```json
{
  "default_provider": "deepseek",
  "providers": {
    "openai": {
      "api_key": "sk-proj-..."
    },
    "deepseek": {
      "api_key": "sk-..."
    },
    "groq": {
      "api_key": "gsk_..."
    }
  }
}
```

Manage stored credentials using CLI commands:

```bash
robo-agent config set --provider deepseek --api-key "sk-..." --default
robo-agent config show
robo-agent config clear
```
