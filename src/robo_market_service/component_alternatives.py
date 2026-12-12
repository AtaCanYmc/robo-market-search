"""Datasheet-backed comparisons for specific orderable logic ICs."""

from dataclasses import dataclass
from math import isfinite
import re
from typing import Literal, Optional

from robo_market_search.shared.models import Product

VERIFIED_OFFER_SEARCH_LIMIT = 6

Family = Literal["hc595_shift_register", "hc14_schmitt_inverter", "hc00_nand", "hc04_inverter"]
Logic = Literal["HC", "HCT"]
ComparisonStatus = Literal["matched", "unknown_part", "ambiguous_part", "voltage_outside_reference", "no_match"]


@dataclass(frozen=True)
class Component:
    mpn: str
    manufacturer: str
    family: Family
    logic: Logic
    package: str
    pinout: tuple[str, ...]
    min_supply_v: float
    max_supply_v: float
    datasheet_url: str
    aliases: tuple[str, ...] = ()


@dataclass(frozen=True)
class Comparison:
    status: ComparisonStatus
    reference: Optional[Component] = None
    candidates: tuple[Component, ...] = ()


_TI_595 = "https://www.ti.com/lit/ds/symlink/sn74hc595.pdf"
_TI_CD595 = "https://www.ti.com/lit/ds/symlink/cd74hc595.pdf"
_TI_14 = "https://www.ti.com/lit/ds/symlink/sn74hc14.pdf"
_NEX_595 = "https://assets.nexperia.com/documents/data-sheet/74HC_HCT595.pdf"
_NEX_14 = "https://assets.nexperia.com/documents/data-sheet/74HC_HCT14.pdf"

_PINS_595 = (
    "Q1",
    "Q2",
    "Q3",
    "Q4",
    "Q5",
    "Q6",
    "Q7",
    "GND",
    "SERIAL OUT",
    "/RESET",
    "SHIFT CLOCK",
    "LATCH CLOCK",
    "/OUTPUT ENABLE",
    "SERIAL IN",
    "Q0",
    "VCC",
)
_PINS_00 = ("1A", "1B", "1Y", "2A", "2B", "2Y", "GND", "3Y", "3A", "3B", "4Y", "4A", "4B", "VCC")
_PINS_14 = ("1A", "1Y", "2A", "2Y", "3A", "3Y", "GND", "4Y", "4A", "5Y", "5A", "6Y", "6A", "VCC")
_SOIC_16 = "SOIC-16 (3.9 mm, 1.27 mm pitch)"
_SOIC_14 = "SOIC-14 (3.9 mm, 1.27 mm pitch)"
_PDIP_16 = "PDIP-16 (7.62 mm row spacing)"
_TSSOP_16 = "TSSOP-16 (4.4 mm, 0.65 mm pitch)"
_TSSOP_14 = "TSSOP-14 (4.4 mm, 0.65 mm pitch)"
_TI = "Texas Instruments"
_NEX = "Nexperia"


def _hc(
    mpn: str,
    maker: str,
    package: str,
    datasheet: str,
    family: Family,
    aliases: tuple[str, ...] = (),
) -> Component:
    pins = {"hc595_shift_register": _PINS_595, "hc00_nand": _PINS_00}.get(family, _PINS_14)
    return Component(mpn, maker, family, "HC", package, pins, 2, 6, datasheet, aliases)


CATALOG = (
    _hc("SN74HC595D", _TI, _SOIC_16, _TI_595, "hc595_shift_register", ("SN74HC595DR",)),
    _hc("CD74HC595M", _TI, _SOIC_16, _TI_CD595, "hc595_shift_register", ("CD74HC595M96",)),
    _hc("74HC595D", _NEX, _SOIC_16, _NEX_595, "hc595_shift_register", ("74HC595D,118",)),
    _hc("SN74HC595N", _TI, _PDIP_16, _TI_595, "hc595_shift_register"),
    _hc("CD74HC595E", _TI, _PDIP_16, _TI_CD595, "hc595_shift_register"),
    _hc("SN74HC595PW", _TI, _TSSOP_16, _TI_595, "hc595_shift_register", ("SN74HC595PWR",)),
    _hc("74HC595PW", _NEX, _TSSOP_16, _NEX_595, "hc595_shift_register", ("74HC595PW,118",)),
    _hc("SN74HC14D", _TI, _SOIC_14, _TI_14, "hc14_schmitt_inverter", ("SN74HC14DR",)),
    _hc("74HC14D", _NEX, _SOIC_14, _NEX_14, "hc14_schmitt_inverter", ("74HC14D,653",)),
    _hc("SN74HC14PW", _TI, _TSSOP_14, _TI_14, "hc14_schmitt_inverter", ("SN74HC14PWR",)),
    _hc("74HC14PW", _NEX, _TSSOP_14, _NEX_14, "hc14_schmitt_inverter", ("74HC14PW,118",)),
    Component("74HCT595D", _NEX, "hc595_shift_register", "HCT", _SOIC_16, _PINS_595, 4.5, 5.5, _NEX_595),
    Component("74HCT14D", _NEX, "hc14_schmitt_inverter", "HCT", _SOIC_14, _PINS_14, 4.5, 5.5, _NEX_14),
    _hc("SN74HC00D", _TI, _SOIC_14, "https://www.ti.com/lit/ds/symlink/sn74hc00.pdf", "hc00_nand", ("SN74HC00DR",)),
    _hc("74HC00D", _NEX, _SOIC_14, "https://assets.nexperia.com/documents/data-sheet/74HC_HCT00.pdf", "hc00_nand"),
    _hc("SN74HC00PW", _TI, _TSSOP_14, "https://www.ti.com/lit/ds/symlink/sn74hc00.pdf", "hc00_nand", ("SN74HC00PWR",)),
    _hc("74HC00PW", _NEX, _TSSOP_14, "https://assets.nexperia.com/documents/data-sheet/74HC_HCT00.pdf", "hc00_nand"),
    _hc("SN74HC04D", _TI, _SOIC_14, "https://www.ti.com/lit/ds/symlink/sn74hc04.pdf", "hc04_inverter", ("SN74HC04DR",)),
    _hc("74HC04D", _NEX, _SOIC_14, "https://assets.nexperia.com/documents/data-sheet/74HC_HCT04.pdf", "hc04_inverter"),
    _hc("SN74HC04PW", _TI, _TSSOP_14, "https://www.ti.com/lit/ds/symlink/sn74hc04.pdf", "hc04_inverter", ("SN74HC04PWR",)),
    _hc("74HC04PW", _NEX, _TSSOP_14, "https://assets.nexperia.com/documents/data-sheet/74HC_HCT04.pdf", "hc04_inverter"),
)

_BY_CODE = {identifier: part for part in CATALOG for identifier in (part.mpn, *part.aliases)}
_CODE = re.compile(
    r"(?<![A-Z0-9_/-])("
    + "|".join(re.escape(code) for code in sorted(_BY_CODE, key=len, reverse=True))
    + r")(?![A-Z0-9_/-]|,\d)",
    re.ASCII,
)
_FAMILY_CODE = re.compile(
    r"(?<![A-Z0-9])(?:[A-Z]{1,4})?74(?:AHCT|HCT|HCS|AHC|HC|LVC|LV|LS|ACT|AC)(?:595|14|00|04)[A-Z0-9]*(?:,\d+)?",
    re.ASCII,
)
_PACKAGE = re.compile(r"\b(PDIP|DIP|SOIC|SOP|TSSOP|SSOP|QFN|VQFN|DHVQFN|DFN|MSOP|SO)[ -]?(\d+)?\b")
_ASSEMBLY = re.compile(r"\b(MOD[ÜU]L(?:E|Ü)?|BREAKOUT|ADAPT[ÖO]R|ADAPTER|PCB|BOARD|KARTI?)\b")


def _components_in(text: str) -> set[Component]:
    return {_BY_CODE[match[1]] for match in _CODE.finditer(text.upper())}


def _has_unresolved_code(text: str) -> bool:
    upper = text.upper()
    recognized_spans = {match.span(1) for match in _CODE.finditer(upper)}
    return any(match.span() not in recognized_spans for match in _FAMILY_CODE.finditer(upper))


def _package_matches(text: str, part: Component) -> bool:
    package = part.package.split(" ", 1)[0]
    text = text.upper()
    for package_type, count in _PACKAGE.findall(text):
        normalized = {"DIP": "PDIP", "SO": "SOIC"}.get(package_type, package_type)
        if normalized != package.split("-", 1)[0] or (count and int(count) != len(part.pinout)):
            return False
    return not (package.startswith("SOIC") and re.search(r"\b(?:WIDE|GENİŞ|(?:7[.,]5|5[.,]3)\s*MM)\b", text))


def matches_listing(part: Component, title: str, sku: Optional[str] = None) -> bool:
    """Require agreement between a recognized order code and the listing text."""
    if _ASSEMBLY.search(title.upper()) or _has_unresolved_code(title) or not _package_matches(title, part):
        return False
    title_parts = _components_in(title)
    if sku and sku.strip().upper() in _BY_CODE:
        return _BY_CODE[sku.strip().upper()] == part and (not title_parts or title_parts == {part})
    return title_parts == {part}


def catalog_component(code: str) -> Optional[Component]:
    """Look up one exact order code or documented alias."""
    return _BY_CODE.get(code.strip().upper())


def is_verified_offer(component: Component, product: Product, *, quantity: int) -> bool:
    return (
        product.in_stock is True
        and product.stock_confirmed
        and (product.stock_quantity if product.stock_quantity is not None else 1) >= quantity
        and product.currency.upper() in {"TRY", "TL"}
        and isfinite(product.price)
        and round(product.price, 2) > 0
        and product.url.startswith(("http://", "https://"))
        and matches_listing(component, product.name, getattr(product, "sku", None))
    )


def compare_components(identifier: str, supply_v: Optional[float]) -> Comparison:
    matches = _components_in(identifier)
    if not matches:
        return Comparison("unknown_part")
    if len(matches) > 1 or _has_unresolved_code(identifier) or _ASSEMBLY.search(identifier.upper()):
        return Comparison("ambiguous_part")
    reference = next(iter(matches))
    if not _package_matches(identifier, reference):
        return Comparison("ambiguous_part")
    if supply_v is not None and not reference.min_supply_v <= supply_v <= reference.max_supply_v:
        return Comparison("voltage_outside_reference", reference)

    low = reference.min_supply_v if supply_v is None else supply_v
    high = reference.max_supply_v if supply_v is None else supply_v
    candidates = tuple(
        candidate
        for candidate in CATALOG
        if candidate != reference
        and candidate.family == reference.family
        and candidate.logic == reference.logic
        and candidate.package == reference.package
        and candidate.pinout == reference.pinout
        and candidate.min_supply_v <= low <= high <= candidate.max_supply_v
    )
    return Comparison("matched" if candidates else "no_match", reference, candidates)
