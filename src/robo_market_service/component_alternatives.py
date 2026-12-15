"""Extensible datasheet-backed component catalog and alternative part engine."""

from __future__ import annotations

from dataclasses import dataclass
import json
from math import isfinite
from pathlib import Path
import re
from threading import RLock
from typing import Any, Literal, Optional

from robo_market_search.shared.models import Product

VERIFIED_OFFER_SEARCH_LIMIT = 6

Family = str
Logic = str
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
    specifications: tuple[tuple[str, float], ...] = ()


@dataclass(frozen=True)
class Comparison:
    status: ComparisonStatus
    reference: Optional[Component] = None
    candidates: tuple[Component, ...] = ()


_TI_595 = "https://www.ti.com/lit/ds/symlink/sn74hc595.pdf"
_TI_CD595 = "https://www.ti.com/lit/ds/symlink/cd74hc595.pdf"
_TI_14 = "https://www.ti.com/lit/ds/symlink/sn74hc14.pdf"
_TI_08 = "https://www.ti.com/lit/ds/symlink/sn74hc08.pdf"
_TI_32 = "https://www.ti.com/lit/ds/symlink/sn74hc32.pdf"
_TI_LM358 = "https://www.ti.com/lit/ds/symlink/lm358.pdf"
_TI_LM1117 = "https://www.ti.com/lit/ds/symlink/lm1117.pdf"
_TI_NE555 = "https://www.ti.com/lit/ds/symlink/ne555.pdf"
_NEX_595 = "https://assets.nexperia.com/documents/data-sheet/74HC_HCT595.pdf"
_NEX_14 = "https://assets.nexperia.com/documents/data-sheet/74HC_HCT14.pdf"
_NEX_08 = "https://assets.nexperia.com/documents/data-sheet/74HC_HCT08.pdf"
_NEX_32 = "https://assets.nexperia.com/documents/data-sheet/74HC_HCT32.pdf"
_ST_LM358 = "https://www.st.com/resource/en/datasheet/lm358.pdf"
_ON_LM358 = "https://www.onsemi.com/pdf/datasheet/lm358-d.pdf"
_AMS_1117 = "https://www.advanced-monolithic.com/pdf/ds1117.pdf"
_ST_LD1117 = "https://www.st.com/resource/en/datasheet/ld1117.pdf"
_ST_NE555 = "https://www.st.com/resource/en/datasheet/ne555.pdf"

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
_PINS_LM358 = ("OUT1", "IN1-", "IN1+", "GND", "IN2+", "IN2-", "OUT2", "VCC")
_PINS_LDO_1117 = ("GND", "VOUT", "VIN")
_PINS_555 = ("GND", "TRIG", "OUT", "RESET", "CONT", "THRES", "DISCH", "VCC")

_SOIC_16 = "SOIC-16 (3.9 mm, 1.27 mm pitch)"
_SOIC_14 = "SOIC-14 (3.9 mm, 1.27 mm pitch)"
_SOIC_8 = "SOIC-8 (3.9 mm, 1.27 mm pitch)"
_PDIP_16 = "PDIP-16 (7.62 mm row spacing)"
_PDIP_8 = "PDIP-8 (7.62 mm row spacing)"
_TSSOP_16 = "TSSOP-16 (4.4 mm, 0.65 mm pitch)"
_TSSOP_14 = "TSSOP-14 (4.4 mm, 0.65 mm pitch)"
_SOT_223 = "SOT-223 (2.3 mm pitch)"

_TI = "Texas Instruments"
_NEX = "Nexperia"
_ST = "STMicroelectronics"
_ON = "onsemi"
_AMS = "Advanced Monolithic Systems"


def _hc(
    mpn: str,
    maker: str,
    package: str,
    datasheet: str,
    family: Family,
    aliases: tuple[str, ...] = (),
) -> Component:
    pins = {
        "hc595_shift_register": _PINS_595,
        "hc00_nand": _PINS_00,
        "hc08_and": _PINS_00,
        "hc32_or": _PINS_00,
    }.get(family, _PINS_14)
    return Component(mpn, maker, family, "HC", package, pins, 2, 6, datasheet, aliases)


BUILTIN_CATALOG: tuple[Component, ...] = (
    # 74HC595 / 74HCT595
    _hc("SN74HC595D", _TI, _SOIC_16, _TI_595, "hc595_shift_register", ("SN74HC595DR",)),
    _hc("CD74HC595M", _TI, _SOIC_16, _TI_CD595, "hc595_shift_register", ("CD74HC595M96",)),
    _hc("74HC595D", _NEX, _SOIC_16, _NEX_595, "hc595_shift_register", ("74HC595D,118",)),
    _hc("SN74HC595N", _TI, _PDIP_16, _TI_595, "hc595_shift_register"),
    _hc("CD74HC595E", _TI, _PDIP_16, _TI_CD595, "hc595_shift_register"),
    _hc("SN74HC595PW", _TI, _TSSOP_16, _TI_595, "hc595_shift_register", ("SN74HC595PWR",)),
    _hc("74HC595PW", _NEX, _TSSOP_16, _NEX_595, "hc595_shift_register", ("74HC595PW,118",)),
    Component("74HCT595D", _NEX, "hc595_shift_register", "HCT", _SOIC_16, _PINS_595, 4.5, 5.5, _NEX_595),
    # 74HC14 / 74HCT14
    _hc("SN74HC14D", _TI, _SOIC_14, _TI_14, "hc14_schmitt_inverter", ("SN74HC14DR",)),
    _hc("74HC14D", _NEX, _SOIC_14, _NEX_14, "hc14_schmitt_inverter", ("74HC14D,653",)),
    _hc("SN74HC14PW", _TI, _TSSOP_14, _TI_14, "hc14_schmitt_inverter", ("SN74HC14PWR",)),
    _hc("74HC14PW", _NEX, _TSSOP_14, _NEX_14, "hc14_schmitt_inverter", ("74HC14PW,118",)),
    Component("74HCT14D", _NEX, "hc14_schmitt_inverter", "HCT", _SOIC_14, _PINS_14, 4.5, 5.5, _NEX_14),
    # 74HC00
    _hc("SN74HC00D", _TI, _SOIC_14, "https://www.ti.com/lit/ds/symlink/sn74hc00.pdf", "hc00_nand", ("SN74HC00DR",)),
    _hc("74HC00D", _NEX, _SOIC_14, "https://assets.nexperia.com/documents/data-sheet/74HC_HCT00.pdf", "hc00_nand"),
    _hc("SN74HC00PW", _TI, _TSSOP_14, "https://www.ti.com/lit/ds/symlink/sn74hc00.pdf", "hc00_nand", ("SN74HC00PWR",)),
    _hc("74HC00PW", _NEX, _TSSOP_14, "https://assets.nexperia.com/documents/data-sheet/74HC_HCT00.pdf", "hc00_nand"),
    # 74HC04
    _hc("SN74HC04D", _TI, _SOIC_14, "https://www.ti.com/lit/ds/symlink/sn74hc04.pdf", "hc04_inverter", ("SN74HC04DR",)),
    _hc("74HC04D", _NEX, _SOIC_14, "https://assets.nexperia.com/documents/data-sheet/74HC_HCT04.pdf", "hc04_inverter"),
    _hc("SN74HC04PW", _TI, _TSSOP_14, "https://www.ti.com/lit/ds/symlink/sn74hc04.pdf", "hc04_inverter", ("SN74HC04PWR",)),
    _hc("74HC04PW", _NEX, _TSSOP_14, "https://assets.nexperia.com/documents/data-sheet/74HC_HCT04.pdf", "hc04_inverter"),
    # 74HC08 (Quad 2-input AND)
    _hc("SN74HC08D", _TI, _SOIC_14, _TI_08, "hc08_and", ("SN74HC08DR",)),
    _hc("74HC08D", _NEX, _SOIC_14, _NEX_08, "hc08_and"),
    _hc("SN74HC08PW", _TI, _TSSOP_14, _TI_08, "hc08_and", ("SN74HC08PWR",)),
    _hc("74HC08PW", _NEX, _TSSOP_14, _NEX_08, "hc08_and"),
    # 74HC32 (Quad 2-input OR)
    _hc("SN74HC32D", _TI, _SOIC_14, _TI_32, "hc32_or", ("SN74HC32DR",)),
    _hc("74HC32D", _NEX, _SOIC_14, _NEX_32, "hc32_or"),
    _hc("SN74HC32PW", _TI, _TSSOP_14, _TI_32, "hc32_or", ("SN74HC32PWR",)),
    _hc("74HC32PW", _NEX, _TSSOP_14, _NEX_32, "hc32_or"),
    # LM358 Dual Op-Amp
    Component("LM358DR", _TI, "lm358_dual_opamp", "ANALOG", _SOIC_8, _PINS_LM358, 3.0, 32.0, _TI_LM358, ("LM358D",)),
    Component("LM358DT", _ST, "lm358_dual_opamp", "ANALOG", _SOIC_8, _PINS_LM358, 3.0, 32.0, _ST_LM358),
    Component("LM358DG", _ON, "lm358_dual_opamp", "ANALOG", _SOIC_8, _PINS_LM358, 3.0, 32.0, _ON_LM358),
    Component("LM358P", _TI, "lm358_dual_opamp", "ANALOG", _PDIP_8, _PINS_LM358, 3.0, 32.0, _TI_LM358),
    Component("LM358N", _ST, "lm358_dual_opamp", "ANALOG", _PDIP_8, _PINS_LM358, 3.0, 32.0, _ST_LM358),
    # 3.3V LDO Regulators (SOT-223)
    Component("AMS1117-3.3", _AMS, "ldo_3v3_sot223", "LDO", _SOT_223, _PINS_LDO_1117, 4.75, 12.0, _AMS_1117),
    Component(
        "LM1117IMPX-3.3",
        _TI,
        "ldo_3v3_sot223",
        "LDO",
        _SOT_223,
        _PINS_LDO_1117,
        4.75,
        15.0,
        _TI_LM1117,
        ("LM1117IMP-3.3",),
    ),
    Component(
        "LD1117S33TR",
        _ST,
        "ldo_3v3_sot223",
        "LDO",
        _SOT_223,
        _PINS_LDO_1117,
        4.75,
        15.0,
        _ST_LD1117,
        ("LD1117S33",),
    ),
    # NE555 Precision Timer
    Component("NE555DR", _TI, "ne555_timer", "TIMER", _SOIC_8, _PINS_555, 4.5, 16.0, _TI_NE555, ("NE555D",)),
    Component("NE555DT", _ST, "ne555_timer", "TIMER", _SOIC_8, _PINS_555, 4.5, 16.0, _ST_NE555),
    Component("NE555P", _TI, "ne555_timer", "TIMER", _PDIP_8, _PINS_555, 4.5, 16.0, _TI_NE555),
    Component("NE555N", _ST, "ne555_timer", "TIMER", _PDIP_8, _PINS_555, 4.5, 16.0, _ST_NE555),
)

_FAMILY_CODE = re.compile(
    r"(?<![A-Z0-9])(?:[A-Z]{1,4})?74(?:AHCT|HCT|HCS|AHC|HC|LVC|LV|LS|ACT|AC)(?:595|14|00|04|08|32)[A-Z0-9]*(?:,\d+)?",
    re.ASCII,
)
_PACKAGE = re.compile(r"\b(PDIP|DIP|SOIC|SOP|TSSOP|SSOP|QFN|VQFN|DHVQFN|DFN|MSOP|SOT|SO)[ -]?(\d+)?\b")
_ASSEMBLY = re.compile(r"\b(MOD[ÜU]L(?:E|Ü)?|BREAKOUT|ADAPT[ÖO]R|ADAPTER|PCB|BOARD|KARTI?)\b")


def _validate_component(component: Component) -> None:
    if not component.mpn.strip() or not component.manufacturer.strip() or not component.family.strip():
        raise ValueError("Component mpn, manufacturer, and family must be non-empty")
    if not component.package.strip() or not component.pinout:
        raise ValueError("Component package and pinout must be non-empty")
    if not (isfinite(component.min_supply_v) and isfinite(component.max_supply_v)):
        raise ValueError("Supply voltage bounds must be finite")
    if component.min_supply_v <= 0 or component.min_supply_v > component.max_supply_v:
        raise ValueError("Supply voltage bounds must satisfy 0 < min_supply_v <= max_supply_v")
    if not component.datasheet_url.startswith("https://"):
        raise ValueError("Component datasheet_url must be an https:// URL")


class ComponentCatalog:
    """Thread-safe, dynamically extensible datasheet-backed component registry."""

    def __init__(self, initial: tuple[Component, ...] = ()) -> None:
        self._lock = RLock()
        self._items: list[Component] = []
        self._by_code: dict[str, Component] = {}
        self._code_regex: re.Pattern[str] = re.compile(r"(?!x)x")
        for item in initial:
            self.register(item)

    def _rebuild_index(self) -> None:
        self._by_code = {identifier.strip().upper(): part for part in self._items for identifier in (part.mpn, *part.aliases)}
        if not self._by_code:
            self._code_regex = re.compile(r"(?!x)x")
            return
        self._code_regex = re.compile(
            r"(?<![A-Z0-9_/-])("
            + "|".join(re.escape(code) for code in sorted(self._by_code, key=len, reverse=True))
            + r")(?![A-Z0-9_/-]|,\d)",
            re.ASCII,
        )

    def register(self, component: Component) -> None:
        _validate_component(component)
        codes = [code.strip().upper() for code in (component.mpn, *component.aliases)]
        with self._lock:
            for code in codes:
                if code in self._by_code:
                    raise ValueError(f"Component code '{code}' is already registered")
            self._items.append(component)
            self._rebuild_index()

    def unregister(self, mpn: str) -> bool:
        key = mpn.strip().upper()
        with self._lock:
            before = len(self._items)
            self._items = [item for item in self._items if item.mpn.strip().upper() != key]
            if len(self._items) == before:
                return False
            self._rebuild_index()
            return True

    def load_json(self, path: Path | str) -> int:
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            raise ValueError("Catalog JSON must be a list of component objects")
        parsed: list[Component] = []
        for entry in raw:
            if not isinstance(entry, dict):
                raise ValueError("Each catalog entry must be a JSON object")
            specs_raw: dict[str, Any] = entry.get("specifications") or {}
            specs = tuple(sorted((str(k), float(v)) for k, v in specs_raw.items()))
            comp = Component(
                mpn=str(entry["mpn"]),
                manufacturer=str(entry["manufacturer"]),
                family=str(entry["family"]),
                logic=str(entry.get("logic", "GENERIC")),
                package=str(entry["package"]),
                pinout=tuple(str(p) for p in entry["pinout"]),
                min_supply_v=float(entry["min_supply_v"]),
                max_supply_v=float(entry["max_supply_v"]),
                datasheet_url=str(entry["datasheet_url"]),
                aliases=tuple(str(a) for a in entry.get("aliases", ())),
                specifications=specs,
            )
            _validate_component(comp)
            parsed.append(comp)
        with self._lock:
            existing_codes = set(self._by_code)
            for comp in parsed:
                for code in (comp.mpn, *comp.aliases):
                    upper = code.strip().upper()
                    if upper in existing_codes:
                        raise ValueError(f"Component code '{upper}' is already registered")
                    existing_codes.add(upper)
            self._items.extend(parsed)
            self._rebuild_index()
        return len(parsed)

    def components(self) -> tuple[Component, ...]:
        with self._lock:
            return tuple(self._items)

    def families(self) -> list[str]:
        with self._lock:
            return sorted({item.family for item in self._items})

    def lookup(self, code: str) -> Optional[Component]:
        with self._lock:
            return self._by_code.get(code.strip().upper())

    def _components_in(self, text: str) -> set[Component]:
        with self._lock:
            return {self._by_code[match[1]] for match in self._code_regex.finditer(text.upper())}

    def _has_unresolved_code(self, text: str) -> bool:
        upper = text.upper()
        with self._lock:
            recognized_spans = {match.span(1) for match in self._code_regex.finditer(upper)}
        return any(match.span() not in recognized_spans for match in _FAMILY_CODE.finditer(upper))

    def matches_listing(self, part: Component, title: str, sku: Optional[str] = None) -> bool:
        """Require agreement between a recognized order code and the listing text."""
        if _ASSEMBLY.search(title.upper()) or self._has_unresolved_code(title) or not _package_matches(title, part):
            return False
        title_parts = self._components_in(title)
        if sku:
            sku_part = self.lookup(sku)
            if sku_part is not None:
                return sku_part == part and (not title_parts or title_parts == {part})
        return title_parts == {part}

    def compare(
        self,
        identifier: str,
        supply_v: Optional[float],
        *,
        extra_candidates: tuple[Component, ...] = (),
    ) -> Comparison:
        matches = self._components_in(identifier)
        if not matches:
            return Comparison("unknown_part")
        if len(matches) > 1 or self._has_unresolved_code(identifier) or _ASSEMBLY.search(identifier.upper()):
            return Comparison("ambiguous_part")
        reference = next(iter(matches))
        if not _package_matches(identifier, reference):
            return Comparison("ambiguous_part")
        if supply_v is not None and not reference.min_supply_v <= supply_v <= reference.max_supply_v:
            return Comparison("voltage_outside_reference", reference)

        low = reference.min_supply_v if supply_v is None else supply_v
        high = reference.max_supply_v if supply_v is None else supply_v
        with self._lock:
            pool = list(self._items)
            for item in extra_candidates:
                if item not in pool:
                    pool.append(item)
            candidates = tuple(
                candidate
                for candidate in pool
                if candidate != reference
                and candidate.family == reference.family
                and candidate.logic == reference.logic
                and candidate.package == reference.package
                and candidate.pinout == reference.pinout
                and candidate.min_supply_v <= low <= high <= candidate.max_supply_v
            )
        return Comparison("matched" if candidates else "no_match", reference, candidates)


def _package_matches(text: str, part: Component) -> bool:
    package = part.package.split(" ", 1)[0]
    pkg_type = package.split("-", 1)[0]
    text = text.upper()
    for found_type, count in _PACKAGE.findall(text):
        normalized = {"DIP": "PDIP", "SO": "SOIC"}.get(found_type, found_type)
        if normalized != pkg_type:
            return False
        if normalized != "SOT" and count and int(count) != len(part.pinout):
            return False
        if normalized == "SOT" and count and f"SOT-{count}" != package:
            return False
    return not (package.startswith("SOIC") and re.search(r"\b(?:WIDE|GENİŞ|(?:7[.,]5|5[.,]3)\s*MM)\b", text))


default_catalog = ComponentCatalog(BUILTIN_CATALOG)
CATALOG = BUILTIN_CATALOG


def register_component(component: Component) -> None:
    default_catalog.register(component)


def unregister_component(mpn: str) -> bool:
    return default_catalog.unregister(mpn)


def load_catalog_json(path: Path | str) -> int:
    return default_catalog.load_json(path)


def matches_listing(part: Component, title: str, sku: Optional[str] = None) -> bool:
    return default_catalog.matches_listing(part, title, sku)


def catalog_component(code: str) -> Optional[Component]:
    """Look up one exact order code or documented alias."""
    return default_catalog.lookup(code)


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
    extra = CATALOG if CATALOG is not BUILTIN_CATALOG else ()
    return default_catalog.compare(identifier, supply_v, extra_candidates=extra)
