# Offline external store plugin

A separately packaged `BaseStore` provider using the `robo_market_search.stores` entry-point group. This example has no network calls, API keys, marketplace integration or extra runtime dependency beyond the core SDK. Products/prices/shipping are fixtures.

`ExampleComponents` is an undecorated class. Importing the module does not register it. The host explicitly enables `examplecomponents`; the name matches `ExampleComponents.identifier()`.

From the repository root, with this SDK implementation installed:

```sh
uv pip install --python .venv/bin/python -e .
uv pip install --python .venv/bin/python --no-deps ./examples/store-plugin
```

Then use a private registry so built-in marketplaces are not searched:

```python
from robo_market_search import Client, StoreRegistry, load_store_plugins

registry = StoreRegistry()
load_store_plugins(["examplecomponents"], registry=registry)
client = Client(use_cache=False, registry=registry)
assert client.search("LM358N")[0].store == "ExampleComponents"
assert client.cart_search(["LM358N"], quantities=[2]).best_overall()[1] == 35.0
```

## Wheel smoke test

The CI `Store plugin SDK` job builds and installs both distributions into a clean venv on Python 3.10–3.12, then executes `scripts/verify_store_plugin.py` outside the checkout. The check first validates that all six bundled stores are present without external loading and pass the same public contract. It then confirms actual installed metadata/entry-point loading, packaged JSON data, opt-in/private registration, repeated loading, sync/async searches, unconfirmed stock and shipping-aware cart totals.

Equivalent local commands (POSIX, from the repo root):

```sh
python3 -m pip wheel --no-deps --wheel-dir /tmp/robo-plugin-wheels . ./examples/store-plugin
python3 -m venv /tmp/robo-plugin-env
/tmp/robo-plugin-env/bin/python -m pip install /tmp/robo-plugin-wheels/*.whl
```

Run the verification from another working directory, with the script's absolute path:

```sh
env -u PYTHONPATH -u ROBO_STORE_PLUGINS /tmp/robo-plugin-env/bin/python /absolute/path/to/robo-market-search/scripts/verify_store_plugin.py
```

The check rejects loading the core package from the source checkout. Wheel installation/build may require package-index access for build/runtime dependencies; the smoke searches themselves are offline. The example's `0.1.0` is its own package version and does not change the main project's Release Please version.

Full authoring contract, loading boundaries and consumer configuration: [plugin SDK guide](../../docs/plugin-development.md).
