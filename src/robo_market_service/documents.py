"""Local, bounded PDF and OCR inputs for evidence-bearing engineering tools."""

from __future__ import annotations

from contextlib import contextmanager
import csv
from dataclasses import dataclass
from hashlib import sha256
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import BoundedSemaphore
import time
from typing import TYPE_CHECKING, Iterator, Literal, Optional

if TYPE_CHECKING:
    from PIL.Image import Image

MAX_BYTES = 8 * 1024 * 1024
MAX_PIXELS = 4_000_000
MAX_TEXT = 200_000
PDF_DPI = 144
_PDF_SLOTS = BoundedSemaphore(2)
_OCR_SLOTS = BoundedSemaphore(2)


class DocumentError(ValueError):
    """Invalid, excessive or unreadable document input."""


class DocumentDependencyError(DocumentError):
    """The optional documents extra or local OCR engine is unavailable."""


class DocumentBusyError(DocumentError):
    """All process-local document workers are occupied."""


@contextmanager
def _admit(slots: BoundedSemaphore) -> Iterator[None]:
    if not slots.acquire(blocking=False):
        raise DocumentBusyError("Document workers are busy; retry later")
    try:
        yield
    finally:
        slots.release()


def load_image(content: bytes) -> Image:
    try:
        from PIL import Image, UnidentifiedImageError
    except ImportError as exc:
        raise DocumentDependencyError("Install robo-market-search[documents]") from exc
    if not content or len(content) > MAX_BYTES:
        raise DocumentError("Image must contain 1–8388608 bytes")
    try:
        with Image.open(BytesIO(content)) as image:
            if image.format not in {"PNG", "JPEG"} or getattr(image, "n_frames", 1) != 1:
                raise DocumentError("Only single-frame PNG and JPEG images are supported")
            if image.width * image.height > MAX_PIXELS:
                raise DocumentError("Image exceeds the four-million-pixel limit")
            rgba = image.convert("RGBA")
            background = Image.new("RGBA", image.size, "white")
            background.alpha_composite(rgba)
            return background.convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as exc:
        raise DocumentError("Image could not be decoded") from exc


@dataclass(frozen=True)
class OCRToken:
    text: str
    confidence: float
    left: int
    top: int
    width: int
    height: int
    line: int


@dataclass(frozen=True)
class OCRResult:
    text: str
    width: int
    height: int
    tokens: tuple[OCRToken, ...]
    review_required: Literal[True] = True


def ocr_image(content: bytes, *, sparse: bool = False, timeout: float = 20) -> OCRResult:
    if not 0 < timeout <= 20:
        raise DocumentError("OCR timeout must be between zero and 20 seconds")
    image = load_image(content)
    executable = shutil.which("tesseract")
    if executable is None:
        raise DocumentDependencyError("Local Tesseract with English language data is required")
    with _admit(_OCR_SLOTS), TemporaryDirectory(prefix="robo-ocr-") as directory:
        path = Path(directory)
        image.save(path / "input.png")
        try:
            with (path / "result.tsv").open("wb") as output:
                process = subprocess.run(
                    [
                        executable,
                        str(path / "input.png"),
                        "stdout",
                        "-l",
                        "eng",
                        "--oem",
                        "1",
                        "--psm",
                        "11" if sparse else "6",
                        "tsv",
                    ],
                    stdout=output,
                    stderr=subprocess.DEVNULL,
                    timeout=timeout,
                    check=False,
                    env={**os.environ, "OMP_THREAD_LIMIT": "1"},
                )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise DocumentError("OCR process failed or exceeded its 20-second limit") from exc
        if process.returncode:
            raise DocumentDependencyError("Tesseract failed; check the engine and English language data")
        if (path / "result.tsv").stat().st_size > 2_000_000:
            raise DocumentError("OCR output exceeds its limit")
        raw = (path / "result.tsv").read_text(encoding="utf-8")
    tokens: list[OCRToken] = []
    lines: dict[tuple[str, str, str], int] = {}
    try:
        for row in csv.DictReader(StringIO(raw), delimiter="\t"):
            if row["level"] != "5" or not row["text"].strip():
                continue
            confidence = float(row["conf"])
            x, y, w, h = (int(row[key]) for key in ("left", "top", "width", "height"))
            if not 0 <= confidence <= 100 or min(x, y) < 0 or min(w, h) < 1 or x + w > image.width or y + h > image.height:
                raise ValueError("Invalid OCR token")
            key = row["block_num"], row["par_num"], row["line_num"]
            line = lines.setdefault(key, len(lines) + 1)
            tokens.append(OCRToken(row["text"][:500], confidence, x, y, w, h, line))
            if len(tokens) > 5000:
                raise DocumentError("OCR token limit exceeded")
    except (KeyError, TypeError, ValueError) as exc:
        raise DocumentError("OCR returned invalid token data") from exc
    text = "\n".join(" ".join(token.text for token in tokens if token.line == line) for line in lines.values())
    if len(text) > MAX_TEXT:
        raise DocumentError("OCR text limit exceeded")
    return OCRResult(text, image.width, image.height, tuple(tokens))


@dataclass(frozen=True)
class PDFPage:
    number: int
    method: Literal["native", "ocr", "empty"]
    text: str
    width: int
    height: int
    tokens: tuple[OCRToken, ...] = ()


@dataclass(frozen=True)
class PDFText:
    source_sha256: str
    total_pages: int
    dpi: int
    pages: tuple[PDFPage, ...]
    text: str
    review_required: bool
    warnings: tuple[str, ...]


def _pdf_worker_command(path: Path) -> list[str]:
    if getattr(sys, "frozen", False):
        return [sys.executable, "--robo-document-worker", str(path)]
    return [sys.executable, "-m", "robo_market_service.document_worker", str(path)]


@contextmanager
def _render_pdf(content: bytes, pages: Optional[list[int]], mode: str) -> Iterator[tuple[Path, dict]]:
    if not content.startswith(b"%PDF-") or len(content) > MAX_BYTES:
        raise DocumentError("A PDF of at most eight MiB is required")
    if pages is not None and (
        not 1 <= len(pages) <= 20
        or len(set(pages)) != len(pages)
        or any(type(p) is not int or not 1 <= p <= 200 for p in pages)
    ):
        raise DocumentError("Select 1–20 unique pages between 1 and 200")
    with _admit(_PDF_SLOTS), TemporaryDirectory(prefix="robo-pdf-") as directory:
        path = Path(directory)
        (path / "input.pdf").write_bytes(content)
        (path / "request.json").write_text(json.dumps({"pages": pages, "mode": mode}))
        try:
            result = subprocess.run(
                _pdf_worker_command(path),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=30,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise DocumentError("PDF worker failed or exceeded its 30-second limit") from exc
        manifest = path / "manifest.json"
        if result.returncode or not manifest.is_file() or manifest.stat().st_size > 2_000_000:
            raise DocumentError("PDF worker could not decode the input")
        data = json.loads(manifest.read_text())
        if data.get("error") == "dependency":
            raise DocumentDependencyError("Install robo-market-search[documents]")
        if data.get("error"):
            raise DocumentError("PDF is unreadable, encrypted or exceeds page/pixel/text limits")
        yield path, data


def read_pdf(
    content: bytes, *, pages: Optional[list[int]] = None, ocr: Literal["auto", "always", "never"] = "auto"
) -> PDFText:
    if ocr not in {"auto", "always", "never"}:
        raise DocumentError("Unknown OCR mode")
    deadline = time.monotonic() + 90
    result: list[PDFPage] = []
    warnings: list[str] = []
    with _render_pdf(content, pages, ocr) as (path, manifest):
        if len(manifest["pages"]) != manifest["total_pages"]:
            warnings.append("pages_omitted")
        for page in manifest["pages"]:
            text = page["text"]
            method: Literal["native", "ocr", "empty"] = "native" if text else "empty"
            tokens: tuple[OCRToken, ...] = ()
            if page["image"]:
                remaining = min(20, deadline - time.monotonic())
                if remaining <= 0:
                    raise DocumentError("PDF OCR exceeded its 90-second job limit")
                recognized = ocr_image((path / page["image"]).read_bytes(), timeout=remaining)
                text, tokens, method = recognized.text, recognized.tokens, "ocr"
                if any(token.confidence < 60 for token in tokens):
                    warnings.append(f"low_ocr_confidence:{page['number']}")
            if not text.strip():
                warnings.append(f"empty_page:{page['number']}")
            result.append(PDFPage(page["number"], method, text.strip(), page["width"], page["height"], tokens))
            if sum(len(p.text) for p in result) + len(result) - 1 > MAX_TEXT:
                raise DocumentError("Combined PDF text exceeds 200000 characters")
        return PDFText(
            sha256(content).hexdigest(),
            manifest["total_pages"],
            PDF_DPI,
            tuple(result),
            "\n".join(p.text for p in result),
            any(p.method != "native" for p in result) or bool(warnings),
            tuple(warnings),
        )


def render_pdf_page(content: bytes, number: int) -> bytes:
    with _render_pdf(content, [number], "render") as (path, manifest):
        image_name = str(manifest["pages"][0]["image"])
        return (path / image_name).read_bytes()
