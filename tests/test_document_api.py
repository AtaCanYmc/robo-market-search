import base64
from dataclasses import asdict
from pathlib import Path
import shutil

from fastapi.testclient import TestClient
import pytest

from robo_market_api.app.main import create_app
from robo_market_service.documents import DocumentBusyError, DocumentDependencyError
from robo_market_service.schematics import PinAnchor

ROOT = Path(__file__).parent / "fixtures/documents"


def encoded(name):
    return base64.b64encode((ROOT / name).read_bytes()).decode()


def test_base64_shape_and_missing_feature_are_reported_without_importing_optionals(monkeypatch):
    client = TestClient(create_app())
    assert client.post("/api/v1/documents/ocr", json={"content_base64": "%%%invalid%%%"}).status_code == 422
    assert client.post("/api/v1/schematics/extract", json={"content_base64": "eA==", "page": True}).status_code == 422
    monkeypatch.setattr(
        "robo_market_api.app.api.v1.engineering.ocr_image",
        lambda *a, **k: (_ for _ in ()).throw(DocumentDependencyError("Install documents extra")),
    )
    response = client.post("/api/v1/documents/ocr", json={"content_base64": "eA=="})
    assert response.status_code == 503 and "documents" in response.text
    monkeypatch.setattr(
        "robo_market_api.app.api.v1.engineering.ocr_image", lambda *a, **k: (_ for _ in ()).throw(DocumentBusyError("busy"))
    )
    assert client.post("/api/v1/documents/ocr", json={"content_base64": "eA=="}).status_code == 503


def test_native_pdf_upload_returns_page_provenance_without_network(monkeypatch):
    pytest.importorskip("pypdfium2")
    pytest.importorskip("PIL")
    monkeypatch.setattr("curl_cffi.requests.get", lambda *a, **k: pytest.fail("no URL fetch"))
    client = TestClient(create_app())
    payload = {
        "content_base64": encoded("native.pdf"),
        "mpn": "SN74HC00D",
        "source_url": "https://www.ti.com/lit/ds/symlink/sn74hc00.pdf",
    }
    response = client.post("/api/v1/datasheets/extract/pdf", json=payload)
    assert response.status_code == 200
    result = response.json()
    assert result["facts"]["status"] == "complete" and not result["review_required"]
    assert result["page_evidence"][0]["page"] == 1
    assert client.post("/api/v1/datasheets/extract/pdf", json={**payload, "pages": [True]}).status_code == 422
    assert client.post("/api/v1/datasheets/extract/pdf", json={**payload, "pages": [2]}).status_code == 422
    assert (
        client.post("/api/v1/datasheets/extract/pdf", json={**payload, "source_url": "http://localhost/private"}).status_code
        == 422
    )


def test_image_proposal_and_explicit_review_are_separate_calls():
    pytest.importorskip("PIL")
    client = TestClient(create_app())
    response = client.post(
        "/api/v1/schematics/extract",
        json={
            "content_base64": encoded("wire.png"),
            "use_ocr": False,
            "anchors": [asdict(PinAnchor("U1", 3, 80, 200)), asdict(PinAnchor("U2", 1, 560, 200))],
        },
    )
    assert response.status_code == 200
    proposal = response.json()
    assert proposal["status"] == "review_required" and len(proposal["nets"]) == 1
    assert "circuit" not in proposal
    payload = {
        "extraction": proposal,
        "parts": [{"ref": "U1", "mpn": "SN74HC00D", "supply_v": 5}, {"ref": "U2", "mpn": "74HC00D", "supply_v": 5}],
        "accepted_nets": [0],
    }
    response = client.post("/api/v1/schematics/review", json=payload)
    assert response.status_code == 200
    assert len(response.json()["circuit"]["connections"]) == 1
    assert response.json()["report"]["status"] == "unknown"
    for indices in ([], [99], [True], [0, 0]):
        assert client.post("/api/v1/schematics/review", json={**payload, "accepted_nets": indices}).status_code == 422


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="Real OCR runs in the documents CI job")
def test_actual_ocr_upload_returns_tokens_and_review_flag():
    pytest.importorskip("PIL")
    response = TestClient(create_app()).post("/api/v1/documents/ocr", json={"content_base64": encoded("labeled.png")})
    assert response.status_code == 200
    data = response.json()
    assert data["review_required"] and data["tokens"]
    assert "U1" in data["text"]


def test_schematic_from_pdf_upload_preserves_pdf_hash():
    pytest.importorskip("PIL")
    pytest.importorskip("pypdfium2")
    response = TestClient(create_app()).post(
        "/api/v1/schematics/extract",
        json={
            "content_base64": encoded("schematic.pdf"),
            "media_type": "application/pdf",
            "use_ocr": False,
            "anchors": [asdict(PinAnchor("U1", 3, 80, 200)), asdict(PinAnchor("U2", 1, 560, 200))],
        },
    )
    assert response.status_code == 200 and response.json()["source_pdf_sha256"]
    assert response.json()["page_number"] == 1 and response.json()["status"] == "review_required"
