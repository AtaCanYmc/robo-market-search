"""Rebuild synthetic PDF/raster fixtures; requires the documents extra only."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).parent


def native_pdf(pages, size=(612, 792)):
    objects = [b"", b"", b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    page_ids = []
    for text in pages:
        page_id = len(objects) + 1
        content_id = page_id + 1
        page_ids.append(page_id)
        stream = b"BT /F1 12 Tf 36 760 Td 18 TL\n"
        for index, line in enumerate(text.splitlines()):
            escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)").encode("ascii")
            stream += (b"T*\n" if index else b"") + b"(" + escaped + b") Tj\n"
        stream += b"ET"
        objects.extend(
            [
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {size[0]} {size[1]}] /Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>".encode(),
                b"<< /Length " + str(len(stream)).encode() + b" >>\nstream\n" + stream + b"\nendstream",
            ]
        )
    objects[0] = b"<< /Type /Catalog /Pages 2 0 R >>"
    objects[1] = (
        b"<< /Type /Pages /Count "
        + str(len(pages)).encode()
        + b" /Kids ["
        + b" ".join(f"{p} 0 R".encode() for p in page_ids)
        + b"] >>"
    )
    output = b"%PDF-1.4\n"
    offsets = [0]
    for index, obj in enumerate(objects, 1):
        offsets.append(len(output))
        output += f"{index} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(output)
    output += b"xref\n0 " + str(len(offsets)).encode() + b"\n0000000000 65535 f \n"
    output += b"".join(f"{offset:010d} 00000 n \n".encode() for offset in offsets[1:])
    return output + f"trailer << /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()


def schematic(kind="wire", *, labels=False):
    image = Image.new("RGB", (640, 400), "white")
    draw = ImageDraw.Draw(image)
    draw.line((80, 200, 560, 200), fill="black", width=2)
    if kind in {"cross", "dot", "tee"}:
        draw.line((320, 50, 320, 200 if kind == "tee" else 350), fill="black", width=2)
        if kind == "dot":
            draw.ellipse((315, 195, 325, 205), fill="black")
    if kind == "broken":
        draw.rectangle((300, 190, 340, 210), fill="white")
    if labels:
        font = ImageFont.load_default(size=40)
        draw.text((60, 135), "U1.3", fill="black", font=font)
        draw.text((430, 135), "U2.1", fill="black", font=font)
    return image


def main():
    text = (ROOT.parent / "datasheets/hc00-text.txt").read_text()
    (ROOT / "native.pdf").write_bytes(native_pdf([text]))
    (ROOT / "oversized-page.pdf").write_bytes(native_pdf(["Oversized page"], (10000, 10000)))
    (ROOT / "too-many-pages.pdf").write_bytes(native_pdf(["Synthetic page"] * 201))
    (ROOT / "two-pages.pdf").write_bytes(
        native_pdf(["SN74HC00D\n6.3 Recommended Operating Conditions\nVCC Supply voltage 2 5 6 V", text])
    )
    page = Image.new("RGB", (1000, 1400), "white")
    draw = ImageDraw.Draw(page)
    font = ImageFont.load_default(size=36)
    for index, line in enumerate(text.splitlines()):
        draw.text((35, 25 + index * 48), line, font=font, fill="black")
    page.save(ROOT / "scan.png")
    page.save(ROOT / "scan.pdf", resolution=150)
    for kind in ("wire", "cross", "dot", "tee", "broken"):
        schematic(kind).save(ROOT / f"{kind}.png")
    labeled = schematic(labels=True)
    labeled.save(ROOT / "labeled.png")
    labeled.save(ROOT / "schematic.pdf", resolution=144)


if __name__ == "__main__":
    main()
