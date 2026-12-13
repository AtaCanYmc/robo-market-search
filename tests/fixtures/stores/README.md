# Supplier parser fixtures

Small, sanitized response snapshots based on the inline parser examples and the supported JSON/embedded HTML schemas. Prices and availability are test data, not current marketplace quotes. No cookies, API keys, session IDs or customer data are retained. These fixtures establish parser contracts; they do not prove a live site still uses that schema.

`tests/provider_replay.py` shares transport replay between `test_store_contract.py` and `test_scraper_fixtures.py`. The contract suite checks all six bundled stores through private registries and sync/async SDK searches, shipping metadata, empty queries and result limits.

`test_scraper_fixtures.py` replays all six stores without network access, including empty containers, schema drift and malformed rows. When updating a parser, add a minimal sanitized response and a failing assertion before changing the implementation. Özdisan has separate search and product-detail fixtures.
