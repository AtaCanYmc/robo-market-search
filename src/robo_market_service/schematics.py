"""Reviewable nets from bounded orthogonal raster schematics and explicit pin labels."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, replace
from hashlib import sha256
from math import hypot
import re
from typing import TYPE_CHECKING, Literal, Optional

from robo_market_service.circuit import CircuitPart, CircuitSpec, SignalConnection, pin_direction
from robo_market_service.component_alternatives import catalog_component
from robo_market_service.documents import PDF_DPI, DocumentError, OCRToken, load_image, ocr_image, render_pdf_page

if TYPE_CHECKING:
    from PIL.Image import Image


@dataclass(frozen=True)
class ImageRegion:
    left: int
    top: int
    width: int
    height: int

    def __post_init__(self) -> None:
        if (
            any(type(v) is not int for v in (self.left, self.top, self.width, self.height))
            or min(self.left, self.top) < 0
            or min(self.width, self.height) < 1
        ):
            raise ValueError("Invalid image region")


@dataclass(frozen=True)
class PinAnchor:
    ref: str
    pin: int
    x: int
    y: int

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_-]{0,39}", self.ref) or type(self.pin) is not int or not 1 <= self.pin <= 256:
            raise ValueError("Invalid pin reference")
        if type(self.x) is not int or type(self.y) is not int or min(self.x, self.y) < 0:
            raise ValueError("Invalid pin position")


@dataclass(frozen=True)
class WireSegment:
    axis: Literal["h", "v"]
    fixed: int
    start: int
    end: int
    thickness: int


@dataclass(frozen=True)
class ObservedPin:
    ref: str
    pin: int
    x: int
    y: int
    origin: Literal["anchor", "ocr"]
    confidence: Optional[float] = None


@dataclass(frozen=True)
class NetCandidate:
    pins: tuple[ObservedPin, ...]
    segments: tuple[WireSegment, ...]


@dataclass(frozen=True)
class SchematicExtraction:
    content_sha256: str
    width: int
    height: int
    status: Literal["review_required", "partial"]
    nets: tuple[NetCandidate, ...]
    unassigned_pins: tuple[ObservedPin, ...]
    warnings: tuple[str, ...]
    tokens: tuple[OCRToken, ...]
    source_pdf_sha256: Optional[str] = None
    page_number: Optional[int] = None
    dpi: Optional[int] = None


def _segments(image: Image, axis: Literal["h", "v"]) -> list[WireSegment]:
    width, height = image.size
    pixels = image.tobytes()
    runs: list[tuple[int, int, int]] = []
    for fixed in range(height if axis == "h" else width):
        beginning = None
        for moving in range((width if axis == "h" else height) + 1):
            index = fixed * width + moving if axis == "h" else moving * width + fixed
            black = moving < (width if axis == "h" else height) and pixels[index] < 128
            if black and beginning is None:
                beginning = moving
            elif not black and beginning is not None:
                if moving - beginning >= 16:
                    runs.append((fixed, beginning, moving - 1))
                beginning = None
        if len(runs) > 20_000:
            raise DocumentError("Too many wire fragments; crop the schematic or mask symbol bodies")
    clusters: list[list[int]] = []
    recent: list[int] = []
    for fixed, start, end in runs:
        recent = [i for i in recent if clusters[i][1] >= fixed - 1]
        matched = next((i for i in recent if abs(clusters[i][2] - start) <= 3 and abs(clusters[i][3] - end) <= 3), None)
        if matched is None:
            clusters.append([fixed, fixed, start, end])
            recent.append(len(clusters) - 1)
        else:
            clusters[matched][1] = fixed
    return [
        WireSegment(axis, (low + high) // 2, start, end, high - low + 1)
        for low, high, start, end in clusters
        if high - low < 8
    ]


def _has_dot(image: Image, x: int, y: int, thickness: int) -> bool:
    radius = max(4, thickness * 2 + 1)
    values = []
    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            if dx * dx + dy * dy <= radius * radius and 0 <= x + dx < image.width and 0 <= y + dy < image.height:
                values.append(image.getpixel((x + dx, y + dy)) < 128)
    return bool(values) and sum(values) / len(values) >= 0.68


def _distance(x: int, y: int, segment: WireSegment) -> float:
    moving, fixed = (x, y) if segment.axis == "h" else (y, x)
    return hypot(fixed - segment.fixed, max(segment.start - moving, 0, moving - segment.end))


def extract_schematic(
    content: bytes,
    *,
    anchors: Optional[list[PinAnchor]] = None,
    symbol_masks: Optional[list[ImageRegion]] = None,
    use_ocr: bool = True,
) -> SchematicExtraction:
    image = load_image(content)
    from PIL import ImageDraw

    anchors, symbol_masks = anchors or [], symbol_masks or []
    if len(anchors) > 200 or len(symbol_masks) > 100 or len({(p.ref, p.pin) for p in anchors}) != len(anchors):
        raise ValueError("At most 200 unique pin anchors and 100 symbol masks are allowed")
    for p in anchors:
        if p.x >= image.width or p.y >= image.height:
            raise ValueError("Pin anchor lies outside the image")
    for region in symbol_masks:
        if region.left + region.width > image.width or region.top + region.height > image.height:
            raise ValueError("Symbol mask lies outside the image")
    tokens = ocr_image(content, sparse=True).tokens if use_ocr else ()
    warnings = ["review_before_circuit_import"]
    if not symbol_masks:
        warnings.append("symbol_bodies_not_masked")
    gray = image.convert("L")
    draw = ImageDraw.Draw(gray)
    for token in tokens:
        draw.rectangle((token.left, token.top, token.left + token.width - 1, token.top + token.height - 1), fill=255)
    for region in symbol_masks:
        draw.rectangle((region.left, region.top, region.left + region.width - 1, region.top + region.height - 1), fill=255)
    segments = _segments(gray, "h") + _segments(gray, "v")
    if len(segments) > 1000:
        raise DocumentError("Too many segments; crop or simplify the schematic")
    parent = list(range(len(segments)))

    def root(i: int) -> int:
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, a in enumerate(segments):
        if a.axis != "h":
            continue
        for j, b in enumerate(segments):
            if b.axis != "v" or not a.start <= b.fixed <= a.end or not b.start <= a.fixed <= b.end:
                continue
            endpoint = min(abs(a.start - b.fixed), abs(a.end - b.fixed), abs(b.start - a.fixed), abs(b.end - a.fixed)) <= 3
            if endpoint or _has_dot(gray, b.fixed, a.fixed, max(a.thickness, b.thickness)):
                parent[root(i)] = root(j)
            else:
                warnings.append(f"undotted_crossing:{b.fixed},{a.fixed}")
                if len(warnings) > 2000:
                    raise DocumentError("Too many ambiguous crossings; crop the schematic")
    observed = [(ObservedPin(p.ref, p.pin, p.x, p.y, "anchor"), 8.0) for p in anchors]
    explicit = {(p.ref.upper(), p.pin) for p in anchors}
    auto: list[ObservedPin] = []
    for token in tokens:
        match = re.fullmatch(r"([URQJ]\d{1,3})[.:](\d{1,3})", token.text.upper())
        if match and (match[1], int(match[2])) not in explicit:
            if token.confidence < 60 or not 1 <= int(match[2]) <= 256:
                warnings.append("low_confidence_pin_label")
                continue
            auto.append(
                ObservedPin(
                    match[1],
                    int(match[2]),
                    token.left + token.width // 2,
                    token.top + token.height + 6,
                    "ocr",
                    token.confidence,
                )
            )
    if len(auto) + len(anchors) > 200:
        raise DocumentError("Schematic pin observation limit exceeded")
    duplicates = {(p.ref, p.pin) for p in auto if sum(other.ref == p.ref and other.pin == p.pin for other in auto) > 1}
    observed.extend((p, 32.0) for p in auto if (p.ref, p.pin) not in duplicates)
    if duplicates:
        warnings.append("duplicate_ocr_pin_labels")
    groups: dict[int, list[ObservedPin]] = defaultdict(list)
    unassigned: list[ObservedPin] = []
    for pin, maximum in observed:
        distances = sorted((_distance(pin.x, pin.y, segment), i) for i, segment in enumerate(segments))
        if not distances or distances[0][0] > maximum:
            unassigned.append(pin)
            continue
        nearest = distances[0][0]
        roots = {root(i) for distance, i in distances if distance <= nearest + 2}
        if len(roots) != 1:
            warnings.append(f"ambiguous_pin:{pin.ref}.{pin.pin}")
            unassigned.append(pin)
        else:
            groups[roots.pop()].append(pin)
    nets = []
    for group, pins in groups.items():
        if len(pins) < 2:
            unassigned.extend(pins)
        else:
            nets.append(NetCandidate(tuple(pins), tuple(segment for i, segment in enumerate(segments) if root(i) == group)))
    if not segments:
        warnings.append("no_orthogonal_wires")
    if unassigned:
        warnings.append("unassigned_pins")
    return SchematicExtraction(
        sha256(content).hexdigest(),
        image.width,
        image.height,
        "review_required" if nets else "partial",
        tuple(nets),
        tuple(unassigned),
        tuple(dict.fromkeys(warnings)),
        tuple(tokens),
    )


def extract_pdf_schematic(
    content: bytes,
    page: int,
    *,
    anchors: Optional[list[PinAnchor]] = None,
    symbol_masks: Optional[list[ImageRegion]] = None,
    use_ocr: bool = True,
) -> SchematicExtraction:
    result = extract_schematic(render_pdf_page(content, page), anchors=anchors, symbol_masks=symbol_masks, use_ocr=use_ocr)
    return replace(result, source_pdf_sha256=sha256(content).hexdigest(), page_number=page, dpi=PDF_DPI)


def circuit_from_review(extraction: SchematicExtraction, parts: list[CircuitPart], accepted_nets: list[int]) -> CircuitSpec:
    """Only an explicit selection can turn image proposals into input-only circuit checks."""
    if (
        not accepted_nets
        or len(accepted_nets) != len(set(accepted_nets))
        or any(type(i) is not int or not 0 <= i < len(extraction.nets) for i in accepted_nets)
    ):
        raise ValueError("Select unique zero-based net indices explicitly")
    nodes = {p.ref: p for p in parts}
    if len(nodes) != len(parts):
        raise ValueError("Duplicate circuit references")
    connections: list[SignalConnection] = []
    for index in accepted_nets:
        pins = extraction.nets[index].pins
        if len({(p.ref, p.pin) for p in pins}) != len(pins):
            raise ValueError("A reviewed net contains duplicate pins")
        drivers = []
        receivers = []
        for pin in pins:
            if pin.ref not in nodes or not (part := catalog_component(nodes[pin.ref].mpn)):
                raise ValueError("Every reviewed pin requires a known catalog part")
            kind = pin_direction(part, pin.pin)
            if kind == "output":
                drivers.append(pin)
            elif kind == "input":
                receivers.append(pin)
            else:
                raise ValueError("Power or invalid pins cannot be imported as signal nets")
        if len(drivers) != 1 or not receivers:
            raise ValueError("A signal net requires exactly one driver and at least one input")
        driver = drivers[0]
        connections.extend(SignalConnection(driver.ref, driver.pin, pin.ref, pin.pin) for pin in receivers)
    return CircuitSpec(parts, connections)
