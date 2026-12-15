"""Zero-dependency OOXML Excel (.xlsx) BOM import and export using Python stdlib."""

from __future__ import annotations

import io
import re
from typing import Optional
import xml.etree.ElementTree as ET
from xml.sax.saxutils import escape
import zipfile

from robo_market_service.bom_diff import BomLine

MAX_XLSX_BYTES = 8 * 1024 * 1024
_MAIN_NS = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
_HEADERS = ("name", "quantity", "mpn", "manufacturer", "package", "reference", "preferred_store", "unit_price")

_HEADER_ALIASES: dict[str, str] = {
    "name": "name",
    "parça": "name",
    "parca": "name",
    "part": "name",
    "component": "name",
    "ürün": "name",
    "urun": "name",
    "title": "name",
    "quantity": "quantity",
    "qty": "quantity",
    "adet": "quantity",
    "miktar": "quantity",
    "mpn": "mpn",
    "part number": "mpn",
    "part_number": "mpn",
    "manufacturer": "manufacturer",
    "üretici": "manufacturer",
    "uretici": "manufacturer",
    "package": "package",
    "kılıf": "package",
    "kilif": "package",
    "footprint": "package",
    "reference": "reference",
    "ref": "reference",
    "designator": "reference",
    "preferred_store": "preferred_store",
    "store": "preferred_store",
    "mağaza": "preferred_store",
    "magaza": "preferred_store",
    "unit_price": "unit_price",
    "price": "unit_price",
    "fiyat": "unit_price",
}


def _col_letter(index: int) -> str:
    result = ""
    n = index + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        result = chr(65 + rem) + result
    return result


def _col_index(cell_ref: str) -> int:
    letters = re.match(r"^([A-Z]+)", cell_ref.upper())
    if not letters:
        return 0
    idx = 0
    for ch in letters.group(1):
        idx = idx * 26 + (ord(ch) - 64)
    return idx - 1


def _inline_cell(ref: str, value: str) -> str:
    return f'<c r="{ref}" t="inlineStr"><is><t>{escape(value)}</t></is></c>'


def _num_cell(ref: str, value: int | float) -> str:
    return f'<c r="{ref}"><v>{value}</v></c>'


def export_bom_xlsx(lines: list[BomLine]) -> bytes:
    """Export BOM lines into a minimal, standards-compliant .xlsx workbook."""
    rows_xml: list[str] = []
    header_cells = "".join(_inline_cell(f"{_col_letter(i)}1", col) for i, col in enumerate(_HEADERS))
    rows_xml.append(f'<row r="1">{header_cells}</row>')

    for row_idx, line in enumerate(lines, start=2):
        values: list[Optional[str | int | float]] = [
            line.name,
            line.quantity,
            line.mpn,
            line.manufacturer,
            line.package,
            line.reference,
            line.preferred_store,
            line.unit_price,
        ]
        cells: list[str] = []
        for col_idx, val in enumerate(values):
            if val is None:
                continue
            ref = f"{_col_letter(col_idx)}{row_idx}"
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                cells.append(_num_cell(ref, val))
            else:
                cells.append(_inline_cell(ref, str(val)))
        rows_xml.append(f'<row r="{row_idx}">{"".join(cells)}</row>')

    sheet_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<worksheet xmlns="{_MAIN_NS}"><sheetData>{"".join(rows_xml)}</sheetData></worksheet>'
    )
    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<workbook xmlns="{_MAIN_NS}" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<sheets><sheet name="BOM" sheetId="1" r:id="rId1"/></sheets></workbook>'
    )
    wb_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
        'Target="worksheets/sheet1.xml"/></Relationships>'
    )
    root_rels_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
        'Target="xl/workbook.xml"/></Relationships>'
    )
    content_types_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/xl/workbook.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
        '<Override PartName="/xl/worksheets/sheet1.xml" '
        'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        "</Types>"
    )

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types_xml)
        zf.writestr("_rels/.rels", root_rels_xml)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels_xml)
        zf.writestr("xl/worksheets/sheet1.xml", sheet_xml)
    return buf.getvalue()


def _safe_xml(raw: bytes) -> ET.Element:
    text = raw.decode("utf-8", errors="strict")
    upper = text.upper()
    if "<!DOCTYPE" in upper or "<!ENTITY" in upper:
        raise ValueError("DTD and entity declarations are not permitted in XLSX XML")
    return ET.fromstring(text)


def _read_shared_strings(zf: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    root = _safe_xml(zf.read("xl/sharedStrings.xml"))
    ns = f"{{{_MAIN_NS}}}"
    strings: list[str] = []
    for si in root.findall(f"{ns}si"):
        parts = [t.text or "" for t in si.iter(f"{ns}t")]
        strings.append("".join(parts))
    return strings


def import_bom_xlsx(content: bytes) -> list[BomLine]:
    """Import BOM lines from an OOXML .xlsx workbook (supports sharedStrings and inlineStr)."""
    if not content or len(content) > MAX_XLSX_BYTES:
        raise ValueError("XLSX payload must be non-empty and at most 8 MiB")
    try:
        zf = zipfile.ZipFile(io.BytesIO(content))
    except zipfile.BadZipFile as exc:
        raise ValueError("Invalid XLSX archive") from exc

    with zf:
        sheet_names = sorted(n for n in zf.namelist() if n.startswith("xl/worksheets/sheet") and n.endswith(".xml"))
        if not sheet_names:
            raise ValueError("XLSX archive contains no worksheet")
        shared = _read_shared_strings(zf)
        root = _safe_xml(zf.read(sheet_names[0]))

    ns = f"{{{_MAIN_NS}}}"
    sheet_data = root.find(f"{ns}sheetData")
    if sheet_data is None:
        return []

    raw_rows: list[dict[int, str]] = []
    for row_el in sheet_data.findall(f"{ns}row"):
        row_vals: dict[int, str] = {}
        for idx_fallback, cell in enumerate(row_el.findall(f"{ns}c")):
            ref = cell.attrib.get("r", "")
            col = _col_index(ref) if ref else idx_fallback
            cell_type = cell.attrib.get("t", "")
            if cell_type == "inlineStr":
                text = "".join(t.text or "" for t in cell.iter(f"{ns}t"))
            elif cell_type == "s":
                v = cell.findtext(f"{ns}v")
                s_idx = int(v) if v is not None and v.isdigit() else -1
                text = shared[s_idx] if 0 <= s_idx < len(shared) else ""
            else:
                text = cell.findtext(f"{ns}v") or ""
            row_vals[col] = text.strip()
        if any(row_vals.values()):
            raw_rows.append(row_vals)

    if not raw_rows:
        return []

    header_map: dict[int, str] = {}
    for col_idx, raw_header in raw_rows[0].items():
        canonical = _HEADER_ALIASES.get(raw_header.strip().lower())
        if canonical:
            header_map[col_idx] = canonical

    if "name" not in header_map.values():
        raise ValueError("XLSX header row must include a 'name' (or 'parça'/'part') column")

    lines: list[BomLine] = []
    for row in raw_rows[1:]:
        mapped = {field_name: row.get(col_idx, "") for col_idx, field_name in header_map.items()}
        name = mapped.get("name", "").strip()
        if not name:
            continue
        raw_qty = mapped.get("quantity", "").strip()
        qty = int(float(raw_qty)) if raw_qty else 1
        raw_price = mapped.get("unit_price", "").strip().replace(",", ".")
        unit_price = float(raw_price) if raw_price else None
        lines.append(
            BomLine(
                name=name,
                quantity=qty,
                mpn=mapped.get("mpn") or None,
                manufacturer=mapped.get("manufacturer") or None,
                package=mapped.get("package") or None,
                reference=mapped.get("reference") or None,
                preferred_store=mapped.get("preferred_store") or None,
                unit_price=unit_price,
            )
        )
    return lines
