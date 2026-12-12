# Store plugin development

A plugin implements `BaseStore`, declares its capabilities and registers its class. Registration happens when its module is imported.

## Offline contract example

This fixture store demonstrates the contract without claiming a live marketplace integration. Use a private registry for the example so it does not modify built-in registration.

```python
from robo_market_search import Product
from robo_market_search.providers.base import BaseStore, StoreCapability
from robo_market_search.providers.registry import StoreRegistry


class FixtureStore(BaseStore):
    name = "Fixture"
    capabilities = {StoreCapability.SEARCH, StoreCapability.STOCK_STATUS}

    def search(self, query: str, limit: int = 10) -> list[Product]:
        return [Product(
            name=query,
            price=10.0,
            currency="TL",
            url="https://example.com/fixture-part",
            store=self.name,
            in_stock=True,
            stock_quantity=5,
        )][:limit]


registry = StoreRegistry()
registry.register(FixtureStore)
store = registry.get("Fixture")()
assert store.search("test", limit=1)[0].stock_quantity == 5
```

For an actual provider, place its implementation under `src/robo_market_search/<store>/`, then apply `@register_store` from `robo_market_search.providers.registry`. Use the shared `HTTPClient` where suitable and write parser tests from sanitized HTML/JSON fixtures.

## Provider contract

| Element | Requirement |
| :--- | :--- |
| `name` | Unique display identifier; registry lookup uses the exact string |
| `search(query, limit)` | Return `List[Product]` with normalized names, URLs, numeric prices and currency |
| `capabilities` | Declare only implemented `StoreCapability` values |
| Stock | Preserve unknown counts as `None`; distinguish unconfirmed availability |
| Errors | Preserve terminal network/parsing failures for hooks and health telemetry; do not turn every failure into an empty success |

Capabilities include `SEARCH`, `STOCK_STATUS`, `IMAGE_URL`, `CATEGORY` and `CART_OPTIMIZATION`. Declaring a capability does not implement the corresponding behavior.

## Full integration checklist

1. Import the registered plugin to expose it through `default_registry`. For unified search, explicitly add the client constructor and its sync/async dispatch calls in `UnifiedSearchClient`; it does not discover arbitrary registry entries.
2. Add public client exports and keep `__all__` consistent.
3. Add the lowercase key to `search/api.py` if it must work with `search_provider`.
4. Update `STORE_NAMES`, `SHIPPING_DEFAULTS`, API provider metadata and explicit store validation/options used by CLI and frontend.
5. Add source TTL, resilience and stock/parser fixtures where needed. Include empty results, malformed responses, stock counts and terminal errors.
6. Extend `tests/test_store_contract.py` and run `make check` followed by `make test`.

A decorator alone does not update every interface or the cart shipping rules. [Built-in provider map](providers.md)

<!-- explanatory-diagram:start -->

## Explanatory diagram

Registration enables registry lookup; unified dispatch, provider mappings and shipping rules still need integration.

![Integrating a store provider](diagrams/plugin-development.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["Implement BaseStore<br/>search + name + capabilities"]
    N1["Import registered module<br/>@register_store"]
    N0 -->|"REGISTER"| N1
    N2["Update interface mappings<br/>provider IDs + shipping + UI"]
    N1 -->|"INTEGRATE"| N2
    N3["Offline contract tests<br/>fixtures + test_store_contract.py"]
    N2 -->|"VERIFY"| N3
```

</details>

[Standalone HTML diagram](diagrams/plugin-development.html)
<!-- explanatory-diagram:end -->
