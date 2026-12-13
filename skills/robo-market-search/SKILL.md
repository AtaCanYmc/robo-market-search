---
name: robo-market-search
description: Search 6 Turkish electronics and robotics marketplaces (Robolink, Robotistan, Robo90, Direnç.net, Özdisan, Motorobit) in parallel using robo-search CLI, Python SDK, MCP server, or REST API. Use when finding electronic components, comparing TL prices, checking stock availability, or exporting search results as JSON/Markdown.
---

# Robo Market Search — Component Search & Price Comparison

Use this skill when the user wants to search Turkish electronics/robotics stores for components, compare prices in TL, filter by stock or store, or integrate search via CLI, Python SDK, MCP, or REST API.

## Supported Stores

| Store key (`--store` / `search_provider`) | Display name |
| :--- | :--- |
| `robolink` | Robolink |
| `robotistan` | Robotistan |
| `robo90` | Robo90 |
| `direncnet` | Direnç.net |
| `ozdisan` | Özdisan |
| `motorobit` | Motorobit |

## Prerequisites & Installation

```bash
# Core Python SDK only (curl_cffi + beautifulsoup4)
pip install robo-market-search

# CLI (recommended for terminal usage)
pip install "robo-market-search[cli]"

# MCP stdio server
pip install "robo-market-search[mcp]"

# All interfaces in an isolated environment
pipx install "robo-market-search[all]"
```

No LLM API key is required for search. Live searches require network access to the marketplaces.

## 1. CLI (`robo-search`)

`robo-search` supports smart subcommand routing (you can pass the query directly without typing `search`).

```bash
# Direct search sorted by price (cheapest first)
robo-search "ESP32-WROOM" --limit 3 --stock-only

# Filter to a single store
robo-search "Raspberry Pi 5" -l 3 -s -m robolink

# Machine-readable outputs for agent/script pipelines
robo-search "DHT22" --limit 5 --stock-only --json
robo-search "DHT22" --limit 3 --markdown

# Batch search from a CSV file (one component per line)
robo-search --csv parts.csv --limit 3 --stock-only --json
```

Key flags:
- `-l, --limit INT`: Max results per store (default: `10`).
- `-s, --stock-only`: Return only in-stock items.
- `-m, --store TEXT`: Filter to one store key (`robolink`, `robotistan`, `robo90`, `direncnet`, `ozdisan`, `motorobit`).
- `--sort / --no-sort`: Sort by price ascending (default: `--sort`).
- `--json` / `--markdown`: Structured output.

## 2. Python SDK (`robo_market_search`)

```python
from robo_market_search import Client, search_provider

client = Client(use_cache=True, cache_ttl_seconds=7200)

# Parallel search across all 6 stores
products = client.search("Arduino Uno R3", limit_per_store=3)
for p in products:
    print(p.store, p.name, p.price, p.currency, p.in_stock, p.url)

# Single-store search
robolink_items = search_provider("robolink", "ESP32", limit=5)
```

Cache notes:
- Default cache is SQLite (`~/.cache/robo_market_search/search_cache.db`).
- Set `ROBO_REDIS_URL` (with `robo-market-search[redis]`) to use Redis.
- Pass `use_cache=False` when you need fresh live prices.

## 3. MCP Server (`robo-mcp`)

Configure `robo-mcp` as a stdio MCP server:

```json
{
  "mcpServers": {
    "robo-market-search": {
      "command": "robo-mcp",
      "args": []
    }
  }
}
```

Exposes `search_electronic_components(query: str, limit_per_store: int = 5)` returning formatted text with store, price, stock, and URL. (Cart optimization is not exposed over MCP; use CLI, SDK, or REST for cart planning.)

## 4. REST API (`robo-api`)

```bash
curl -X POST http://localhost:8000/api/v1/search \
  -H "Content-Type: application/json" \
  -d '{"query": "ESP32", "limit": 3}'
```

Note the field-name difference: REST responses use `title` for the product name, whereas the Python SDK `Product` model uses `name`.

## Guardrails

- Prices and stock statuses are point-in-time observations from store pages; always advise verifying on the store page before checkout.
- An empty result does not guarantee a part is unavailable everywhere (a store may be rate-limited or its circuit breaker may be open).
- Prefer `--json` when invoking `robo-search` from an agent so you can parse prices, stock, and URLs reliably.
