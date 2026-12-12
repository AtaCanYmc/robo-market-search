"""Private PDFium subprocess entry point; never executes PDF scripts or fetches URLs."""

import json
from math import ceil
from pathlib import Path
import sys

from robo_market_service.documents import MAX_PIXELS, MAX_TEXT, PDF_DPI


def render(directory: Path) -> dict:
    try:
        from PIL import Image  # noqa: F401
        import pypdfium2 as pdfium
    except ImportError:
        return {"error": "dependency"}
    request = json.loads((directory / "request.json").read_text())
    with pdfium.PdfDocument(str(directory / "input.pdf")) as document:
        total = len(document)
        if not 1 <= total <= 200:
            return {"error": "limit"}
        selected = request["pages"] or list(range(1, min(20, total) + 1))
        if any(number > total for number in selected):
            return {"error": "page"}
        pages = []
        characters = 0
        pixels = 0
        for number in selected:
            page = document[number - 1]
            try:
                width, height = (ceil(value * PDF_DPI / 72) for value in page.get_size())
                if width < 1 or height < 1 or width * height > MAX_PIXELS:
                    return {"error": "pixel_limit"}
                text_page = page.get_textpage()
                try:
                    count = text_page.count_chars()
                    if count + characters > MAX_TEXT:
                        return {"error": "text_limit"}
                    text = text_page.get_text_range().replace("\r\n", "\n").replace("\r", "\n").strip()
                    characters += len(text)
                finally:
                    text_page.close()
                image = None
                if request["mode"] in {"render", "always"} or (
                    request["mode"] == "auto" and sum(c.isalnum() for c in text) < 20
                ):
                    pixels += width * height
                    if pixels > 40_000_000:
                        return {"error": "total_pixel_limit"}
                    image = f"page-{number}.png"
                    bitmap = page.render(scale=PDF_DPI / 72)
                    try:
                        bitmap.to_pil().save(directory / image)
                    finally:
                        bitmap.close()
                pages.append({"number": number, "text": text, "image": image, "width": width, "height": height})
            finally:
                page.close()
    return {"total_pages": total, "pages": pages}


def run_worker(directory: Path) -> None:
    try:
        result = render(directory)
    except Exception:
        result = {"error": "invalid_pdf"}
    (directory / "manifest.json").write_text(json.dumps(result), encoding="utf-8")


if __name__ == "__main__":
    run_worker(Path(sys.argv[1]))
