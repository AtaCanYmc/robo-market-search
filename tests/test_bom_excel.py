"""Tests for zero-dependency Excel (.xlsx) BOM import and export."""

import base64
import io
import zipfile

from fastapi.testclient import TestClient
import pytest

from robo_market_api.app.main import app
from robo_market_service.bom_diff import BomLine
from robo_market_service.bom_excel import export_bom_xlsx, import_bom_xlsx


def test_xlsx_bom_round_trip():
    lines = [
        BomLine(
            name="ESP32-WROOM-32",
            quantity=2,
            mpn="ESP32-WROOM-32",
            manufacturer="Espressif",
            package="SMD",
            reference="U1",
            preferred_store="robotistan",
            unit_price=149.5,
        ),
        BomLine(name="10k Resistor", quantity=10, package="0603", reference="R1"),
    ]
    xlsx_bytes = export_bom_xlsx(lines)
    restored = import_bom_xlsx(xlsx_bytes)
    assert restored == lines


def test_xlsx_import_supports_shared_strings_and_turkish_headers():
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    shared = f'<sst xmlns="{ns}"><si><t>Parça</t></si><si><t>Adet</t></si><si><t>Fiyat</t></si><si><t>DHT22</t></si></sst>'
    sheet = (
        f'<worksheet xmlns="{ns}"><sheetData>'
        '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c><c r="C1" t="s"><v>2</v></c></row>'
        '<row r="2"><c r="A2" t="s"><v>3</v></c><c r="B2"><v>3</v></c><c r="C2"><v>85.5</v></c></row>'
        "</sheetData></worksheet>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("xl/sharedStrings.xml", shared)
        zf.writestr("xl/worksheets/sheet1.xml", sheet)

    lines = import_bom_xlsx(buf.getvalue())
    assert len(lines) == 1
    assert lines[0].name == "DHT22"
    assert lines[0].quantity == 3
    assert lines[0].unit_price == 85.5


def test_xlsx_rejects_invalid_zip_and_dtd():
    with pytest.raises(ValueError, match="Invalid XLSX"):
        import_bom_xlsx(b"not-a-zip")

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("xl/worksheets/sheet1.xml", "<!DOCTYPE foo><worksheet/>")
    with pytest.raises(ValueError, match="DTD"):
        import_bom_xlsx(buf.getvalue())


def test_xlsx_rest_endpoints():
    client = TestClient(app)
    exp = client.post(
        "/api/v1/bom/export/xlsx",
        json={"lines": [{"name": "STM32F103C8T6", "quantity": 2, "mpn": "STM32F103C8T6", "unit_price": 95.0}]},
    )
    assert exp.status_code == 200
    assert exp.headers["content-type"].startswith("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

    imp = client.post(
        "/api/v1/bom/import/xlsx",
        json={"content_base64": base64.b64encode(exp.content).decode("ascii")},
    )
    assert imp.status_code == 200
    body = imp.json()
    assert len(body) == 1
    assert body[0]["name"] == "STM32F103C8T6"
    assert body[0]["quantity"] == 2
    assert body[0]["unit_price"] == 95.0
