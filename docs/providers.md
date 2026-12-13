# Store providers

Six built-in clients implement `BaseStore`. Each normalizes store responses into the shared `Product` dataclass.

| Store | Registry name | Functional/API ID | Client module |
| :--- | :--- | :--- | :--- |
| Robolink | `Robolink` | `robolink` | `robo_market_search.robolink.client` |
| Robotistan | `Robotistan` | `robotistan` | `robo_market_search.robotistan.client` |
| Robo90 | `Robo90` | `robo90` | `robo_market_search.robo90.client` |
| Direnç.net | `Direncnet` | `direncnet` | `robo_market_search.direncnet.client` |
| Özdisan | `Ozdisan` | `ozdisan` | `robo_market_search.ozdisan.client` |
| Motorobit | `Motorobit` | `motorobit` | `robo_market_search.motorobit.client` |

## Direct lookup

```python
from robo_market_search import search_provider
from robo_market_search.providers import default_registry, StoreCapability

store_class = default_registry.get("Motorobit")
store = store_class()
print(store.supports(StoreCapability.STOCK_STATUS))
products = search_provider("motorobit", "ESP32", limit=3)
```

Registry names are case-sensitive identifiers. `search_provider` normalizes its input to a lowercase registered key, including explicitly loaded external stores. `default_registry.list_stores()` follows registration order; sort it if display order matters.

## Scraper behavior

Store clients use `curl_cffi` for TLS impersonation and parse HTML or JSON using store-specific logic. Shared HTTP handling covers retries and mapped errors; some clients also have their own request paths. Do not assume every scraper has identical pagination or stock fields.

`Product.stock_status` distinguishes `in_stock`, `out_of_stock`, `preorder` and `unknown`. Explicit `stockStatus`/`availability` strings, Schema.org availability URLs and boolean preorder metadata are normalized when present. Unrecognized explicit status text stays `unknown`; product titles are not interpreted as stock evidence. A store that does not expose this metadata cannot have preorder inferred reliably.

`Product.stock_quantity=None` means an exact count was not reported. It is distinct from zero. `stock_confirmed` and `in_stock` must be considered when using offers for purchasing. Prices and stock can change after a search.

Common search entry points share two concurrent search slots per store and per process. Queued guarded calls check their circuit breaker after admission. Direct client-class calls and constructor token discovery do not use that gate. Unified clients also emit request/product/error/result hooks. [Health telemetry](provider-health.md), [SDK](sdk.md), [plugin development](plugin-development.md).

## Shared provider registration

All six built-in stores remain bundled with the core distribution and register through `@register_store`. They use the same public `validate_store_class` contract as external entry-point providers, including provider API version checks. Validation does not instantiate a provider. Existing imports and store identifiers remain available; no separate package installation is needed for built-ins.

The shared `search` interface returns no results for blank queries or nonpositive limits and caps results at a positive limit. Legacy `search_component` methods retain their own behavior. [Offline contract tests](../tests/test_store_contract.py) cover direct and sync/async SDK results, shipping metadata and empty requests for all six stores.

## Parser regression contracts

All six parsers have sanitized HTML/JSON fixtures under [tests/fixtures/stores](../tests/fixtures/stores/README.md), replayed by [test_scraper_fixtures.py](../tests/test_scraper_fixtures.py). They are offline contract examples, not proof of current marketplace markup. JSON container validation distinguishes valid empty results from schema drift. Malformed rows are skipped while valid rows remain available and health telemetry records `partial_response`. Embedded Robo90/Motorobit schema markers that no longer match the expected structure record `schema_drift`. Unknown markup without such evidence is not automatically a confirmed failure.

Provider `website`, `display_name` and `shipping` metadata feed runtime SDK/API discovery and web search store selection. [Plugin contract](plugin-development.md)

Separately installed packages can advertise the `robo_market_search.stores` entry-point group. Use `discover_store_plugins` for metadata and `load_store_plugins` for an explicit selection, or configure `ROBO_STORE_PLUGINS` at startup. Installed plugins are not automatically enabled. [Offline example distribution](../examples/store-plugin)

<!-- explanatory-diagram:start -->

## Explanatory diagram

The registry uses exact display names; functional provider lookup uses lowercase built-in IDs.

![Store provider normalization](diagrams/providers.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["Store identity<br/>lowercase API ID / registry name"]
    N1["Built-in client<br/>BaseStore.search"]
    N0 -->|"RESOLVE"| N1
    N2["Store HTML or JSON<br/>store-specific response and stock"]
    N1 -->|"PARSE"| N2
    N3["Product<br/>price / URL / stock confirmation"]
    N2 -->|"NORMALIZE"| N3
```

</details>

[Standalone HTML diagram](diagrams/providers.html)
<!-- explanatory-diagram:end -->
