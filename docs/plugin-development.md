# Store plugin development

A plugin implements `BaseStore`, declares its capabilities and registers its class. Registration happens when its module is imported.

## Offline contract example

This fixture store demonstrates the contract without claiming a live marketplace integration. Use a private registry for the example so it does not modify built-in registration.

```python
from robo_market_search import Product, ShippingInfo, UnifiedSearchClient
from robo_market_search.providers.base import BaseStore, StoreCapability
from robo_market_search.providers.registry import StoreRegistry


class FixtureStore(BaseStore):
    name = "Fixture"
    website = "https://example.com"
    shipping = ShippingInfo(flat_rate=10, free_shipping_min=100)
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
client = UnifiedSearchClient(use_cache=False, registry=registry)
assert client.search("test")[0].store == "Fixture"
```

For an actual provider, place its implementation under `src/robo_market_search/<store>/`, then apply `@register_store` from `robo_market_search.providers.registry`. Use the shared `HTTPClient` where suitable and write parser tests from sanitized HTML/JSON fixtures.

## Provider contract

| Element | Requirement |
| :--- | :--- |
| `name` | Unique ASCII identifier; `get(name)` is exact, `get_by_key(lowercase_id)` is normalized |
| `search(query, limit)` | Return `List[Product]` with normalized names, URLs, numeric prices and currency |
| `capabilities` | Declare only implemented `StoreCapability` values |
| Stock | Preserve unknown counts as `None`; distinguish unconfirmed availability |
| Errors | Preserve terminal network/parsing failures for hooks and health telemetry; do not turn every failure into an empty success |

Capabilities include `SEARCH`, `STOCK_STATUS`, `IMAGE_URL`, `CATEGORY` and `CART_OPTIMIZATION`. Declaring a capability does not implement the corresponding behavior.

## Full integration checklist

1. Import the registered module before serving requests. SDK sync/async dispatch, `search_provider`, API provider/health lists and web search store filters discover the default registry automatically. Existing clients also observe later registrations.
2. Set `website` to the canonical HTTPS storefront. The watchlist checks URLs against that host. Set `display_name` for localized labels.
3. Set `shipping: ShippingInfo` to opt into cart planning and the API shipping endpoint. No rule means searchable but excluded from carts. Do not invent an unknown checkout fee.
4. Return explicit stock evidence and, when available, `mpn`, `manufacturer`, `package`, `footprint`, `specifications`, `minimum_order_quantity` and `order_multiple`. Defaults for the last two are one.
5. Add sanitized offline fixtures for successful, empty, malformed and partial responses. Raised failures are classified by telemetry; swallowed terminal errors must call `mark_search_failure(error)`. `SchemaDriftError` describes missing/changed containers; `PartialResponseError` preserves good rows while marking the call unhealthy.
6. Run `make check` then `make test`. A top-level named client export is optional for an external plugin. Legacy `STORE_NAMES` and `SHIPPING_DEFAULTS` are compatibility snapshots; runtime integration uses the registry and `shipping_defaults()`.

Registration is process-local and requires importing the module. This does not discover installed entry points or generate new CLI flags. [Built-in providers](providers.md)

<!-- explanatory-diagram:start -->

## Explanatory diagram

Imported registration drives SDK dispatch, API metadata and web search filters; provider metadata supplies shipping rules.

![Integrating a store provider](diagrams/plugin-development.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["Implement BaseStore<br/>search + name + capabilities"]
    N1["Import registered module<br/>@register_store"]
    N0 -->|"REGISTER"| N1
    N2["Registry discovery<br/>SDK + REST + UI"]
    N1 -->|"INTEGRATE"| N2
    N3["Offline contract tests<br/>fixtures + test_store_contract.py"]
    N2 -->|"VERIFY"| N3
```

</details>

[Standalone HTML diagram](diagrams/plugin-development.html)
<!-- explanatory-diagram:end -->
