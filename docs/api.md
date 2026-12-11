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

Fetch the default rules from `GET /api/v1/optimize/shipping`. Override keys use lowercase store IDs. Shipping is charged once per store, and the order qualifies for free shipping when that store's merchandise subtotal reaches its threshold.

The response includes `total_cost` in TRY, a recommended strategy, and typed `details` with the selected offers, store subtotals and shipping fees. Line prices include quantities. A product with `stock_quantity: null` has no reported inventory count, so a plan using it needs confirmation from the store. When no complete plan is found, `total_cost` and `recommended` are null. `details.unassigned_line_indices` identifies the remaining lines using zero-based input positions. Assignment and cost optimization are heuristic.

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
