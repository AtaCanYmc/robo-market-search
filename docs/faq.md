# Technical FAQ

## Does product search need an LLM key?

No. All six store clients work without an LLM key. External LLM providers need their own credentials; mock and local Ollama can avoid an external LLM service. A full mock-agent run still searches marketplaces. Only the mock-based test suite is intended to run offline.

## Which Python versions are supported?

The manifest requires Python 3.10 or newer. CI tests 3.10, 3.11 and 3.12. The local pre-commit configuration uses Python 3.11. Newer versions are not covered by that CI matrix.

## Does the cart always find the cheapest possible purchase?

It compares complete single-store carts and a split plan based on retrieved candidates, quantities, stock and shipping rules. The branch-and-bound solver proves the minimum over retrieved candidates when its status is `optimal`; at the node limit it returns a feasible plan without claiming a proof, or `limit_reached` if no plan was found. Limited search results, unknown inventory and changed store prices can affect the plan. [BOM workflow](bom-workflow.md)

## Is Redis used for every cache?

No. `ROBO_REDIS_URL` selects Redis for the unified search cache and requires the `[redis]` extra. `ServiceCache` remains SQLite. Cache settings are constructor arguments, not `CACHE_ENABLED` or `CACHE_TTL_SECONDS` environment variables. [Configuration](configuration.md)

## Where are credentials and purchasing data stored?

The agent CLI stores saved API keys in the OS credential store (`keyring`, macOS Keychain, or Linux `secret-tool`, with a `0600` fallback file and log redaction) and automatically migrates legacy plaintext keys out of `config.json`. BOM projects, inventory and deliveries default to the browser profile and can optionally be synced and backed up to server workspaces (SQLite or PostgreSQL via `ROBO_DATABASE_URL`). Watchlists and notifications live in server SQLite and are addressed with `X-Watch-Key`. [Configuration](configuration.md), [BOM workflow](bom-workflow.md)

## Can I add a store without changing this repository?

Yes. Publish a `BaseStore` subclass in its own Python package under the `robo_market_search.stores` entry point, then select it with `ROBO_STORE_PLUGINS` or `load_store_plugins`. Installing a package does not activate it. Search, API metadata, health and frontend filters read the same registry. Cart planning also needs shipping metadata on the class. Plugins run as trusted Python code, not in a sandbox. [Plugin development](plugin-development.md)

<!-- explanatory-diagram:start -->

## Explanatory diagram

A mock LLM avoids an external LLM call, not marketplace traffic. Tests replace network dependencies with fixtures and mocks.

![Search and optional AI boundaries](diagrams/faq.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["Product search request<br/>no LLM key required"]
    N1["Core store clients<br/>live network or cached products"]
    N0 -->|"SEARCH"| N1
    N2["Normalized products<br/>observed price and stock"]
    N1 -->|"RETURN"| N2
    N3["Purchase plan<br/>candidate-based local optimization"]
    N2 -->|"COMPARE"| N3
```

</details>

[Standalone HTML diagram](diagrams/faq.html)
<!-- explanatory-diagram:end -->
