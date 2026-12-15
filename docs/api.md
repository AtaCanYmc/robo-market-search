# REST API

Install `robo-market-search[api]` and start `robo-api`. Agent calls additionally need `[agent]` or `[all]`. The default origin is `http://localhost:8000`; routes below use the default `API_V1_PREFIX=/api/v1`.

- Swagger: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- Schema: `http://localhost:8000/openapi.json`

## Route overview

OpenAPI'den üretilen [TypeScript/JavaScript SDK](../sdks/typescript/README.md), standart `/api/v1` yollarını ve kök `/health` işlemini kapsar. Şemadaki hata yanıtları, API'nin `ErrorResponse` zarfıyla eşleşir; BOM akışı `text/event-stream` olarak tanımlıdır. Çevrimdışı schema snapshot'ı `scripts/export_openapi.py` ile üretilir.

| Method | Path | Purpose |
| :--- | :--- | :--- |
| GET | `/health`, `/api/v1/health` | Process health and installed package version |
| POST | `/api/v1/search` | Unified search |
| POST | `/api/v1/search/batch` | Up to 20 queries |
| GET | `/api/v1/providers/` | Built-in store metadata |
| GET | `/api/v1/providers/health` | Process-local store telemetry |
| POST | `/api/v1/providers/{provider}` | Search a lowercase store ID |
| GET | `/api/v1/optimize/shipping` | Default shipping rules |
| POST | `/api/v1/optimize` | Quantity-aware purchase plan |
| POST | `/api/v1/agent/analyze`, `/api/v1/agent/bom` | JSON agent analysis or BOM |
| POST | `/api/v1/agent/bom/stream` | SSE BOM generation |
| POST | `/api/v1/agent/search`, `/api/v1/agent/optimize` | Search and cart adapters |
| POST | `/api/v1/alternatives` | Limited datasheet-backed alternatives catalog |
| Various | `/api/v1/watchlist/*` | Saved offers and notifications |

## BYOK headers

BYOK configures the LLM provider for a request; it is not access authentication for the entire REST API.

| Header | Role |
| :--- | :--- |
| `X-Provider` | Provider selector |
| `X-OpenAI-API-Key`, `Authorization: Bearer …`, `X-API-Key` | Key sources in descending header precedence |
| `X-Gemini-API-Key`, `X-Anthropic-API-Key` | Provider-specific key fallbacks |
| `X-OpenAI-Base-URL`, `X-Base-URL` | Endpoint override subject to server URL validation |
| `X-OpenAI-Model` | Model override |

Top-level payload options override their header equivalents. Provider defaults come from server settings. JSON analysis/BOM calls reject custom endpoints unless they match `OPENAI_BASE_URL` or `ROBO_AGENT_BASE_URL`; standard OpenAI and DeepSeek origins remain accepted. Mock calls make no provider request. An Ollama key is never interpreted as a host. Custom request URLs must match server-configured endpoints; see [streaming](#stream-a-bom) and [configuration](configuration.md).

## Health and search

`GET /health` returns `status: "ok"` and `version`. It does not test all stores or return scraper counts. Use provider health for recent marketplace outcomes.

```bash
curl http://localhost:8000/health
curl -X POST http://localhost:8000/api/v1/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"ESP32","limit":3,"use_cache":false,"expand_synonyms":false}'
```

Search accepts JSON, not `GET /search?q=...`. `query` is required, `limit` is optional and bounded to 1–100, and `sort_by_price`, `use_cache` and `expand_synonyms` default to true. The response has `success`, `query`, `count` and `products`. Product fields include `title`, `price`, `formatted_price`, `url`, `image_url`, `store`, `in_stock` and `sku`. The Python SDK uses `name` rather than `title`. Search products also include `stock_status`, `stock_confirmed` and `stock_quantity`. Status is `in_stock`, `out_of_stock`, `preorder` or `unknown`; only confirmed available offers can enter cart plans. Unknown availability is distinct from a zero stock count.

```bash
curl -X POST http://localhost:8000/api/v1/search/batch \
  -H 'Content-Type: application/json' \
  -d '{"queries":["ESP32","DHT22"],"limit":3}'
```

Batch responses map each query to a list of products in `results`; `count` counts query keys. Limits are per store, not a promise of an exact result count. [Executable Bruno requests](../bruno/README.md)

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

The response includes `total_cost` in TRY, a recommended strategy, and typed `details` with the selected offers, store subtotals and shipping fees. Line prices include quantities. A product with `stock_quantity: null` has no reported inventory count, so a plan using it needs confirmation from the store. When no complete plan is found, `total_cost` and `recommended` are null. `details.unassigned_line_indices` identifies the remaining lines using zero-based input positions. The exact solver reports its proof status and search bound as described below.

The web client produces the [store-grouped CSV](bom-workflow.md#optimize-edilen-sepeti-csv-indirme) using the recommended plan in the JSON response. It keeps the original BOM part name locally for substitutions. The web app also applies the [local inventory](bom-workflow.md#envanterdeki-parçaları-sepetten-düşme) before issuing this request, so API indices refer to the purchase lines it sends. The browser maps those indices back to original BOM rows for display and CSV export.

String items and an optional `quantities` map remain supported. A legacy map quantity applies to each occurrence of the matching string. `POST /api/v1/agent/optimize` uses the same cart calculation and response.

---

### 4. `POST /api/v1/agent/analyze`
Execute the AI Hardware Agent pipeline using direct OpenAI format or compatible endpoints.

- **Headers** (Optional):
  - `Authorization: Bearer <api_key>`
  - `X-OpenAI-API-Key: <api_key>`
  - `X-OpenAI-Base-URL: https://api.openai.com/v1` (must pass the server endpoint allowlist)
  - `X-OpenAI-Model: gpt-4o`
  - `X-Provider: openai`

- **Request Body**:
```json
{
  "prompt": "WiFi connected plant watering system",
  "project_type": "IoT / Akıllı Ev",
  "provider": "openai",
    "model_name": "gpt-4o",
  "temperature": 0.2
}
```

## Credential handling and failures

REST BYOK credentials stay in request-local provider and logging contexts. Standard log records mask known request credentials, including SDK log messages. Validation details contain error locations and types without raw `input` or exception context. JSON and SSE execution failures return generic messages rather than upstream exception text. REST agent searches disable disk caching of generated queries. The explicit agent CLI credential file has separate [storage behavior](configuration.md#agent-cli-credentials).

An incomplete agent cart returns no store groups and names the missing components; it does not suggest purchasing stale fallback matches. BOM line quantities are included in stock, shipping and report totals.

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

Offer creation accepts registered lowercase provider identifiers, including explicitly enabled plugins. Unknown providers are rejected and URLs must still match the selected provider's website. Previously saved offers remain readable after a plugin is unloaded; unloading does not delete the watchlist.

| Method and path | Behavior |
| --- | --- |
| `POST /api/v1/watchlist/offers` | Save an offer with its `store`, `url`, `title`, original search `query`, and optional `target_price` in TRY. Repeated saves of the same store URL return its existing ID. |
| `GET /api/v1/watchlist/offers` | List up to 50 saved offers with their latest known price and stock state. |
| `PATCH /api/v1/watchlist/offers/{id}` | Set `target_price`, or set it to `null` to disable price notifications. |
| `GET /api/v1/watchlist/offers/{id}/history` | Return the latest 100 changes, newest first. Timestamps are Unix seconds. A null price or stock value means the store did not confirm it in that observation. |
| `GET /api/v1/watchlist/canonical-offers` | Return tracked offers in the canonical `Offer` contract (`store_id`, `product_url`, `currency`, `stock_status`, `confidence`) shared with `bomTR`. |
| `GET /api/v1/watchlist/offers/{id}/observations` | Return timestamped `PriceObservation` records including `currency`, `stock_status`, `source`, `match_type`, and `confidence`. |
| `POST /api/v1/watchlist/offers/{id}/observations` | Record an external observation (for example from `bomTR` with `source="bom_tr"`) into the shared observation log. |
| `GET /api/v1/providers/reliability` | Return deterministic 0–100 supplier reliability scores derived from persistent provider health telemetry. |
| `POST /api/v1/bom/diff` | Compare two BOM revisions (order-independent, EDA reference-aware) with field-level changes and cost delta. |
| `POST /api/v1/analytics/procurement` | Generate a procurement cost, shipping-share, and stock-risk report from a cart optimization run. |
| `POST /api/v1/datasheets/match` | Extract verified datasheet facts and match candidate store offers via the Component Matching Engine. |
| `POST /api/v1/analytics/forecast` | Project price trend, volatility, and stockout probability from supplied historical observations. |
| `GET /api/v1/watchlist/offers/{id}/forecast` | Project price trend and stockout probability directly from persisted watchlist observations. |
| `POST/GET /api/v1/workspaces` | Create and list multi-user workspaces, manage members, mint/revoke SHA-256 hashed `X-Workspace-Key` API keys, query `/usage`, and sync/backup/restore `/bom-projects`, `/inventory`, `/deliveries`, `/backup`, `/restore` (SQLite or PostgreSQL). |
| `GET /api/v1/alternatives/catalog` | List all registered datasheet-backed component families and MPNs in the extensible `ComponentCatalog`. |
| `POST /api/v1/analytics/parse-query` | Parse a natural-language component query (e.g. `10kΩ resistor 0603 1% 5V`) into parametric `SearchFilters`. |
| `POST /api/v1/analytics/anomalies` | Detect abnormal price spikes or drops against the observed median. |
| `POST /api/v1/bom/export/xlsx` & `POST /api/v1/bom/import/xlsx` | Export and import BOM lines as OOXML Excel (`.xlsx`) workbooks. |
| `DELETE /api/v1/watchlist/offers/{id}` | Remove the offer and its associated history and notifications. |
| `GET /api/v1/watchlist/notifications` | Return the latest 100 in-app notifications, newest first. |
| `POST /api/v1/watchlist/notifications/{id}/read` | Mark a notification as read. |

The API searches the saved store again and matches the original offer URL. The first successful observation establishes a baseline. A price alert requires a new price at or below the target and a previous price above it. A restock alert requires a confirmed transition from unavailable to available. Missing results and unknown values do not trigger alerts. [Watchlist configuration](configuration.md#saved-offers-and-notifications)

When the operator enables delivery for a watchlist, the same event is queued for each configured channel. Webhook requests send JSON containing `notification_id`, `offer_id`, `title`, `url`, `kind`, `price` and `observed_at`. Verify `X-Watch-Signature: sha256=<hex>` using HMAC-SHA256 of the raw body and the shared secret. Deduplicate delivery retries using the stable `Idempotency-Key` for that API instance. [Channel configuration](configuration.md#saved-offers-and-notifications)

## Component alternatives

`POST /api/v1/alternatives` compares a catalog part using its manufacturer part number (MPN) and package suffix. It also accepts a listing title containing one unambiguous supported MPN.

```json
{
  "identifier": "SN74HC595D",
  "supply_v": 3.3,
  "required_quantity": 2
}
```

Omit `supply_v` to require candidates to cover the reference’s full recommended supply range. `required_quantity` defaults to 1. The response contains `reference`, an array of `candidates` with their datasheet URLs and normalized pin functions, and `uncertainties` covering design checks that depend on the actual circuit. The built-in extensible `ComponentCatalog` includes verified 74HC595, 74HC14, 74HC00, 74HC04, 74HC08, 74HC32, LM358, AMS1117/LM1117/LD1117, and NE555 families and can be extended via `ROBO_COMPONENT_CATALOG_PATH` (`GET /api/v1/alternatives/catalog`).

| Status | Meaning |
| --- | --- |
| `matched` | Technical candidates satisfy the package, pinout, logic family, and supply constraints. |
| `unknown_part` | No supported order code could be resolved. |
| `ambiguous_part` | The supplied text contains conflicting part or package information. |
| `voltage_outside_reference` | The requested voltage falls outside the reference’s recommended range. |
| `no_match` | The reference is known and no catalog candidate satisfies the requested constraints. |

Candidate `stock_status` is `in_stock` when a fresh store search finds an exact order-code match with reported stock and sufficient quantity, `unverified` when the search cannot confirm it, or `lookup_failed` when the lookup raises an error. For a one-unit request, a store-reported in-stock flag can be used when the exact count is unavailable. Compare electrical thresholds, load, timing, temperature, and the PCB pad layout before substituting.

## Technical search filters

`POST /api/v1/search` accepts optional `filters`, applied after retrieval and before service caching:

```json
{"query":"10 kOhm resistor","filters":{"package":"0603","in_stock":true,"specifications":{"resistance_ohm":{"minimum":9900,"maximum":10100}}}}
```

Other filters are `mpn`, `mpn_mode` (`exact` default, or `fuzzy`) and `currency`. Range names use [SDK SI units](sdk.md#components-offers-and-technical-filters); unknown values fail requested ranges. Responses include `currency`, `mpn`, `manufacturer`, `package`, `footprint`, `specifications`, `component`, `minimum_order_quantity` and `order_multiple`. A raw price is denominated in `currency`; sorting groups currencies rather than comparing unconverted amounts.

## Bounded exact cart contract

Both optimization routes accept optional lines and a TRY budget:

```json
{
  "items":[{"query":"ESP32","quantity":2},{"query":"OLED","quantity":1,"optional":true}],
  "budget":1000,
  "max_nodes":100000,
  "exchange_rates":{"USD":"35.00","EUR":"38.00"},
  "exchange_rate_date":"2026-12-11"
}
```

These example rates are invented. Omit both rate fields for TRY-only planning, or provide an explicit dated snapshot; they must be supplied together. Rate values must be finite and positive, with uppercase codes. SDK callers can explicitly obtain a [TCMB snapshot](sdk.md#budget-moq-and-exchange-rates). The API does not fetch rates during cart requests. Conversion provenance is retained in each selected product. A supplied snapshot missing a retrieved offer currency returns HTTP 422.

`details.optimization_status` is `optimal`, `feasible`, `infeasible` or `limit_reached`. Only `optimal` proves the best objective over retrieved offers. The objective fills every required line, maximizes optional line count, then minimizes merchandise plus shipping. `details.omitted_optional_line_indices` identifies skipped optional inputs; `unassigned_line_indices` refers to required inputs. `explored_nodes` counts the global solver's visited nodes. Default `max_nodes` is 100,000; REST accepts 1–1,000,000. MOQ and pack multiples apply across duplicate references to one store URL. Requested quantities are never rounded up. A proof does not cover products outside the retrieval limit or later checkout changes.

## Deterministic engineering endpoints

These endpoints require neither an LLM key nor marketplace traffic.

| Method and path | Input | Output |
| --- | --- | --- |
| `POST /api/v1/compatibility/check` | `parts` with `ref`, exact `mpn`, actual `supply_v`, optional `levels`; explicit `connections` | `status`, rule findings with codes and source links, `checked_connections` |
| `POST /api/v1/datasheets/extract` | exact catalog `mpn`, matching manufacturer `source_url`, extracted `text` | Parsed supply/pin facts, application references, line evidence, content hash and missing/conflicting fields |

```json
{
  "parts":[{"ref":"U1","mpn":"SN74HC00D","supply_v":12},{"ref":"U2","mpn":"74HC00D","supply_v":5}],
  "connections":[{"source":"U1","source_pin":3,"target":"U2","target_pin":1,"current_ma":1}]
}
```

The circuit example returns `incompatible` for U1's supply. Missing guaranteed limits yield warnings and an `unknown` result, not a pass. `levels` uses the [SDK voltage/current fields](sdk.md#deterministic-circuit-checks), with `at_supply_v` required. Input references must be unique and connections must resolve to them. The limits are 100 parts and 500 connections. Invalid shapes, nonfinite values, reversed bounds and unknown node references return HTTP 422; unknown catalog parts are valid input producing `unknown`.

The text extractor accepts at most 200,000 characters and checks recognized table rows against the reviewed catalog. Status is `complete`, `partial` or `conflict`. Each evidence entry carries `field`, `line`, `text`; applications carry `title`, `line`. `source_url` is never requested by the server. For PDF bytes and images, use the document endpoints below. [Extractor scope and runnable example](sdk.md#datasheet-text-extraction)

A circuit endpoint result applies only to the supplied DC connections and stated limits. The REST agent JSON/SSE routes do not accept a netlist in this slice; SDK callers pass `circuit=` to `RoboMarketAgent.run`. LLM-only compatibility output has `deterministic: null`.

## PDF and image document endpoints

Install `[api,documents]` and local Tesseract for OCR. Binary requests contain `content_base64`, the plain base64 encoding of file bytes, with no data-URL prefix. Decoded content is limited to 8 MiB. These routes accept neither server paths nor input download URLs.

| Endpoint | Additional request fields | Result |
| --- | --- | --- |
| `POST /api/v1/datasheets/extract/pdf` | `mpn`, matching `source_url`, optional `pages` and `ocr` (`auto`, `always`, `never`) | PDF document/page metadata, optional parsed facts, page/line evidence and review flag |
| `POST /api/v1/documents/ocr` | None; input is PNG/JPEG | Text, token rectangles/confidence and `review_required: true` |
| `POST /api/v1/schematics/extract` | `media_type` (`image/png`, `image/jpeg`, `application/pdf`), `page` for PDF, optional `anchors`, `symbol_masks`, `use_ocr` | Reviewable nets, supporting segments and pins, unresolved pins and warnings |
| `POST /api/v1/schematics/review` | Previous `extraction`, explicit `parts`, explicit zero-based `accepted_nets` | A typed circuit plus its independent DC rule report |

An anchor is `{"ref":"U1","pin":3,"x":80,"y":200}`. A symbol mask is `{"left":250,"top":150,"width":140,"height":100}`. Use original image pixel coordinates; PDF extraction uses the returned page dimensions at 144 DPI. Without usable tag labels, supply anchors explicitly. The review call accepts signal nets with exactly one known driver; it never infers operating voltages, electrical guarantees or load currents.

Validation/resource errors return HTTP 422. Missing document dependencies, missing Tesseract or occupied worker slots return HTTP 503. Worker diagnostics and local temporary paths are not returned. PDF/OCR/page and geometric limits are defined in the [SDK contract](sdk.md#pdf-ocr-and-schematic-images). OCR and image proposals require human review before circuit import; a successful extraction response is not an electrical compatibility result.

<!-- explanatory-diagram:start -->

## Explanatory diagram

REST names products with title; SDK uses name. BYOK applies to agent routes; watchlist requests use X-Watch-Key.

![REST search request](diagrams/api.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["HTTP client<br/>POST /api/v1/search"]
    N1["SearchRequest<br/>query / limit / use_cache"]
    N0 -->|"VALIDATE"| N1
    N2["APISearchService<br/>search service + SDK"]
    N1 -->|"DELEGATE"| N2
    N3["SearchResponse<br/>success / query / count / products"]
    N2 -->|"SERIALIZE"| N3
```

</details>

[Standalone HTML diagram](diagrams/api.html)
<!-- explanatory-diagram:end -->
