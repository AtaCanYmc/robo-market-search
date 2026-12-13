"""Check the offline example plugin through a running native app's local API.

Launch the packaged app first, then run this script. No marketplace search is
issued: requests target only the bundled example provider and local metadata.
"""

from __future__ import annotations

import argparse
import json
from urllib.request import Request, urlopen


def verify(api_url: str, *, disabled: bool = False) -> None:
    """Verify example package data and explicit activation through REST."""

    def request(path: str, payload: dict | None = None):
        req = Request(
            api_url.rstrip("/") + path,
            data=json.dumps(payload).encode() if payload is not None else None,
            headers={"Content-Type": "application/json"},
        )
        with urlopen(req, timeout=15) as response:
            return json.load(response)

    assert request("/health")["status"] == "ok"
    providers = {provider["name"]: provider for provider in request("/api/v1/providers/")["providers"]}
    assert {"robolink", "robotistan", "robo90", "direncnet", "ozdisan", "motorobit"} <= providers.keys()
    shipping = request("/api/v1/optimize/shipping")
    health = {item["provider"] for item in request("/api/v1/providers/health")}
    if disabled:
        assert "examplecomponents" not in providers
        assert "examplecomponents" not in shipping
        assert "examplecomponents" not in health
        print("PASS: bundled example remains disabled without explicit selection")
        return
    assert providers["examplecomponents"]["display_name"] == "Example Components (offline fixture)"
    assert shipping["examplecomponents"] == {"flat_rate": 10, "free_shipping_min": 100}
    assert "examplecomponents" in health
    for query in ("LM358N", "BME280"):
        result = request("/api/v1/providers/examplecomponents", {"query": query, "limit": 1})
        assert result["success"] and len(result["products"]) == 1
        product = result["products"][0]
        assert product["store"] == "examplecomponents"
        if query == "LM358N":
            assert product["mpn"] == "LM358N" and product["price"] == 12.5
            assert product["stock_confirmed"] is True
        else:
            assert product["stock_confirmed"] is False and product["stock_status"] == "unknown"
    print("PASS: native API plugin metadata, packaged fixture products, stock, shipping and health")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api-url", default="http://127.0.0.1:8000")
    parser.add_argument("--disabled", action="store_true", help="Verify restart without plugin selection")
    args = parser.parse_args()
    verify(args.api_url, disabled=args.disabled)
