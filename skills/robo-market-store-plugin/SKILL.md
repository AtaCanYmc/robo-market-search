---
name: robo-market-store-plugin
description: Develop, register, and test a new marketplace provider or external store plugin for robo-market-search using BaseStore, @register_store, entry points (robo_market_search.stores), HTTPClient, CircuitBreaker, and store contract tests. Use when adding a new electronics store or building a community store plugin.
---

# Robo Market Search — Store Plugin Development

Use this skill when adding a new marketplace provider to `robo-market-search` or building an external community store plugin package.

## Architecture Rules (Must Follow)

- Keep Layer 1 (`robo_market_search`) AI-free and framework-free. Core dependencies are strictly `curl_cffi` and `beautifulsoup4`.
- Subclass `BaseStore` from `robo_market_search.providers`.
- Return normalized `Product` objects (`robo_market_search.shared.models.Product`) with TL prices where applicable.
- Use `HTTPClient` (`robo_market_search.shared.http`) for `curl_cffi` TLS impersonation and retries; never bypass the shared resilience/circuit-breaker pattern.
- External plugins are opt-in and never auto-activated merely by being installed.

## 1. Implementing a `BaseStore` Subclass

```python
from __future__ import annotations

from typing import List
from bs4 import BeautifulSoup

from robo_market_search.providers import BaseStore, StoreCapability
from robo_market_search.shared.http import HTTPClient
from robo_market_search.shared.models import Product


class MyStore(BaseStore):
    name = "MyStore"
    key = "mystore"
    base_url = "https://example.com"
    capabilities = {StoreCapability.SEARCH}

    def __init__(self, http_client: HTTPClient | None = None) -> None:
        self._http = http_client or HTTPClient()

    def search(self, query: str, limit: int = 10) -> List[Product]:
        response = self._http.get(f"{self.base_url}/search", params={"q": query})
        soup = BeautifulSoup(response.text, "html.parser")
        products: List[Product] = []
        # Parse soup into Product(...) instances up to limit
        return products[:limit]
```

For built-in stores inside `src/robo_market_search/`, decorate with `@register_store`.

## 2. Packaging an External Store Plugin

Expose the store class via the `robo_market_search.stores` entry point in the plugin's `pyproject.toml`:

```toml
[project.entry-points."robo_market_search.stores"]
mystore = "my_store_plugin.store:MyStore"
```

Discovery and opt-in loading:

```python
from robo_market_search import discover_store_plugins, load_store_plugins

# Metadata-only discovery (does not import plugin code)
available = discover_store_plugins()

# Explicit validation & registration
loaded = load_store_plugins(["mystore"])
```

For CLI and REST API startup, enable plugins explicitly via environment variable:

```bash
ROBO_STORE_PLUGINS=mystore robo-search "ESP32" --store mystore
```

See `examples/store-plugin` in the repository for a complete offline reference package.

## 3. Testing & Verification

All tests must run offline using mocks (`monkeypatch` on the store's HTTP call):

```bash
# Run store contract tests
pytest tests/test_store_contract.py

# Run full lint, format, typecheck, and test suite
make check
make test
```

Checklist before finishing:
- [ ] `BaseStore` contract passes (`name`, `key`, `search(query, limit)` returning `list[Product]`).
- [ ] Offline unit test covers parsing, empty results, and error handling (`NetworkError` / `ParsingError`).
- [ ] Type annotations pass `make typecheck` (`pre-commit run mypy --all-files`).
- [ ] Formatting and lint pass `make lint` and `make format-check`.
