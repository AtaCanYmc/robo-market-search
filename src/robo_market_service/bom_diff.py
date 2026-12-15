"""Order-independent, reference-aware BOM revision diffing."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal, Optional


@dataclass(frozen=True)
class BomLine:
    """Single BOM line item for revision comparison."""

    name: str
    quantity: int = 1
    mpn: Optional[str] = None
    manufacturer: Optional[str] = None
    package: Optional[str] = None
    reference: Optional[str] = None
    preferred_store: Optional[str] = None
    unit_price: Optional[float] = None

    def __post_init__(self) -> None:
        if type(self.quantity) is not int or self.quantity < 1:
            raise ValueError("BOM line quantity must be a positive integer")
        if not self.name or not self.name.strip():
            raise ValueError("BOM line name cannot be empty")


@dataclass(frozen=True)
class BomFieldChange:
    field: str
    before: Any
    after: Any


@dataclass(frozen=True)
class BomLineDiff:
    status: Literal["added", "removed", "changed", "unchanged"]
    key: str
    before: Optional[BomLine] = None
    after: Optional[BomLine] = None
    changes: list[BomFieldChange] = field(default_factory=list)
    quantity_delta: int = 0


@dataclass(frozen=True)
class BomDiffReport:
    base_version: str
    target_version: str
    added: list[BomLineDiff]
    removed: list[BomLineDiff]
    changed: list[BomLineDiff]
    unchanged_count: int
    total_quantity_delta: int
    estimated_cost_delta: Optional[float]
    ambiguous_keys: list[str] = field(default_factory=list)


def line_key(line: BomLine) -> str:
    """Derive a stable identity key preferring EDA reference, then MPN, then normalized name."""
    if line.reference and line.reference.strip():
        return f"ref:{line.reference.strip().upper()}"
    if line.mpn and line.mpn.strip():
        return f"mpn:{line.mpn.strip().upper()}"
    return f"name:{' '.join(line.name.lower().split())}"


def _index_lines(lines: list[BomLine]) -> tuple[dict[str, BomLine], set[str]]:
    indexed: dict[str, BomLine] = {}
    duplicates: set[str] = set()
    for line in lines:
        key = line_key(line)
        if key in indexed:
            duplicates.add(key)
        indexed[key] = line
    return indexed, duplicates


def _compare_fields(before: BomLine, after: BomLine) -> list[BomFieldChange]:
    changes: list[BomFieldChange] = []
    for attr in ("name", "quantity", "mpn", "manufacturer", "package", "preferred_store", "unit_price"):
        old_val = getattr(before, attr)
        new_val = getattr(after, attr)
        if old_val != new_val:
            changes.append(BomFieldChange(field=attr, before=old_val, after=new_val))
    return changes


def diff_bom_revisions(
    base_lines: list[BomLine],
    target_lines: list[BomLine],
    *,
    base_version: str = "v1",
    target_version: str = "v2",
) -> BomDiffReport:
    """Compare two BOM revisions without false positives from row reordering."""
    base_map, base_dups = _index_lines(base_lines)
    target_map, target_dups = _index_lines(target_lines)
    ambiguous_keys = sorted(base_dups | target_dups)

    added: list[BomLineDiff] = []
    removed: list[BomLineDiff] = []
    changed: list[BomLineDiff] = []
    unchanged_count = 0
    total_quantity_delta = 0
    cost_delta = 0.0
    all_prices_known = True

    all_keys = sorted(set(base_map) | set(target_map))
    for key in all_keys:
        before = base_map.get(key)
        after = target_map.get(key)
        if before is None and after is not None:
            added.append(BomLineDiff(status="added", key=key, after=after, quantity_delta=after.quantity))
            total_quantity_delta += after.quantity
            if after.unit_price is None:
                all_prices_known = False
            else:
                cost_delta += after.unit_price * after.quantity
        elif before is not None and after is None:
            removed.append(BomLineDiff(status="removed", key=key, before=before, quantity_delta=-before.quantity))
            total_quantity_delta -= before.quantity
            if before.unit_price is None:
                all_prices_known = False
            else:
                cost_delta -= before.unit_price * before.quantity
        elif before is not None and after is not None:
            field_changes = _compare_fields(before, after)
            qty_delta = after.quantity - before.quantity
            if field_changes:
                changed.append(
                    BomLineDiff(
                        status="changed",
                        key=key,
                        before=before,
                        after=after,
                        changes=field_changes,
                        quantity_delta=qty_delta,
                    )
                )
                total_quantity_delta += qty_delta
                if before.unit_price is None or after.unit_price is None:
                    all_prices_known = False
                else:
                    cost_delta += (after.unit_price * after.quantity) - (before.unit_price * before.quantity)
            else:
                unchanged_count += 1

    has_diff = bool(added or removed or changed)
    estimated_cost_delta: Optional[float]
    if not has_diff:
        estimated_cost_delta = 0.0
    elif all_prices_known:
        estimated_cost_delta = round(cost_delta, 2)
    else:
        estimated_cost_delta = None

    return BomDiffReport(
        base_version=base_version,
        target_version=target_version,
        added=added,
        removed=removed,
        changed=changed,
        unchanged_count=unchanged_count,
        total_quantity_delta=total_quantity_delta,
        estimated_cost_delta=estimated_cost_delta,
        ambiguous_keys=ambiguous_keys,
    )
