"""Vendor-independent part identity, SI values and conservative listing matching."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from decimal import Decimal
from difflib import SequenceMatcher
from hashlib import sha256
import json
from math import isfinite
import re
from typing import TYPE_CHECKING, Any, Literal, Optional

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


MatchType = Literal["exact", "probable", "ambiguous", "different"]


@dataclass(frozen=True)
class ComponentMatch:
    """Structured component-to-offer match result with independent attribute evidence."""

    component_id: str
    offer_id: str
    confidence: float
    match_type: MatchType
    evidence: dict[str, Any]
    requires_review: bool


def _norm_pkg(value: Optional[str]) -> Optional[str]:
    if not value or not value.strip():
        return None
    return normalize_package(value) or value.strip().upper()


def _spec_matches(target: float, candidate: float) -> bool:
    return abs(candidate - target) <= max(1e-12, abs(target) * 0.01)


def evaluate_component_match(target: CanonicalComponent, product: Product) -> ComponentMatch:
    """Evaluate whether a store listing matches a canonical component.

    Title similarity alone never produces an exact or probable match; MPN,
    manufacturer, package, footprint, and electrical specifications are
    verified independently so conflicting attributes yield ``different``.
    """
    enriched = enrich_product(product)
    offer_id = enriched.url or f"{enriched.store}:{enriched.sku or enriched.name}"
    evidence: dict[str, Any] = {}
    conflicts: list[str] = []
    missing_secondary: list[str] = []

    # 1. MPN verification
    mpn_status: Literal["exact", "fuzzy", "conflict", "missing", "not_applicable"] = "not_applicable"
    if target.mpn:
        target_mpn = normalize_mpn(target.mpn)
        cand_mpn = normalize_mpn(enriched.mpn) if enriched.mpn else None
        token_match = mpn_match(target_mpn, enriched.name, enriched.mpn)
        if cand_mpn is not None and cand_mpn != target_mpn and token_match != "exact":
            mpn_status = "conflict"
            conflicts.append("mpn")
        elif token_match == "exact":
            mpn_status = "exact"
        elif token_match == "fuzzy":
            mpn_status = "fuzzy"
        else:
            mpn_status = "missing"
        evidence["mpn"] = {"target": target_mpn, "candidate": cand_mpn, "status": mpn_status}

    # 2. Manufacturer verification
    if target.manufacturer:
        t_mfg = target.manufacturer.strip().casefold()
        c_mfg = enriched.manufacturer.strip().casefold() if enriched.manufacturer else None
        if c_mfg is None:
            missing_secondary.append("manufacturer")
            mfg_status = "missing"
        elif c_mfg == t_mfg or t_mfg in c_mfg or c_mfg in t_mfg:
            mfg_status = "match"
        else:
            conflicts.append("manufacturer")
            mfg_status = "conflict"
        evidence["manufacturer"] = {"target": target.manufacturer, "candidate": enriched.manufacturer, "status": mfg_status}

    # 3. Package & footprint verification
    if target.package:
        t_pkg = _norm_pkg(target.package)
        c_pkg = _norm_pkg(enriched.package)
        if c_pkg is None:
            missing_secondary.append("package")
            pkg_status = "missing"
        elif c_pkg == t_pkg:
            pkg_status = "match"
        else:
            conflicts.append("package")
            pkg_status = "conflict"
        evidence["package"] = {"target": t_pkg, "candidate": c_pkg, "status": pkg_status}

    if target.footprint:
        t_fp = _norm_pkg(target.footprint)
        c_fp = _norm_pkg(enriched.footprint) or _norm_pkg(enriched.package)
        if c_fp is None:
            missing_secondary.append("footprint")
            fp_status = "missing"
        elif c_fp == t_fp:
            fp_status = "match"
        else:
            conflicts.append("footprint")
            fp_status = "conflict"
        evidence["footprint"] = {"target": t_fp, "candidate": c_fp, "status": fp_status}

    # 4. Electrical specifications verification
    matched_specs = 0
    if target.specifications:
        spec_evidence: dict[str, Any] = {}
        for spec_name, target_val in target.specifications.items():
            cand_val = enriched.specifications.get(spec_name)
            if cand_val is None:
                missing_secondary.append(f"spec:{spec_name}")
                spec_evidence[spec_name] = {"target": target_val, "candidate": None, "status": "missing"}
            elif _spec_matches(target_val, cand_val):
                matched_specs += 1
                spec_evidence[spec_name] = {"target": target_val, "candidate": cand_val, "status": "match"}
            else:
                conflicts.append(f"spec:{spec_name}")
                spec_evidence[spec_name] = {"target": target_val, "candidate": cand_val, "status": "conflict"}
        evidence["specifications"] = spec_evidence

    # 5. Diagnostic title similarity (never sufficient on its own)
    ref_text = " ".join(part for part in (target.mpn, target.manufacturer, target.package) if part)
    title_sim = round(SequenceMatcher(None, ref_text.lower(), enriched.name.lower()).ratio(), 4) if ref_text else 0.0
    evidence["title_similarity"] = title_sim
    evidence["conflicts"] = conflicts
    evidence["missing_attributes"] = missing_secondary

    if conflicts:
        return ComponentMatch(
            component_id=target.identifier,
            offer_id=offer_id,
            confidence=0.0,
            match_type="different",
            evidence=evidence,
            requires_review=False,
        )

    if target.mpn:
        if mpn_status == "exact":
            if not missing_secondary:
                return ComponentMatch(
                    component_id=target.identifier,
                    offer_id=offer_id,
                    confidence=1.0,
                    match_type="exact",
                    evidence=evidence,
                    requires_review=False,
                )
            confidence = round(max(0.75, 0.92 - 0.05 * len(missing_secondary)), 4)
            return ComponentMatch(
                component_id=target.identifier,
                offer_id=offer_id,
                confidence=confidence,
                match_type="probable",
                evidence=evidence,
                requires_review=True,
            )
        if mpn_status == "fuzzy":
            confidence = round(max(0.65, 0.8 - 0.05 * len(missing_secondary)), 4)
            return ComponentMatch(
                component_id=target.identifier,
                offer_id=offer_id,
                confidence=confidence,
                match_type="probable",
                evidence=evidence,
                requires_review=True,
            )
        return ComponentMatch(
            component_id=target.identifier,
            offer_id=offer_id,
            confidence=round(min(0.45, title_sim * 0.45), 4),
            match_type="ambiguous",
            evidence=evidence,
            requires_review=True,
        )

    # Passive / non-MPN component matching via verified SI specs + package
    if target.specifications and matched_specs == len(target.specifications) and not missing_secondary:
        return ComponentMatch(
            component_id=target.identifier,
            offer_id=offer_id,
            confidence=0.95,
            match_type="exact",
            evidence=evidence,
            requires_review=False,
        )
    if target.specifications and matched_specs > 0:
        ratio = matched_specs / len(target.specifications)
        return ComponentMatch(
            component_id=target.identifier,
            offer_id=offer_id,
            confidence=round(0.6 + 0.25 * ratio, 4),
            match_type="probable",
            evidence=evidence,
            requires_review=True,
        )
    return ComponentMatch(
        component_id=target.identifier,
        offer_id=offer_id,
        confidence=round(min(0.45, title_sim * 0.45), 4),
        match_type="ambiguous",
        evidence=evidence,
        requires_review=True,
    )


_MPN_TOKEN = re.compile(r"\b([A-Z]{2,}[0-9][A-Z0-9_-]{2,}|[0-9]{2,}[A-Z]{2,}[A-Z0-9_-]*)\b")
_UNIT_TOKEN = re.compile(r"^\d+(?:[.,]\d+)?(?:[pnuµμmkKM]?(?:ohms?|Ω|Ω|F|V|A|W|Hz)|%)$", re.I)


def parse_universal_query(query: str, *, tolerance_ratio: float = 0.01) -> SearchFilters:
    """Parse a natural-language technical query (e.g. '10k resistor 0603 1% 5V') into SearchFilters."""
    if not query or not query.strip():
        return SearchFilters()
    package = normalize_package(query)
    raw_specs = normalize_specifications(query)
    specifications: dict[str, ValueRange] = {}
    for name, val in raw_specs.items():
        if name == "tolerance_percent":
            specifications[name] = ValueRange(minimum=val, maximum=val)
        else:
            specifications[name] = ValueRange(
                minimum=val * (1.0 - tolerance_ratio),
                maximum=val * (1.0 + tolerance_ratio),
            )
    mpn: Optional[str] = None
    pkg_upper = package.upper() if package else ""
    for match in _MPN_TOKEN.finditer(query.upper()):
        candidate = match.group(1)
        if candidate == pkg_upper or _UNIT_TOKEN.match(candidate) or normalize_package(candidate):
            continue
        mpn = candidate
        break
    return SearchFilters(mpn=mpn, mpn_mode="exact", package=package, specifications=specifications)
