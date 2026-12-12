"""Validate supplier containers while preserving well-formed partial rows."""

from __future__ import annotations

from math import isfinite
from typing import Any, Iterator

from robo_market_search.shared.exceptions import PartialResponseError, SchemaDriftError
from robo_market_search.shared.models import vendor_metadata
from robo_market_search.shared.provider_health import mark_search_failure


def product_rows(value: object, *, name_fields: tuple[str, ...] = ("name",)) -> Iterator[dict[str, Any]]:
    if not isinstance(value, list):
        raise SchemaDriftError("Product container is not a list")
    for row in value:
        try:
            if not isinstance(row, dict) or not any(isinstance(row.get(key), str) and row[key].strip() for key in name_fields):
                raise ValueError("Product name missing")
            for key in ("url", "image", "currency"):
                if key in row and not isinstance(row[key], str):
                    raise ValueError("Malformed supplier text field")
            for key in ("price", "total_sale_price", "price_sell_with_vat", "price_sell"):
                if row.get(key) is not None:
                    raw = str(row[key])
                    normalized = raw.replace(".", "").replace(",", ".") if "," in raw else raw
                    if not isfinite(float(normalized)) or float(normalized) < 0:
                        raise ValueError("Invalid supplier price")
            vendor_metadata(row)
            yield row
        except (ValueError, TypeError):
            mark_search_failure(PartialResponseError("Malformed supplier row"))
