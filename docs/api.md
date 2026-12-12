# REST API Reference Guide (`robo_market_api`)

The `robo_market_api` module provides a production FastAPI REST API layer.

---

## 🚀 Server Launch

```bash
# Launch via CLI command
robo-api

# Or directly via Uvicorn
uvicorn robo_market_api.app.main:app --host 0.0.0.0 --port 8000 --reload
```

- **Interactive Swagger Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc API Documentation**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

---

## 🔑 Bring Your Own API Key (BYOK) Headers

The API supports passing LLM API keys via HTTP Headers or request payloads:

| Header Name | Description | Example |
| :--- | :--- | :--- |
| `X-API-Key` | Generic LLM API Key | `sk-...` / `gsk_...` |
| `X-Provider` | Target LLM Provider | `openai`, `gemini`, `anthropic`, `deepseek`, `groq`, `ollama`, `mock` |
| `X-OpenAI-API-Key` | OpenAI Specific Key | `sk-proj-...` |
| `X-Gemini-API-Key` | Google Gemini Specific Key | `AIzaSy...` |
| `X-Anthropic-API-Key` | Anthropic Claude Key | `sk-ant-api...` |

---

## 📡 Endpoints Summary

### 1. `GET /health`
Returns system health status, active scrapers count, and version.

**Response `200 OK`**:
```json
{
  "status": "healthy",
  "version": "1.10.0",
  "active_scrapers": ["Robolink", "Robotistan", "Robo90", "Direncnet", "Ozdisan", "Motorobit"]
}
```

---

### 2. `GET /api/v1/search`
Perform concurrent search across e-commerce stores.

- **Query Parameters**:
  - `q` (`string`, required): Search keyword (e.g. `ESP32`).
  - `limit` (`integer`, optional, default `10`): Limit per store.
  - `sort` (`boolean`, optional, default `true`): Sort by price ascending.

**Response `200 OK`**:
```json
{
  "query": "ESP32",
  "total_results": 12,
  "results": [
    {
      "name": "ESP32 WROOM-32D DEVKIT V4",
      "price": 223.70,
      "currency": "TL",
      "store": "Robotistan",
      "url": "https://www.robotistan.com/esp32-wroom32d-devkitv4",
      "image_url": "https://cdn.robotistan.com/...",
      "in_stock": true
    }
  ]
}
```

---

### 3. `POST /api/v1/optimize`

Build a cart for 1–50 lines. Each line has a query and a positive integer quantity. Repeated queries remain separate lines, and lines using the same store offer share its reported inventory. Each line is assigned to one offer. The API searches stores again for each calculation.

```json
{
  "items": [
    {"query": "ESP32-WROOM", "quantity": 2},
    {"query": "ESP32-WROOM", "quantity": 1},
    {"query": "5V Relay Module", "quantity": 4}
  ],
  "shipping_overrides": {
    "robotistan": {"flat_rate": 35.00, "free_shipping_min": 1500.00}
  }
}
```

The [web BOM importer](bom-workflow.md#sepete-csv-veya-kicad-bom-aktarma) parses files in the browser and sends the mapped rows using this request schema.

To reoptimize after selecting a component alternative, change only the affected line’s `query` to the candidate’s catalog MPN and keep its original `quantity`. Set `exact_mpn` to `true` on that line. The API accepts its supported order code or documented alias and considers only currently verified matching offers across the stores. If stock becomes insufficient, the line is reported as unassigned. Ordinary cart lines keep their existing search behavior.

```json
{"items": [{"query": "CD74HC595M", "quantity": 2, "exact_mpn": true}, {"query": "SN74HC595D", "quantity": 3}]}
```

Fetch the default rules from `GET /api/v1/optimize/shipping`. Override keys use lowercase store IDs. Shipping is charged once per store, and the order qualifies for free shipping when that store's merchandise subtotal reaches its threshold.

The response includes `total_cost` in TRY, a recommended strategy, and typed `details` with the selected offers, store subtotals and shipping fees. Line prices include quantities. A product with `stock_quantity: null` has no reported inventory count, so a plan using it needs confirmation from the store. When no complete plan is found, `total_cost` and `recommended` are null. `details.unassigned_line_indices` identifies the remaining lines using zero-based input positions. Assignment and cost optimization are heuristic.

The web client produces the [store-grouped CSV](bom-workflow.md#optimize-edilen-sepeti-csv-indirme) using the recommended plan in the JSON response. It keeps the original BOM part name locally for substitutions. The web app also applies the [local inventory](bom-workflow.md#envanterdeki-parçaları-sepetten-düşme) before issuing this request, so API indices refer to the purchase lines it sends. The browser maps those indices back to original BOM rows for display and CSV export.

String items and an optional `quantities` map remain supported. A legacy map quantity applies to each occurrence of the matching string. `POST /api/v1/agent/optimize` uses the same cart calculation and response.

---

### 4. `POST /api/v1/agent/analyze`
Execute the AI Hardware Agent pipeline using direct OpenAI format or compatible endpoints.

- **Headers** (Optional):
  - `Authorization: Bearer <api_key>`
  - `X-OpenAI-API-Key: <api_key>`
  - `X-OpenAI-Base-URL: https://api.openai.com/v1` (or custom endpoint e.g., OpenRouter, Ollama, DeepSeek)
  - `X-OpenAI-Model: gpt-4o`
  - `X-Provider: openai`

- **Request Body**:
```json
{
  "prompt": "WiFi connected plant watering system",
  "project_type": "IoT / Akıllı Ev",
  "provider": "openai",
  "base_url": "https://api.openai.com/v1",
  "model_name": "gpt-4o",
  "api_key": "sk-proj-...",
  "temperature": 0.2
}
```

## Agent worker behavior

`POST /api/v1/agent/analyze` and `POST /api/v1/agent/bom` return the existing JSON response when the pipeline completes. Provider setup and pipeline execution run in worker threads so other API requests can proceed. Each API process accepts up to four concurrent JSON agent executions. Additional calls wait for an available slot. The SSE endpoint below streams separately.

## Stream a BOM

`POST /api/v1/agent/bom/stream` accepts the BOM request body and BYOK headers. Connect with a streaming POST client such as `fetch` or `curl -N`.

```sh
curl -N http://localhost:8000/api/v1/agent/bom/stream \
  -H 'Content-Type: application/json' \
  -d '{"prompt":"ESP32 irrigation controller","provider":"mock","budget":750}'
```

The response is `text/event-stream`. Each `data:` line contains JSON.

| Event | Data |
| --- | --- |
| `step` | `step` is `requirements`, `bom` or `compatibility`. `status` is `started` or `completed`. |
| `token` | `step` and `text` hold an incremental fragment of the provider’s structured output. Fragments can split a JSON value. The mock provider emits progress and a result. |
| `result` | The validated `bom` and `compatibility`, plus `provider`, `budget` and `byok_active`. |
| `error` | A terminal `code` and `message` if generation fails after streaming starts. |

OpenAI, Anthropic, Gemini, Groq and Ollama send incremental deltas. The stream ends after `result` or `error`. Marketplace search and cart optimization remain separate from streamed BOM generation. Custom request URLs must match a server-configured `OPENAI_BASE_URL` or `ROBO_AGENT_BASE_URL`. Configure a local or remote Ollama host through `ROBO_AGENT_BASE_URL`.

## Provider health

`GET /api/v1/providers/health` returns a live snapshot for each integrated store. It reads recent search telemetry without making any marketplace requests. [Metrics and dashboard](provider-health.md)

## Saved offers and notifications

Every watchlist request uses `X-Watch-Key` with a client-generated random UUID. Reuse the same key on later requests to access the same list. The web app creates and stores its key in the browser profile.

| Method and path | Behavior |
| --- | --- |
| `POST /api/v1/watchlist/offers` | Save an offer with its `store`, `url`, `title`, original search `query`, and optional `target_price` in TRY. Repeated saves of the same store URL return its existing ID. |
| `GET /api/v1/watchlist/offers` | List up to 50 saved offers with their latest known price and stock state. |
| `PATCH /api/v1/watchlist/offers/{id}` | Set `target_price`, or set it to `null` to disable price notifications. |
| `GET /api/v1/watchlist/offers/{id}/history` | Return the latest 100 changes, newest first. Timestamps are Unix seconds. A null price or stock value means the store did not confirm it in that observation. |
| `DELETE /api/v1/watchlist/offers/{id}` | Remove the offer and its associated history and notifications. |
| `GET /api/v1/watchlist/notifications` | Return the latest 100 in-app notifications, newest first. |
| `POST /api/v1/watchlist/notifications/{id}/read` | Mark a notification as read. |

The API searches the saved store again and matches the original offer URL. The first successful observation establishes a baseline. A price alert requires a new price at or below the target and a previous price above it. A restock alert requires a confirmed transition from unavailable to available. Missing results and unknown values do not trigger alerts. [Watchlist configuration](configuration.md#saved-offers-and-notifications)

When the operator enables delivery for a watchlist, the same event is queued for each configured channel. Webhook requests send JSON containing `notification_id`, `offer_id`, `title`, `url`, `kind`, `price` and `observed_at`. Verify `X-Watch-Signature: sha256=<hex>` using HMAC-SHA256 of the raw body and the shared secret. Deduplicate delivery retries using the stable `Idempotency-Key` for that API instance. [Channel configuration](configuration.md#saved-offers-and-notifications)

External delivery uses the same watchlist events. Webhook JSON includes `notification_id`, `offer_id`, `title`, `url`, `kind`, `price` and `observed_at`. Verify `X-Watch-Signature` by computing HMAC-SHA256 over the raw body with the shared secret. The header is formatted as `sha256=<hex>`. Use the stable `Idempotency-Key` to deduplicate retries from the same API instance.


## Component alternatives

`POST /api/v1/alternatives` compares a catalog part using its manufacturer part number (MPN) and package suffix. It also accepts a listing title containing one unambiguous supported MPN.

```json
{
  "identifier": "SN74HC595D",
  "supply_v": 3.3,
  "required_quantity": 2
}
```

Omit `supply_v` to require candidates to cover the reference’s full recommended supply range. `required_quantity` defaults to 1. The response contains `reference`, an array of `candidates` with their datasheet URLs and normalized pin functions, and `uncertainties` covering design checks that depend on the actual circuit. The catalog includes selected 74HC595 and 74HC14 order codes.

| Status | Meaning |
| --- | --- |
| `matched` | Technical candidates satisfy the package, pinout, logic family, and supply constraints. |
| `unknown_part` | No supported order code could be resolved. |
| `ambiguous_part` | The supplied text contains conflicting part or package information. |
| `voltage_outside_reference` | The requested voltage falls outside the reference’s recommended range. |
| `no_match` | The reference is known and no catalog candidate satisfies the requested constraints. |

Candidate `stock_status` is `in_stock` when a fresh store search finds an exact order-code match with reported stock and sufficient quantity, `unverified` when the search cannot confirm it, or `lookup_failed` when the lookup raises an error. For a one-unit request, a store-reported in-stock flag can be used when the exact count is unavailable. Compare electrical thresholds, load, timing, temperature, and the PCB pad layout before substituting.
