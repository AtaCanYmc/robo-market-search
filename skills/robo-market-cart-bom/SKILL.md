---
name: robo-market-cart-bom
description: Optimize multi-component electronics shopping carts and BOM purchasing plans across 6 Turkish marketplaces with shipping costs, free-shipping thresholds, quantities, MOQ, stock, and budgets. Use when planning a BOM purchase, comparing single-store vs split-cart totals, or working with CSV/KiCad BOM lists in robo-market-search.
---

# Robo Market Search — Cart Optimization & BOM Purchasing

Use this skill when the user has multiple electronic components or a Bill of Materials (BOM) and wants to compare single-store vs. split-cart purchasing plans including shipping fees and free-shipping thresholds.

## Prerequisites

```bash
pip install "robo-market-search[cli]"   # for robo-search cart
# or
pip install robo-market-search          # for Python SDK cart_search
```

## 1. CLI Cart Optimization (`robo-search cart`)

```bash
# Multi-item cart comparison
robo-search cart "ESP32" "5V Relay Module" "0.96 OLED Display" --limit 3

# Comma-separated input
robo-search cart "ESP32, DHT22, Jumper Kablo" --limit 3

# From a CSV file (one component per line)
robo-search cart --csv bom.csv --limit 5

# Override shipping fees or free-shipping thresholds
robo-search cart "Arduino Uno" "Step Motor" \
  --shipping-robotistan 45.0 \
  --free-robotistan 1000 \
  --free-robolink 750
```

CLI shipping flags (`--shipping-[store]`, `--free-[store]`) cover `robolink`, `robotistan`, `robo90`, and `direncnet`. For all 6 stores (including `ozdisan` and `motorobit`), use the Python SDK or REST API `shipping_overrides`.

## 2. Python SDK (`client.cart_search`)

```python
from robo_market_search import Client
from robo_market_search.shared.models import ShippingInfo

client = Client(use_cache=True)

cart = client.cart_search(
    queries=["ESP32", "DHT22", "Jumper Kablo"],
    quantities=[2, 1, 3],
    limit_per_store=5,
    shipping_overrides={
        "Robotistan": ShippingInfo(cost=59.90, free_threshold=1000.0),
        "Ozdisan": ShippingInfo(cost=120.0, free_threshold=2500.0),
    },
)

label, total = cart.best_overall()
if label:
    print(f"Best plan: {label} -> {total:.2f} TL")
else:
    print("No plan covers all requested lines.")
```

## 3. REST API Bounded-Exact Cart Contract

When `robo-api` is running (`http://localhost:8000`), use `POST /api/v1/cart` for quantity, stock, MOQ, package multiple, optional lines, and budget-aware solving.

Solver statuses to interpret for the user:
- `optimal`: Proven lowest-cost plan among the fetched candidates.
- `feasible`: Valid plan found within the solver's node budget (not guaranteed globally optimal).
- Uncovered lines: Report missing/out-of-stock parts explicitly instead of silently dropping them.

## 4. BOM Import & Inventory Workflow

For CSV, TSV, or KiCad BOM XML files:
1. Extract component names and required quantities.
2. Subtract any on-hand inventory quantities the user already owns.
3. Run `robo-search cart` (CLI) or `client.cart_search(..., quantities=...)` (SDK) on the remaining net quantities.
4. Present:
   - Single-store best option vs. split-cart option (item subtotal + shipping per store = grand total in TL).
   - Direct product URLs and stock flags for each line.
   - Any missing or low-stock items with suggested alternative queries.

## Guardrails

- Cart optimization operates on the fetched candidate pool (`limit_per_store`), so it does not guarantee a global minimum across every SKU on the internet.
- Always show shipping cost separately from item subtotal so the user can see why a split cart may or may not beat a single-store order.
- Verify MOQ, package multiples, and live stock on the store page before placing an order.
