"""Deterministic checks of explicitly supplied DC logic connections and conditions."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field, fields
from math import isfinite
import re
from typing import Literal, Optional

from robo_market_service.component_alternatives import Component, catalog_component


@dataclass(frozen=True)
class LogicLevels:
    at_supply_v: float
    vil_max_v: Optional[float] = None
    vih_min_v: Optional[float] = None
    vol_max_v: Optional[float] = None
    voh_min_v: Optional[float] = None
    input_min_v: Optional[float] = None
    input_max_v: Optional[float] = None
    output_min_v: Optional[float] = None
    output_max_v: Optional[float] = None
    max_output_ma: Optional[float] = None

    def __post_init__(self) -> None:
        for item in fields(self):
            value = getattr(self, item.name)
            if value is not None and not isfinite(value):
                raise ValueError("Electrical limits must be finite")
        if self.at_supply_v <= 0 or (self.max_output_ma is not None and self.max_output_ma < 0):
            raise ValueError("Invalid supply or current limit")
        for low, high in (
            (self.vil_max_v, self.vih_min_v),
            (self.vol_max_v, self.voh_min_v),
            (self.input_min_v, self.input_max_v),
            (self.output_min_v, self.output_max_v),
        ):
            if low is not None and high is not None and low > high:
                raise ValueError("Electrical limits are reversed")
        for value, low, high in (
            (self.vil_max_v, self.input_min_v, self.input_max_v),
            (self.vih_min_v, self.input_min_v, self.input_max_v),
            (self.vol_max_v, self.output_min_v, self.output_max_v),
            (self.voh_min_v, self.output_min_v, self.output_max_v),
        ):
            if value is not None and ((low is not None and value < low) or (high is not None and value > high)):
                raise ValueError("Logic threshold lies outside its voltage envelope")


@dataclass(frozen=True)
class CircuitPart:
    ref: str
    mpn: str
    supply_v: Optional[float] = None
    levels: Optional[LogicLevels] = None

    def __post_init__(self) -> None:
        if not re.fullmatch(r"[A-Za-z0-9_-]{1,40}", self.ref) or not self.mpn.strip() or len(self.mpn) > 100:
            raise ValueError("Invalid reference or MPN")
        if self.supply_v is not None and (not isfinite(self.supply_v) or self.supply_v <= 0):
            raise ValueError("Supply must be finite and positive")


@dataclass(frozen=True)
class SignalConnection:
    source: str
    source_pin: int
    target: str
    target_pin: int
    current_ma: Optional[float] = None

    def __post_init__(self) -> None:
        if any(type(pin) is not int or pin < 1 for pin in (self.source_pin, self.target_pin)):
            raise ValueError("Pin numbers must be positive integers")
        if self.current_ma is not None and (not isfinite(self.current_ma) or self.current_ma < 0):
            raise ValueError("Current must be finite and nonnegative")


@dataclass(frozen=True)
class CircuitSpec:
    parts: list[CircuitPart]
    connections: list[SignalConnection] = field(default_factory=list)

    def __post_init__(self) -> None:
        refs = {part.ref for part in self.parts}
        if not 1 <= len(self.parts) <= 100 or len(refs) != len(self.parts) or len(self.connections) > 500:
            raise ValueError("Circuit requires unique references, 1–100 parts and at most 500 connections")
        if any(edge.source not in refs or edge.target not in refs for edge in self.connections):
            raise ValueError("Connection references an unknown circuit node")
        keys = {(e.source, e.source_pin, e.target, e.target_pin) for e in self.connections}
        if len(keys) != len(self.connections):
            raise ValueError("Duplicate connection")


@dataclass(frozen=True)
class CircuitFinding:
    code: str
    severity: Literal["error", "warning"]
    refs: tuple[str, ...]
    message: str
    sources: tuple[str, ...] = ()


@dataclass(frozen=True)
class CircuitReport:
    status: Literal["compatible", "incompatible", "unknown"]
    findings: list[CircuitFinding]
    checked_connections: int


def pin_direction(part: Component, pin: int) -> str:
    if not 1 <= pin <= len(part.pinout):
        return "invalid"
    label = part.pinout[pin - 1]
    if label in {"GND", "VCC"}:
        return "power"
    return "output" if re.fullmatch(r"\d+Y|Q\d+|SERIAL OUT", label) else "input"


def evaluate_circuit(spec: CircuitSpec) -> CircuitReport:
    findings: list[CircuitFinding] = []
    nodes = {part.ref: part for part in spec.parts}
    catalog = {part.ref: catalog_component(part.mpn) for part in spec.parts}

    def add(code: str, message: str, refs: tuple[str, ...], *, error: bool = False) -> None:
        sources = tuple(sorted({p.datasheet_url for ref in refs if (p := catalog.get(ref)) is not None}))
        findings.append(CircuitFinding(code, "error" if error else "warning", refs, message, sources))

    for node in spec.parts:
        part = catalog[node.ref]
        if part is None:
            add("unknown_part", "Order code is outside the verified catalog", (node.ref,))
        elif node.supply_v is None:
            add("missing_supply", "Actual supply voltage is required", (node.ref,))
        elif not part.min_supply_v <= node.supply_v <= part.max_supply_v:
            add("supply_range", "Supply exceeds the recommended operating range", (node.ref,), error=True)
        if node.levels is not None and node.levels.at_supply_v != node.supply_v:
            add("conditions_mismatch", "Logic limits do not describe the actual supply voltage", (node.ref,))
    if not spec.connections:
        add("no_connections", "No signal connections were supplied", tuple(nodes))

    drivers = Counter((edge.target, edge.target_pin) for edge in spec.connections)
    loads: dict[tuple[str, int], list[SignalConnection]] = defaultdict(list)
    for edge in spec.connections:
        refs = (edge.source, edge.target)
        loads[edge.source, edge.source_pin].append(edge)
        if drivers[edge.target, edge.target_pin] > 1:
            add("multiple_drivers", "More than one active driver targets the same input", refs, error=True)
        for ref, pin, expected in ((edge.source, edge.source_pin, "output"), (edge.target, edge.target_pin, "input")):
            part = catalog[ref]
            if part is not None and pin_direction(part, pin) != expected:
                add("pin_direction", f"Pin {pin} is not a valid signal {expected}", (ref,), error=True)
        source, target = nodes[edge.source], nodes[edge.target]
        a, b = source.levels, target.levels
        if a is None or b is None or a.at_supply_v != source.supply_v or b.at_supply_v != target.supply_v:
            add("missing_logic_limits", "Matching operating-point limits are required for both ends", refs)
            continue
        for code, output, input_limit, acceptable in (
            ("logic_high", a.voh_min_v, b.vih_min_v, lambda x, y: x >= y),
            ("logic_low", a.vol_max_v, b.vil_max_v, lambda x, y: x <= y),
            ("input_overvoltage", a.output_max_v, b.input_max_v, lambda x, y: x <= y),
            ("input_undervoltage", a.output_min_v, b.input_min_v, lambda x, y: x >= y),
        ):
            if output is None or input_limit is None:
                add("missing_" + code, "A required guaranteed voltage bound is missing", refs)
            elif not acceptable(output, input_limit):
                add(code, "Guaranteed output and input voltage limits conflict", refs, error=True)
    for (ref, pin), edges in loads.items():
        node = nodes[ref]
        levels = node.levels
        if levels is None or levels.at_supply_v != node.supply_v or levels.max_output_ma is None:
            add("missing_drive_limit", f"Drive current limit for pin {pin} is missing", (ref,))
            continue
        total = sum(edge.current_ma or 0 for edge in edges)
        if total > levels.max_output_ma:
            add("drive_current", f"Pin {pin} aggregate load exceeds its supplied drive limit", (ref,), error=True)
        elif any(edge.current_ma is None for edge in edges):
            add("unknown_load", f"Pin {pin} has a load without a current bound", (ref,))
    status: Literal["compatible", "incompatible", "unknown"] = "compatible"
    if any(f.severity == "error" for f in findings):
        status = "incompatible"
    elif findings:
        status = "unknown"
    return CircuitReport(status, findings, len(spec.connections))
