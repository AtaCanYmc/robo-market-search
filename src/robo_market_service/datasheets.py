"""Conservative extraction of catalog datasheet text, with line-level provenance."""

from __future__ import annotations

from dataclasses import dataclass, replace
from hashlib import sha256
import re
from typing import Literal, Optional

from robo_market_search.shared.components import CanonicalComponent, ComponentMatch, evaluate_component_match
from robo_market_search.shared.models import Product
from robo_market_service.component_alternatives import catalog_component
from robo_market_service.documents import PDFText


@dataclass(frozen=True)
class Evidence:
    field: str
    line: int
    text: str


@dataclass(frozen=True)
class ApplicationReference:
    title: str
    line: int


@dataclass(frozen=True)
class DatasheetExtraction:
    mpn: str
    source_url: str
    content_sha256: str
    status: Literal["complete", "partial", "conflict"]
    min_supply_v: Optional[float]
    max_supply_v: Optional[float]
    pinout: Optional[tuple[str, ...]]
    applications: tuple[ApplicationReference, ...]
    evidence: tuple[Evidence, ...]
    missing: tuple[str, ...]
    conflicts: tuple[str, ...]


_HEADING = re.compile(
    r"^\s*(?:(?:Table\s+)?\d+(?:[.-]\d+)*\.?\s+)?(recommended operating conditions|pin functions|pin description)\s*$", re.I
)
_MAJOR = re.compile(r"^\s*\d+(?:\.\d+)*\.?\s+[A-Za-z]")
_SUPPLY = re.compile(
    r"^\s*VCC\s+supply voltage\s+(?:74HC\d+\s+)?(\d+(?:\.\d+)?)\s+(?:[-–]|\d+(?:\.\d+)?)\s+(\d+(?:\.\d+)?)\s+V\s*$", re.I
)
_PIN = re.compile(
    r"^\s*([1-6][ABY]|Q[0-7]|GND|VCC)\s+(\d+(?:,\s*\d+)*(?:[ \t]+\d+)*)\s+(?:Input|Output|Ground|Supply|Power)", re.I
)
_APPLICATION = re.compile(
    r"^\s*(?:Figure\s+\d+[.-]\d+[.:]?\s+.+(?:schematic|circuit|application).*|\d+(?:\.\d+)+\s+Typical [Aa]pplication)\s*$",
    re.I,
)


def extract_datasheet(text: str, mpn: str, source_url: str) -> DatasheetExtraction:
    """Parse text only; a URL is provenance metadata, never a network destination.

    Only explicit recommended-condition rows and pin-function rows are accepted.
    Unsupported layouts stay partial, and extracted facts must agree with the
    reviewed catalog before being returned as complete.
    """
    part = catalog_component(mpn)
    if part is None or source_url != part.datasheet_url:
        raise ValueError("An exact catalog MPN and its manufacturer datasheet URL are required")
    if not text.strip() or len(text) > 200_000:
        raise ValueError("Datasheet text must contain 1–200000 characters")
    if not any(
        re.search(r"(?<![A-Z0-9])" + re.escape(code) + r"(?![A-Z0-9])", text.upper()) for code in (part.mpn, *part.aliases)
    ):
        raise ValueError("The selected order code is not present in the supplied text")
    section = ""
    evidence = []
    ranges = set()
    pins: dict[int, str] = {}
    applications: list[ApplicationReference] = []
    conflicts: set[str] = set()
    for number, line in enumerate(text.splitlines(), 1):
        if len(line) > 1000:
            continue
        heading = _HEADING.fullmatch(line)
        if heading:
            section = heading[1].lower()
            continue
        if _MAJOR.match(line):
            section = ""
        if _APPLICATION.fullmatch(line) and len(applications) < 50:
            applications.append(ApplicationReference(line.strip(), number))
        supply = _SUPPLY.fullmatch(line) if section == "recommended operating conditions" else None
        if supply:
            value = float(supply[1]), float(supply[2])
            if value[0] > value[1] or value != (part.min_supply_v, part.max_supply_v):
                conflicts.add("supply_range")
            ranges.add(value)
            evidence.append(Evidence("supply_range", number, line.strip()))
        pin = _PIN.match(line) if section in {"pin functions", "pin description"} else None
        if pin:
            index = int(pin[2].strip().split(",")[0].split()[0])
            label = pin[1].upper()
            if index in pins and pins[index] != label:
                conflicts.add("pinout")
            pins[index] = label
            evidence.append(Evidence("pinout", number, line.strip()))
    if len(ranges) > 1:
        conflicts.add("supply_range")
    if pins and any(not 1 <= index <= len(part.pinout) or part.pinout[index - 1] != label for index, label in pins.items()):
        conflicts.add("pinout")
    complete_pins = (
        tuple(pins[index] for index in range(1, len(part.pinout) + 1))
        if set(pins) == set(range(1, len(part.pinout) + 1))
        else None
    )
    supply_range = next(iter(ranges)) if len(ranges) == 1 and "supply_range" not in conflicts else None
    missing = tuple(
        name
        for name, absent in (
            ("supply_range", supply_range is None),
            ("pinout", complete_pins is None),
            ("application_reference", not applications),
        )
        if absent
    )
    return DatasheetExtraction(
        part.mpn,
        source_url,
        sha256(text.encode()).hexdigest(),
        "conflict" if conflicts else "partial" if missing else "complete",
        supply_range[0] if supply_range else None,
        supply_range[1] if supply_range else None,
        complete_pins if "pinout" not in conflicts else None,
        tuple(applications),
        tuple(evidence),
        missing,
        tuple(sorted(conflicts)),
    )


@dataclass(frozen=True)
class PageEvidence:
    field: str
    page: int
    line: int
    text: str


@dataclass(frozen=True)
class PDFDatasheetExtraction:
    document: PDFText
    facts: Optional[DatasheetExtraction]
    page_evidence: tuple[PageEvidence, ...]
    review_required: bool
    warnings: tuple[str, ...]


def extract_pdf_datasheet(
    content: bytes,
    mpn: str,
    source_url: str,
    *,
    pages: Optional[list[int]] = None,
    ocr: Literal["auto", "always", "never"] = "auto",
) -> PDFDatasheetExtraction:
    from robo_market_service.documents import read_pdf

    part = catalog_component(mpn)
    if part is None or source_url != part.datasheet_url:
        raise ValueError("An exact catalog MPN and its manufacturer datasheet URL are required")
    document = read_pdf(content, pages=pages, ocr=ocr)
    warnings = list(document.warnings)
    try:
        facts = extract_datasheet(document.text, mpn, source_url)
    except ValueError:
        facts = None
        warnings.append("facts_unavailable_from_extracted_text")
    locations = [(page.number, line) for page in document.pages for line, _ in enumerate(page.text.split("\n"), 1)]
    evidence = (
        tuple(PageEvidence(item.field, *locations[item.line - 1], item.text) for item in facts.evidence) if facts else ()
    )
    return PDFDatasheetExtraction(
        document, facts, evidence, document.review_required or facts is None or facts.status != "complete", tuple(warnings)
    )


def canonical_component_from_datasheet(extraction: DatasheetExtraction) -> CanonicalComponent:
    """Build a CanonicalComponent target from a verified datasheet extraction."""
    part = catalog_component(extraction.mpn)
    specs: dict[str, float] = {}
    if extraction.max_supply_v is not None and extraction.status != "conflict":
        specs["voltage_v"] = float(extraction.max_supply_v)
    return CanonicalComponent(
        identifier=f"datasheet:{extraction.mpn.strip().upper()}:{extraction.content_sha256[:12]}",
        mpn=extraction.mpn.strip().upper(),
        manufacturer=part.manufacturer if part is not None else None,
        package=part.package if part is not None else None,
        specifications=specs,
    )


def match_datasheet_offers(extraction: DatasheetExtraction, offers: list[Product]) -> list[ComponentMatch]:
    """Match candidate store offers against datasheet-extracted part metadata.

    Preserves datasheet provenance in ``evidence`` and forces ``requires_review=True``
    whenever the datasheet extraction is partial or conflicting.
    """
    target = canonical_component_from_datasheet(extraction)
    provenance = {
        "mpn": extraction.mpn,
        "status": extraction.status,
        "sha256": extraction.content_sha256,
        "source_url": extraction.source_url,
    }
    matches: list[ComponentMatch] = []
    for offer in offers:
        result = evaluate_component_match(target, offer)
        evidence = {**result.evidence, "datasheet": provenance}
        if extraction.status == "conflict":
            match_type = "ambiguous" if result.match_type == "exact" else result.match_type
            matches.append(
                replace(
                    result,
                    match_type=match_type,
                    confidence=min(result.confidence, 0.45) if match_type == "ambiguous" else result.confidence,
                    evidence=evidence,
                    requires_review=True,
                )
            )
        elif extraction.status != "complete":
            matches.append(replace(result, evidence=evidence, requires_review=True))
        else:
            matches.append(replace(result, evidence=evidence))
    return matches
