import builtins
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import shutil
import subprocess

import pytest

pytest.importorskip("PIL")
pytest.importorskip("pypdfium2")
from PIL import Image

from robo_market_service import documents
from robo_market_service.datasheets import extract_pdf_datasheet
from robo_market_service.documents import (
    DocumentBusyError,
    DocumentDependencyError,
    DocumentError,
    load_image,
    ocr_image,
    read_pdf,
    render_pdf_page,
)

FIXTURES = Path(__file__).parent / "fixtures/documents"
HAS_OCR = shutil.which("tesseract") is not None


def test_native_pdf_text_and_source_page_evidence_do_not_require_ocr(monkeypatch):
    monkeypatch.setattr(documents, "ocr_image", lambda *a, **k: pytest.fail("native PDF should not OCR"))
    content = (FIXTURES / "native.pdf").read_bytes()
    result = extract_pdf_datasheet(content, "SN74HC00D", "https://www.ti.com/lit/ds/symlink/sn74hc00.pdf")
    assert result.facts.status == "complete" and not result.review_required
    assert result.document.source_sha256 == sha256(content).hexdigest()
    assert result.document.pages[0].method == "native"
    for item in result.page_evidence:
        assert result.document.pages[item.page - 1].text.splitlines()[item.line - 1].strip() == item.text


def test_page_selection_and_page_evidence_retain_original_numbers():
    content = (FIXTURES / "two-pages.pdf").read_bytes()
    result = extract_pdf_datasheet(content, "SN74HC00D", "https://www.ti.com/lit/ds/symlink/sn74hc00.pdf", pages=[2])
    assert {p.page for p in result.page_evidence} == {2}
    assert result.document.total_pages == 2 and result.document.pages[0].number == 2
    assert "pages_omitted" in result.warnings and result.review_required


@pytest.mark.skipif(not HAS_OCR, reason="Tesseract integration runs in the documents CI job")
def test_real_scanned_pdf_and_image_ocr_carry_bounds_and_confidence():
    page = read_pdf((FIXTURES / "scan.pdf").read_bytes()).pages[0]
    assert page.method == "ocr" and page.tokens
    assert "Recommended" in page.text and "Operating" in page.text
    assert all(0 <= token.confidence <= 100 and token.left + token.width <= page.width for token in page.tokens)
    result = ocr_image((FIXTURES / "scan.png").read_bytes())
    assert result.review_required and result.tokens
    assert "Recommended" in result.text
    parsed = extract_pdf_datasheet(
        (FIXTURES / "scan.pdf").read_bytes(), "SN74HC00D", "https://www.ti.com/lit/ds/symlink/sn74hc00.pdf"
    )
    assert parsed.review_required  # OCR never becomes an unattended engineering guarantee.


@pytest.mark.skipif(not HAS_OCR, reason="Tesseract integration runs in the documents CI job")
def test_force_ocr_and_never_modes():
    assert read_pdf((FIXTURES / "native.pdf").read_bytes(), ocr="always").pages[0].method == "ocr"
    result = read_pdf((FIXTURES / "scan.pdf").read_bytes(), ocr="never")
    assert result.pages[0].method == "empty" and result.review_required


@pytest.mark.parametrize("pages", [[], [0], [1, 1], [201], [True], list(range(1, 22)), [3]])
def test_invalid_page_selections_are_rejected(pages):
    with pytest.raises(DocumentError):
        read_pdf((FIXTURES / "native.pdf").read_bytes(), pages=pages)


@pytest.mark.parametrize("content", [b"not a PDF", b"%PDF-1.4 corrupt", b"%PDF-" + b"x" * documents.MAX_BYTES])
def test_corrupt_and_excessive_pdf_inputs(content):
    with pytest.raises(DocumentError):
        read_pdf(content)


def test_pdf_worker_timeout_is_bounded_and_admission_is_returned(monkeypatch):
    real = documents.subprocess.run

    def timeout(*args, **kwargs):
        assert kwargs["timeout"] == 30
        raise subprocess.TimeoutExpired("worker", 30)

    monkeypatch.setattr(documents.subprocess, "run", timeout)
    with pytest.raises(DocumentError, match="30-second"):
        read_pdf((FIXTURES / "native.pdf").read_bytes())
    monkeypatch.setattr(documents.subprocess, "run", real)
    assert read_pdf((FIXTURES / "native.pdf").read_bytes()).pages


def test_process_admission_and_engine_dependency_fail_cleanly(monkeypatch):
    from threading import BoundedSemaphore

    gate = BoundedSemaphore(1)
    monkeypatch.setattr(documents, "_PDF_SLOTS", gate)
    gate.acquire()
    try:
        with pytest.raises(DocumentBusyError):
            read_pdf((FIXTURES / "native.pdf").read_bytes())
    finally:
        gate.release()
    monkeypatch.setattr(documents.shutil, "which", lambda name: None)
    with pytest.raises(DocumentDependencyError):
        ocr_image((FIXTURES / "wire.png").read_bytes())


def test_missing_optional_python_dependency_has_an_actionable_error(monkeypatch):
    original = builtins.__import__

    def missing(name, *args, **kwargs):
        if name == "PIL":
            raise ImportError("unavailable")
        return original(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", missing)
    with pytest.raises(DocumentDependencyError, match="documents"):
        load_image((FIXTURES / "wire.png").read_bytes())


def test_images_enforce_format_pixels_and_frame_count():
    with pytest.raises(DocumentError):
        load_image(b"not an image")
    for size, format_name in (((2200, 2200), "PNG"), ((50, 50), "GIF")):
        data = BytesIO()
        Image.new("RGB", size, "white").save(data, format=format_name)
        with pytest.raises(DocumentError):
            load_image(data.getvalue())
    data = BytesIO()
    Image.new("RGBA", (50, 50), (0, 0, 0, 0)).save(data, format="PNG")
    assert load_image(data.getvalue()).getpixel((0, 0)) == (255, 255, 255)


def test_ocr_timeout_does_not_expose_engine_stderr(monkeypatch):
    monkeypatch.setattr(documents.shutil, "which", lambda name: "/trusted/tesseract")

    def timeout(*args, **kwargs):
        assert kwargs["timeout"] == 20 and isinstance(args[0], list)
        assert kwargs["stderr"] == subprocess.DEVNULL
        raise subprocess.TimeoutExpired("tesseract secret diagnostics", 20)

    monkeypatch.setattr(documents.subprocess, "run", timeout)
    with pytest.raises(DocumentError, match="20-second") as result:
        ocr_image((FIXTURES / "wire.png").read_bytes())
    assert "secret" not in str(result.value)


def test_rendered_pdf_page_is_a_bounded_image():
    image = load_image(render_pdf_page((FIXTURES / "schematic.pdf").read_bytes(), 1))
    assert image.width * image.height < documents.MAX_PIXELS


@pytest.mark.parametrize("name", ["oversized-page.pdf", "too-many-pages.pdf"])
def test_real_pdf_page_geometry_and_count_limits(name):
    with pytest.raises(DocumentError, match="limits"):
        read_pdf((FIXTURES / name).read_bytes(), ocr="never")


def test_multiframe_png_is_rejected():
    data = BytesIO()
    first = Image.new("RGB", (50, 50), "white")
    first.save(data, format="PNG", save_all=True, append_images=[Image.new("RGB", (50, 50), "black")])
    with pytest.raises(DocumentError, match="single-frame"):
        load_image(data.getvalue())


def test_frozen_worker_command_and_sidecar_dispatch_do_not_start_api(monkeypatch, tmp_path):
    import json
    import sys

    monkeypatch.setattr(documents.sys, "frozen", True, raising=False)
    assert documents._pdf_worker_command(tmp_path) == [sys.executable, "--robo-document-worker", str(tmp_path)]
    (tmp_path / "input.pdf").write_bytes((FIXTURES / "native.pdf").read_bytes())
    (tmp_path / "request.json").write_text(json.dumps({"pages": None, "mode": "never"}))
    entry = Path(__file__).resolve().parents[1] / "app/backend/main.py"
    process = subprocess.run(
        [sys.executable, str(entry), "--robo-document-worker", str(tmp_path)], capture_output=True, timeout=10
    )
    assert process.returncode == 0
    result = json.loads((tmp_path / "manifest.json").read_text())
    assert result["pages"][0]["text"].startswith("SN74HC00D")
