# Getting started

Search six Turkish electronics stores (Robolink, Robotistan, Robo90, Direnç.net, Özdisan and Motorobit), compare price and stock, and plan a cart with shipping included. Product search needs no LLM key.

Pick the interface that fits the job:

| You want to | Use | Install |
| :--- | :--- | :--- |
| Search from a terminal | [CLI](cli.md) | `pipx install "robo-market-search[cli]"` |
| Call it from Python | [Python SDK](sdk.md) | `pip install robo-market-search` |
| Serve other applications | [REST API](api.md) | Docker, or `pip install "robo-market-search[api]"` |
| Work in a graphical interface | [Desktop app](https://github.com/AtaCanYmc/robo-market-search/releases) or [web app](../app/README.md) | Release installer or Compose `web` profile |
| Give an AI client a search tool | [MCP server](mcp.md) | `pip install "robo-market-search[mcp]"` |
| Draft a BOM from a project idea | [Hardware agent](cli.md) | `pip install "robo-market-search[agent]"` |

Python installs require 3.10 or newer. [Every installation option](installation.md)

## Search from the terminal

```bash
pipx install "robo-market-search[cli]"
robo-search "ESP32-WROOM" --limit 5
```

`--limit` applies per store. Compare a multi-part cart next:

```bash
robo-search cart "ESP32-WROOM" "DHT22" "OLED Display"
```

The result compares single-store orders with a split order, including each store's shipping rule.

## Search from Python

```python
from robo_market_search import Client

client = Client()
for product in client.search("Arduino Uno R3", limit_per_store=3):
    print(product.store, product.name, product.price, product.currency, product.in_stock)
```

`Client` is an alias of `UnifiedSearchClient`. Results may come from the local cache; pass `use_cache=False` to query the stores directly.

## Run the API

```bash
docker run -d --name robo-market-api -p 8000:8000 -v robo-data:/data ghcr.io/atacanymc/robo-market-search:latest
curl -X POST http://localhost:8000/api/v1/search \
  -H 'Content-Type: application/json' \
  -d '{"query":"ESP32","limit":3}'
```

Swagger is at [localhost:8000/docs](http://localhost:8000/docs). To add the web interface on port 3000, run `docker compose --profile web up --build -d` from a checkout.

## Before you rely on a result

- Prices and stock are observations. Confirm them on the store page before buying.
- A store can block or time out. An empty result does not prove a part is unavailable.
- A mock LLM avoids external LLM calls, not store searches.

Next: [turn a BOM into a purchase plan](bom-workflow.md), [configure caching and keys](configuration.md), or browse the [documentation index](README.md).

<!-- explanatory-diagram:start -->

## Explanatory diagram

Search uses live marketplaces unless a cache supplies results. An LLM key is unnecessary for core search.

![First product search](diagrams/getting-started.svg)

<details>
<summary>Mermaid source</summary>

```mermaid
flowchart TD
    N0["Choose an interface<br/>Docker API / CLI / Python SDK"]
    N1["Install matching dependencies<br/>core or optional extras"]
    N0 -->|"INSTALL"| N1
    N2["Search for a component<br/>query + per-store limit"]
    N1 -->|"RUN"| N2
    N3["Review store results<br/>price + availability + product URL"]
    N2 -->|"READ"| N3
```

</details>

[Standalone HTML diagram](diagrams/getting-started.html)
<!-- explanatory-diagram:end -->
