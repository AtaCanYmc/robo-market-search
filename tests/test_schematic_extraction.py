from dataclasses import replace
from io import BytesIO
from pathlib import Path
import shutil

import pytest

pytest.importorskip("PIL")
from PIL import Image, ImageDraw

from robo_market_service import schematics
from robo_market_service.circuit import CircuitPart, evaluate_circuit
from robo_market_service.documents import OCRResult, OCRToken
from robo_market_service.schematics import (
    ImageRegion,
    PinAnchor,
    circuit_from_review,
    extract_pdf_schematic,
    extract_schematic,
)

ROOT = Path(__file__).parent / "fixtures/documents"
PINS = [PinAnchor("U1", 3, 80, 200), PinAnchor("U2", 1, 560, 200), PinAnchor("U3", 1, 320, 50), PinAnchor("U4", 1, 320, 350)]


def extract(name, **kwargs):
    return extract_schematic((ROOT / f"{name}.png").read_bytes(), anchors=PINS, use_ocr=False, **kwargs)


def test_wires_crossings_dots_tees_and_broken_connections_are_distinct():
    assert [len(net.pins) for net in extract("wire").nets] == [2]
    crossed = extract("cross")
    assert [len(net.pins) for net in crossed.nets] == [2, 2]
    assert any(w.startswith("undotted_crossing") for w in crossed.warnings)
    assert [len(net.pins) for net in extract("dot").nets] == [4]
    assert [len(net.pins) for net in extract("tee").nets] == [3]
    assert not extract("broken").nets
    assert all(extract(name).status in {"review_required", "partial"} for name in ("wire", "cross", "dot", "broken"))


def test_symbol_mask_prevents_tracing_through_a_component_outline():
    image = Image.new("RGB", (640, 400), "white")
    draw = ImageDraw.Draw(image)
    draw.line((80, 200, 250, 200), fill="black", width=2)
    draw.rectangle((250, 150, 390, 250), outline="black", width=2)
    draw.line((390, 200, 560, 200), fill="black", width=2)
    buf = BytesIO()
    image.save(buf, format="PNG")
    result = extract_schematic(buf.getvalue(), anchors=PINS[:2], symbol_masks=[ImageRegion(249, 149, 143, 103)], use_ocr=False)
    assert not result.nets
    assert "symbol_bodies_not_masked" not in result.warnings


def test_confident_ocr_tags_are_proposals_and_weak_duplicate_labels_stay_unassigned(monkeypatch):
    def recognized(tokens):
        monkeypatch.setattr(schematics, "ocr_image", lambda *a, **k: OCRResult("", 640, 400, tuple(tokens)))
        return extract_schematic((ROOT / "wire.png").read_bytes())

    tokens = [OCRToken("U1.3", 95, 60, 155, 80, 25, 1), OCRToken("U2:1", 96, 480, 155, 80, 25, 2)]
    assert len(recognized(tokens).nets) == 1
    low = recognized([replace(tokens[0], confidence=40), tokens[1]])
    assert not low.nets and "low_confidence_pin_label" in low.warnings
    duplicate = recognized([*tokens, replace(tokens[0], left=250)])
    assert not duplicate.nets and "duplicate_ocr_pin_labels" in duplicate.warnings


@pytest.mark.skipif(shutil.which("tesseract") is None, reason="Real OCR runs in the documents CI job")
def test_actual_raster_ocr_finds_pin_tags_without_manual_anchors():
    result = extract_schematic((ROOT / "labeled.png").read_bytes())
    assert any(token.text.startswith("U1") for token in result.tokens)
    assert result.nets and result.status == "review_required"
    assert {(p.ref, p.pin) for net in result.nets for p in net.pins} == {("U1", 3), ("U2", 1)}


def test_pdf_schematic_preserves_original_source_and_page():
    pytest.importorskip("pypdfium2")
    result = extract_pdf_schematic((ROOT / "schematic.pdf").read_bytes(), 1, anchors=PINS[:2], use_ocr=False)
    assert result.source_pdf_sha256 and result.page_number == 1
    assert result.nets and result.status == "review_required"


def test_review_requires_explicit_net_selection_and_valid_driver_mapping():
    proposal = extract("wire")
    parts = [CircuitPart("U1", "SN74HC00D", 5), CircuitPart("U2", "74HC00D", 5)]
    for indices in ([], [99], [0, 0], [True]):
        with pytest.raises(ValueError):
            circuit_from_review(proposal, parts, indices)
    circuit = circuit_from_review(proposal, parts, [0])
    assert len(circuit.connections) == 1
    assert circuit.connections[0].source_pin == 3 and circuit.connections[0].target_pin == 1
    assert evaluate_circuit(circuit).status == "unknown"  # Images supply no guaranteed electrical limits.
    with pytest.raises(ValueError):
        circuit_from_review(proposal, parts[:1], [0])
    reversed_pin = replace(proposal.nets[0].pins[1], pin=3)
    bad = replace(proposal, nets=(replace(proposal.nets[0], pins=(proposal.nets[0].pins[0], reversed_pin)),))
    with pytest.raises(ValueError, match="exactly one driver"):
        circuit_from_review(bad, parts, [0])


@pytest.mark.parametrize(
    "kwargs",
    [
        {"anchors": [PinAnchor("U1", 1, 999, 0)]},
        {"anchors": PINS[:1] * 2},
        {"symbol_masks": [ImageRegion(600, 350, 100, 100)]},
    ],
)
def test_invalid_anchor_and_mask_geometry_is_rejected(kwargs):
    with pytest.raises(ValueError):
        extract_schematic((ROOT / "wire.png").read_bytes(), use_ocr=False, **kwargs)


def test_a_diagonal_wire_is_not_invented_as_an_orthogonal_net():
    im = Image.new("RGB", (200, 200), "white")
    ImageDraw.Draw(im).line((20, 20, 180, 180), fill="black", width=2)
    data = BytesIO()
    im.save(data, format="PNG")
    result = extract_schematic(
        data.getvalue(), anchors=[PinAnchor("U1", 3, 20, 20), PinAnchor("U2", 1, 180, 180)], use_ocr=False
    )
    assert not result.nets and "no_orthogonal_wires" in result.warnings
