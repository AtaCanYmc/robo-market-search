"""Vendor-independent part identity, SI values and conservative listing matching."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from decimal import Decimal
from difflib import SequenceMatcher
from hashlib import sha256
import json
from math import isfinite
import re
from typing import TYPE_CHECKING, Literal, Optional

if TYPE_CHECKING:
    from robo_market_search.shared.models import Product


@dataclass(frozen=True)
class CanonicalComponent:
    identifier: str
    mpn: Optional[str] = None
    manufacturer: Optional[str] = None
    package: Optional[str] = None
    footprint: Optional[str] = None
    specifications: dict[str, float] = field(default_factory=dict)


@dataclass(frozen=True)
class VendorOffer:
    component: Optional[CanonicalComponent]
    store: str
    url: str
    price: Decimal
    currency: str
    stock_status: str
    stock_quantity: Optional[int]
    minimum_order_quantity: int
    order_multiple: int


@dataclass(frozen=True)
class ValueRange:
    minimum: Optional[float] = None
    maximum: Optional[float] = None

    def __post_init__(self) -> None:
        if any(value is not None and not isfinite(value) for value in (self.minimum, self.maximum)):
            raise ValueError("Specification bounds must be finite")
        if self.minimum is not None and self.maximum is not None and self.minimum > self.maximum:
            raise ValueError("Minimum exceeds maximum")


@dataclass(frozen=True)
class SearchFilters:
    mpn: Optional[str] = None
    mpn_mode: Literal["exact", "fuzzy"] = "exact"
    package: Optional[str] = None
    specifications: dict[str, ValueRange] = field(default_factory=dict)
    in_stock: Optional[bool] = None
    currency: Optional[str] = None

    def __post_init__(self) -> None:
        if self.mpn_mode not in {"exact", "fuzzy"}:
            raise ValueError("Unknown MPN match mode")
        if set(self.specifications) - {"resistance_ohm", "capacitance_f", "voltage_v", "current_a", "tolerance_percent"}:
            raise ValueError("Unsupported specification")
        if self.mpn is not None and not self.mpn.strip():
            raise ValueError("MPN cannot be empty")


_PACKAGE = re.compile(
    r"\b(SOIC|TSSOP|SSOP|PDIP|DIP|QFN|SOT|SOP)[ -]?(\d+)\b|\b(0201|0402|0603|0805|1206|1210|2010|2512)\b", re.I
)
_VALUE = re.compile(r"(?<![\w.])(\d+(?:[.,]\d+)?)\s*([pnuµμmkKM]?)\s*(ohms?|Ω|Ω|F|V|A|%)(?![a-zA-Z])", re.I)
_EMBEDDED = re.compile(r"(?<![\w.])(\d+)([RrKkMm])(\d+)(?!\w)")
_PREFIX = {"p": 1e-12, "n": 1e-9, "u": 1e-6, "µ": 1e-6, "μ": 1e-6, "m": 1e-3, "k": 1e3, "K": 1e3, "M": 1e6, "": 1.0}


def normalize_package(text: str) -> Optional[str]:
    match = _PACKAGE.search(text)
    if not match:
        return None
    if match[3]:
        return match[3]
    kind = {"DIP": "PDIP"}.get(match[1].upper(), match[1].upper())
    return f"{kind}-{match[2]}"


def normalize_specifications(text: str) -> dict[str, float]:
    """Parse explicitly written values; ambiguous unitless values remain unknown."""
    found: dict[str, set[float]] = {}
    for match in _VALUE.finditer(text):
        value, prefix, unit = match.groups()
        field_name = {"f": "capacitance_f", "v": "voltage_v", "a": "current_a", "%": "tolerance_percent"}.get(
            unit.lower(), "resistance_ohm"
        )
        # Uppercase M is mega; lowercase m is milli. Lowercase k is kilo.
        factor = _PREFIX.get(prefix, _PREFIX.get(prefix.lower()))
        if factor is not None:
            found.setdefault(field_name, set()).add(float(Decimal(value.replace(",", "."))) * factor)
    if re.search(r"\b(resistor|diren[çc])\b", text, re.I):
        for match in _EMBEDDED.finditer(text):
            factor = {"r": 1, "k": 1000, "m": 1_000_000}[match[2].lower()]
            found.setdefault("resistance_ohm", set()).add(float(f"{match[1]}.{match[3]}") * factor)
    return {
        name: next(iter(values)) for name, values in found.items() if len(values) == 1 and all(isfinite(v) for v in values)
    }


def normalize_mpn(code: str) -> str:
    return code.strip().upper()


def mpn_match(code: str, title: str, sku: Optional[str] = None) -> Literal["exact", "fuzzy", "none"]:
    wanted = normalize_mpn(code)
    tokens = re.findall(r"[A-Z0-9][A-Z0-9._/,\-]*", title.upper())
    if sku:
        tokens.append(normalize_mpn(sku))
    if wanted in tokens:
        return "exact"
    if len(wanted) >= 5 and any(
        abs(len(token) - len(wanted)) <= 2 and len(token) >= 5 and SequenceMatcher(None, wanted, token).ratio() >= 0.85
        for token in tokens
    ):
        return "fuzzy"
    return "none"


def enrich_product(product: Product) -> Product:
    package = (
        (normalize_package(product.package) or product.package.upper()) if product.package else normalize_package(product.name)
    )
    specs = {**normalize_specifications(product.name), **product.specifications}
    component = product.component
    if component is None and (product.mpn or specs):
        identity = {
            "mpn": normalize_mpn(product.mpn) if product.mpn else None,
            "manufacturer": product.manufacturer,
            "package": package,
            "footprint": product.footprint,
            "specifications": specs,
        }
        component = CanonicalComponent(
            "part:" + sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()[:24],
            mpn=normalize_mpn(product.mpn) if product.mpn else None,
            manufacturer=product.manufacturer,
            package=package,
            footprint=product.footprint,
            specifications=specs,
        )
    return replace(product, component=component, package=package, specifications=specs)


def filter_products(products: list[Product], filters: Optional[SearchFilters] = None) -> list[Product]:
    result = []
    for raw in products:
        product = enrich_product(raw)
        if filters is not None:
            match = mpn_match(filters.mpn, product.name, product.mpn) if filters.mpn else "exact"
            if match == "none" or (match == "fuzzy" and filters.mpn_mode == "exact"):
                continue
            if filters.package and product.package != (normalize_package(filters.package) or filters.package.upper()):
                continue
            if filters.in_stock is not None and product.in_stock != filters.in_stock:
                continue
            if filters.currency and product.currency.upper() != filters.currency.upper():
                continue
            if any(
                (value := product.specifications.get(name)) is None
                or (bounds.minimum is not None and value < bounds.minimum)
                or (bounds.maximum is not None and value > bounds.maximum)
                for name, bounds in filters.specifications.items()
            ):
                continue
        result.append(product)
    if filters and filters.mpn:
        result.sort(key=lambda product: mpn_match(filters.mpn or "", product.name, product.mpn) != "exact")
    return result
