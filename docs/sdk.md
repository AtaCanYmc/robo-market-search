# Python SDK

TypeScript/JavaScript HTTP istemcisi için [TypeScript SDK rehberine](../sdks/typescript/README.md) bakın. OpenAPI'den üretilen bu paket REST API kullanır; aşağıdaki Python scraping SDK'sından ayrı dağıtılır.

Install the core with `pip install robo-market-search`. `Client` is an alias for `UnifiedSearchClient`; neither requires an LLM or a web framework.

## Search

```python
from robo_market_search import Client, search, search_multiple, search_provider

client = Client(use_cache=False)
products = client.search("ESP32", limit_per_store=3)
for product in products:
    print(product.store, product.name, product.price, product.currency)

one_store = search_provider("robotistan", "ESP32", limit=3)
all_stores = search("ESP32", limit=3, use_cache=False)
by_query = search_multiple(["ESP32", "DHT22"], limit=3, use_cache=False)
```

`search_multiple` iterates queries sequentially; each query searches stores concurrently. Repeated query strings share a dictionary key. `SearchService.search_concurrent` is also currently sequential across queries.

## External store plugins

`discover_store_plugins()` reads installed `robo_market_search.stores` metadata without importing plugin modules. `load_store_plugins(["mystore"], registry=registry)` explicitly imports and atomically registers selected classes in a `StoreRegistry`; omitting the registry targets the process-wide default. These APIs and `BaseStore`, `StoreCapability`, `StorePluginInfo`, `StorePluginError` and `StoreRegistry` are exported at the package root.

Default clients read `ROBO_STORE_PLUGINS` from the process environment; private-registry clients remain isolated. Providers cannot overwrite SDK methods/state through their identifiers. Re-registering the same class is harmless; replacing a different class requires explicit `registry.register(cls, replace=True)`, which the entry-point loader never does. [Plugin protocol and working offline package](plugin-development.md)

## Hooks and partial failures

```python
from robo_market_search import Client

client = Client(use_cache=False)

@client.on_request
def request_started(store_name: str, query: str):
    print("request", store_name, query)

@client.on_error
def store_failed(store_name: str, error: Exception):
    print("failed", store_name, type(error).__name__)

@client.on_result
def search_finished(query: str, products):
    print(query, len(products))

products = client.search("Arduino Uno", limit_per_store=2)
```

`on_product` accepts a callback taking one `Product`. Unified searches aggregate store errors and can return partial or empty results instead of raising a per-store exception to the caller. Raised store errors reach `on_error`; swallowed parser failures are classified in provider-health telemetry. The exception hierarchy is described in [architecture](architecture.md#exception-hierarchy).

## Cart quantities and shipping

```python
from robo_market_search import Client, ShippingInfo

client = Client(use_cache=False)
cart = client.cart_search(
    ["ESP32", "ESP32", "DHT22"],
    quantities=[2, 1, 1],
    limit_per_store=5,
    shipping_overrides={"Robotistan": ShippingInfo(flat_rate=50, free_shipping_min=1000)},
    use_cache=False,
)
label, total = cart.best_overall()
if label:
    print(label, total)
else:
    print("No complete purchase plan", cart.unassigned_line_indices)
```

Quantities must be positive integers with one value per line. Duplicate lines remain separate but share known offer inventory. SDK shipping override keys use display names such as `Robotistan`; REST uses lowercase IDs. A missing complete plan yields an empty label and infinite total. Branch-and-bound proves an optimum over retrieved offers only when `optimization_status == "optimal"`. `feasible` means a valid plan was found before the node limit; `limit_reached` means no plan was found before that limit; `infeasible` means no valid plan exists among the retrieved candidates. Unknown inventory and later checkout changes remain outside that proof.

## Product fields

| Field | Type | Meaning |
| :--- | :--- | :--- |
| `name`, `url`, `store`, `currency` | `str` | Required identity and display fields |
| `price` | `float` | Required numeric price |
| `image_url` | `str` | Defaults to an empty string |
| `in_stock` | `bool` | Defaults to `True`; interpret alongside confirmation |
| `stock_quantity` | `Optional[int]` | Exact reported count or `None` |
| `stock_confirmed` | `bool` | Whether availability was confirmed; normalized from the explicit status when present |
| `stock_status` | `Optional[StockStatus]` input | Normalized on construction to `in_stock`, `out_of_stock`, `preorder` or `unknown` |

Only confirmed `in_stock` offers enter a cart. A preorder remains unavailable for immediate purchasing even when a provider also reports a positive quantity. Missing provider stock evidence becomes `unknown`, with `in_stock=False`. Explicit legacy `Product` constructors keep their boolean defaults; built-in parsers supply confirmation metadata.

REST search products use `title` in place of SDK `name`. [REST API](api.md)

## Service and agent

```python
from robo_market_service import SearchService, ServiceSearchRequest

service = SearchService(use_cache=False)
result = service.search_single(ServiceSearchRequest(query="solenoid valve", expand_synonyms=True))
print(result.total_found, result.expanded_queries)
```

`SearchService` adds synonym expansion, deduplication and ranking. Its cache is SQLite. The agent additionally requires `[agent]`; `RoboMarketAgent()` defaults to a mock LLM, while full execution can still search stores. See the [service](../src/robo_market_service/README.md) and [agent](../src/robo_market_agent/README.md) package guides.

## Components, offers and technical filters

`Product` remains the compatible listing model. Its optional `component: CanonicalComponent` contains MPN, manufacturer, package, footprint and SI specifications; `product.to_offer()` separates vendor price, currency, URL, stock and order constraints. Missing identity remains `None`. An identity hash groups the supplied normalized attributes; it is not an electrical interchangeability certificate. Supplier-local `sku` is kept separate from `mpn`.

```python
from robo_market_search import Client, SearchFilters, ValueRange

products = Client(use_cache=False).search(
    "10 kOhm resistor", filters=SearchFilters(
        package="0603",
        specifications={"resistance_ohm": ValueRange(minimum=9900, maximum=10100)},
        in_stock=True,
    ),
)
```

The same `filters` argument is accepted by `search_async` and `ServiceSearchRequest`. Supported SI fields are `resistance_ohm`, `capacitance_f`, `voltage_v`, `current_a`, `tolerance_percent`. Explicit title units such as `4.7 kOhm`, `100 nF`, `50 V` and resistor notation `4k7` are normalized. Conflicting or missing values are not guessed and fail a requested range. Package parsing covers numbered DIP/PDIP, SOIC, SOP, TSSOP, SSOP, QFN, SOT and common four-digit SMD sizes. SOP and SOIC stay distinct.

`SearchFilters(mpn="LM358N")` requires an exact code token in the title or explicit MPN metadata. `mpn_mode="fuzzy"` additionally admits codes of at least five characters with similarity ≥0.85 and length difference ≤2. Exact matches appear first. Fuzzy results are search suggestions and do not enter the verified-alternative catalog automatically.

## Budget, MOQ and exchange rates

```python
from robo_market_search import Client, fetch_tcmb

rates = fetch_tcmb()  # Explicit network request; failure propagates.
cart = Client(use_cache=False).cart_search(
    ["ESP32", "OLED"], quantities=[1, 1], optional_lines=[False, True],
    budget=1000, exchange_rates=rates, max_nodes=100_000, use_cache=False,
)
print(cart.optimization_status, cart.explored_nodes, cart.omitted_optional_line_indices)
```

Every required line must be filled. Within the TRY budget, the solver first maximizes the number of optional lines, then minimizes delivered cost. Each input line uses one supplier offer; it is not split across offers. MOQ (`minimum_order_quantity`) and `order_multiple` apply to aggregate units of the same store URL across repeated lines. The solver never silently increases requested quantities. At most 50 lines are accepted; the global solve defaults to 100,000 visited nodes. Single-store comparison calculations have their own bounded searches.

`ExchangeRates(as_of, try_per_unit, source)` accepts explicit positive Decimal rates. `fetch_tcmb()` reads [TCMB's daily XML bulletin](https://www.tcmb.gov.tr/kurlar/today.xml), using `ForexSelling / Unit`, and rejects snapshots older than seven days or dated in the future. Core never fetches rates implicitly. Converted offers retain `original_price`, `original_currency`, `exchange_rate` and `exchange_rate_date`; TRY unit prices round half-up to kuruş before quantity multiplication. Missing rates fail the conversion. Without a snapshot, foreign-currency offers remain searchable but are excluded from TRY carts.

## Agent planning checkpoints

`RoboMarketAgent.run(description, checkpoint_path=Path("project.checkpoint.json"))` creates an opt-in local planning checkpoint. Use the same arguments with `resume=True` after interruption. Completed requirements, BOM and compatibility stages are reused; search, normalization, cart optimization and reporting run again with marketplace caches bypassed. An interrupted LLM stage restarts rather than resuming its token stream.

`CheckpointError` reports a missing, corrupt, incompatible, existing-new-run or locked checkpoint. Project text and provider/model options must match. No checkpoint is created by default. [SDK/CLI examples and storage contract](../src/robo_market_agent/README.md#kesilen-çalışmadan-devam-etme)

## Deterministic circuit checks

The AI-free `robo_market_service.circuit` module checks an explicitly supplied DC signal graph. References are project-local identifiers, and MPNs must resolve in the reviewed catalog.

```python
from robo_market_service.circuit import CircuitPart, CircuitSpec, SignalConnection, evaluate_circuit

circuit = CircuitSpec(
    parts=[CircuitPart("U1", "SN74HC00D", supply_v=12), CircuitPart("U2", "74HC00D", supply_v=5)],
    connections=[SignalConnection("U1", 3, "U2", 1)],
)
report = evaluate_circuit(circuit)
print(report.status)  # incompatible: U1 supply is outside the reviewed range
```

`LogicLevels` describes caller-supplied guaranteed limits at `at_supply_v`: `vil_max_v`, `vih_min_v`, `vol_max_v`, `voh_min_v`, `input_min_v`, `input_max_v`, `output_min_v`, `output_max_v`, `max_output_ma`. Missing limits or unknown parts yield `unknown`; they never receive a passing default. These values must describe the actual load, temperature and operating point. The engine checks their consistency, not their authenticity. It does not interpolate a datasheet table or infer a threshold from a part family name.

`SignalConnection.current_ma` is an upper load bound. Fanout loads are summed per output pin. Power pins used as signal pins, invalid directions, multiple active drivers, supply violations and incompatible voltage bounds produce errors. `compatible` means the provided DC checks passed; timing, grounding, transients, thermal behavior, high-impedance enable states and PCB design are outside this model. Use at most 100 unique part references and 500 unique signal connections.

`RoboMarketAgent.run(description, circuit=circuit)` attaches a `compatibility_report.deterministic` result. A rule failure or unknown result cannot be overridden by an LLM pass. Without a supplied circuit this field is null and the existing BOM assessment remains LLM-based. Checkpoint identities include the supplied circuit so changed wiring cannot reuse an earlier assessment.

![Independent evidence and circuit paths](diagrams/engineering.svg)

<details>
<summary>Engineering flow as Mermaid</summary>

```mermaid
flowchart TD
    P[PDF / raster / text] --> E[Native text or local OCR + field extraction]
    C[Reviewed catalog] --> E
    E --> F[Hash + page / line / token evidence]
    I[Schematic image] --> W[Orthogonal wire proposals]
    W --> V[Explicit selected-net review]
    C --> V
    V --> R[DC checks + report]
```

</details>

[Standalone engineering diagram](diagrams/engineering.html)

## Datasheet text extraction

```python
from pathlib import Path
from robo_market_service.datasheets import extract_datasheet

# Offline parser example from this checkout, using synthetic test text:
text = Path("tests/fixtures/datasheets/hc00-text.txt").read_text()
facts = extract_datasheet(text, "SN74HC00D", "https://www.ti.com/lit/ds/symlink/sn74hc00.pdf")
print(facts.status, facts.min_supply_v, facts.pinout, facts.evidence)
```

The input must name an exact catalog MPN and its matching manufacturer URL. The URL is provenance metadata and is never fetched. Supply limits are read only from a recognized recommended-conditions section; absolute-maximum rows are excluded. Recognized pin-function rows and application figure/section references retain their original one-based line numbers. The response includes the UTF-8 text SHA-256, evidence and missing/conflicting fields. Returned facts are checked against the reviewed catalog and never modify it.

`complete` covers the three supported outputs: supply range, pin map and application reference. It does not certify the entire document or a usable application circuit. Unsupported layouts return `partial`; disagreement returns `conflict`. Text is limited to 200,000 characters; lines longer than 1,000 characters are skipped. PDF and image input are available through the additional document APIs below. Unreviewed parts and automatic import of conditional electrical tables remain outside this slice. A supplied URL does not authenticate the supplied text.

## PDF, OCR and schematic images

Install the optional Python tools and a local Tesseract engine. The `documents` extra is also included in `[all]`; the base SDK dependencies stay unchanged.

```sh
pip install "robo-market-search[documents]"
# macOS:
brew install tesseract
# Debian/Ubuntu:
# sudo apt-get install tesseract-ocr tesseract-ocr-eng
```

```python
from pathlib import Path
from robo_market_service.datasheets import extract_pdf_datasheet
from robo_market_service.schematics import PinAnchor, extract_schematic, circuit_from_review
from robo_market_service.circuit import CircuitPart, evaluate_circuit

# Runnable offline fixtures from this checkout:
result = extract_pdf_datasheet(
    Path("tests/fixtures/documents/native.pdf").read_bytes(),
    "SN74HC00D", "https://www.ti.com/lit/ds/symlink/sn74hc00.pdf",
)
print(result.document.source_sha256, result.page_evidence, result.review_required)

proposal = extract_schematic(
    Path("tests/fixtures/documents/wire.png").read_bytes(),
    anchors=[PinAnchor("U1", 3, 80, 200), PinAnchor("U2", 1, 560, 200)],
    use_ocr=False,
)
# Inspect the source image and proposal before explicitly accepting net index 0:
circuit = circuit_from_review(proposal, [
    CircuitPart("U1", "SN74HC00D", 5), CircuitPart("U2", "74HC00D", 5),
], accepted_nets=[0])
print(evaluate_circuit(circuit).status)  # unknown: no guaranteed logic/load limits supplied
```

### PDF and OCR contract

`read_pdf(bytes, pages=None, ocr="auto")` in `robo_market_service.documents` reads selectable text first. Auto mode OCRs a page containing fewer than 20 alphanumeric characters. Use `always` for image-heavy pages with a misleading text footer, or `never` to disable OCR. Tesseract uses the installed English model. The original PDF hash, original one-based page numbers, native/OCR/empty method, token rectangles and 0–100 confidence values are retained. Every OCR result requires review, even when its extracted fields agree with the catalog. Part-number O/0 mistakes are not silently repaired.

`extract_pdf_datasheet` maps existing text-field evidence back to page and local line numbers. Its text hash describes the joined extracted text; `document.source_sha256` describes the original PDF bytes. Unsupported text still returns the document, with null facts and a warning. Source URLs remain metadata and are not downloaded.

PDFium runs in an isolated Python subprocess because it is not thread-safe. Each subprocess has a 30-second limit. OCR subprocesses have a maximum of 20 seconds per image; a PDF OCR job has a 90-second deadline. A process admits at most two PDF jobs and two OCR jobs. Missing optional tools or occupied worker slots produce explicit errors. Normal completion and handled failures clean up temporary input files; there is no upload database.

| Bound | Contract |
| --- | --- |
| Upload | At most 8 MiB of PDF, single-frame PNG or JPEG |
| PDF size | At most 200 total pages; process up to 20 unique selected pages per call |
| Default selection | First 20 pages; omitted pages are reported and require review |
| Raster | 144 DPI for PDF rendering; at most four million pixels per page/image and 40 million rendered pixels per PDF call |
| Text/OCR | At most 200,000 combined text characters and 5,000 OCR tokens per image |

Encrypted, malformed or excessive PDFs are rejected. Passwords, remote input URLs and server filesystem paths are not accepted by the REST inputs. This is document extraction, not arbitrary PDF form or script execution.

### Image-to-net proposals

`extract_schematic` traces straight horizontal/vertical dark wires on a light background. A T junction connects; a four-way crossing joins only when a dark junction dot is detected. An undotted crossing keeps horizontal and vertical nets separate and adds a warning. Gaps and diagonal paths are not bridged.

For automatic pin observations, use legible `U1.3`, `U1:3`, `R1.1`, `Q1.2` or `J1.1` tags above their wires. OCR confidence below 60 is ignored. Duplicate labels or equally close independent nets remain unresolved. Arbitrary component symbols and separate reference/pin labels are not recognized as device identities. Supply explicit `PinAnchor(ref, pin, x, y)` values when tags are absent or ambiguous. Anchor snapping is limited to 8 pixels; OCR tag snapping to 32 pixels. All coordinates refer to original image pixels.

`symbol_masks=[ImageRegion(left, top, width, height)]` removes component bodies from wire tracing so a rectangle is not treated as a conductive path. Include symbol bodies and non-wire graphic regions that could connect pins. OCR text boxes are masked automatically. No symbol masks produces a warning; this is never a fully automatic schematic verifier. Limits are 200 pin observations, 100 masks, 1,000 wire segments and 2,000 ambiguous crossings. Dense, oblique, handwritten or low-resolution diagrams can remain partial or be rejected for cropping.

`extract_pdf_schematic(pdf_bytes, page, ...)` runs the same analysis on a rendered PDF page and preserves the PDF hash, page number and 144-DPI coordinate basis. `render_pdf_page` returns that page as PNG bytes for inspection. A proposal always has `review_required` status when nets exist, or `partial` otherwise; neither means an electrical pass.

`circuit_from_review` requires explicit zero-based accepted net indices and a caller-supplied mapping from references to exact catalog parts. Each accepted signal net must have exactly one catalog output and at least one input. Unknown parts, power pins and multiple drivers are rejected. Voltage/current guarantees are never inferred from pixels. The returned connections have unknown load current; supply the reviewed limits and load bounds before running a complete DC check. Stateless REST review does not authenticate the supplied proposal as an untampered image result.

<!-- explanatory-diagram:start -->

## Explanatory diagram

The cart operation searches its own input lines. Unified errors can produce partial results; on_error exposes failures.

![SDK search and cart](diagrams/sdk.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["Client search<br/>query + limit_per_store"]
    N1["Store searches<br/>per-store cache and circuit breaker"]
    N0 -->|"DISPATCH"| N1
    N2["Product objects<br/>name / price / stock / URL"]
    N1 -->|"NORMALIZE"| N2
    N3["CartSearchResult<br/>quantity + shipping + assignments"]
    N2 -->|"PLAN"| N3
```

</details>

[Standalone HTML diagram](diagrams/sdk.html)
<!-- explanatory-diagram:end -->
