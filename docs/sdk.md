# Python SDK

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

`search_multiple` iterates queries sequentially; each query searches stores concurrently. Repeated query strings share a dictionary key. Use `SearchService.search_concurrent` when query-level concurrency is required.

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

`on_product` accepts a callback taking one `Product`. Unified searches aggregate store errors and can return partial or empty results instead of raising a per-store exception to the caller. Hooks expose those failures. The exception hierarchy is described in [architecture](architecture.md#exception-hierarchy).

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

Quantities must be positive integers with one value per line. Duplicate lines remain separate but share known offer inventory. SDK shipping override keys use display names such as `Robotistan`; REST uses lowercase IDs. A missing complete plan yields an empty label and infinite total. Split optimization is a local search over retrieved offers, not a global optimum guarantee.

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
