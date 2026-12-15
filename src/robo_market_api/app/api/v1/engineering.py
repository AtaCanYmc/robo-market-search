"""Offline datasheet-text extraction and explicit circuit checks."""

from typing import Annotated, Literal, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from robo_market_search.shared.components import ComponentMatch
from robo_market_search.shared.models import Product
from robo_market_service.circuit import CircuitPart, CircuitReport, CircuitSpec, evaluate_circuit
from robo_market_service.datasheets import (
    DatasheetExtraction,
    PDFDatasheetExtraction,
    extract_datasheet,
    extract_pdf_datasheet,
    match_datasheet_offers,
)
from robo_market_service.documents import MAX_BYTES, DocumentBusyError, DocumentDependencyError, OCRResult, ocr_image
from robo_market_service.schematics import (
    ImageRegion,
    PinAnchor,
    SchematicExtraction,
    circuit_from_review,
    extract_pdf_schematic,
    extract_schematic,
)

router = APIRouter(tags=["Engineering"])


class DatasheetRequest(BaseModel):
    mpn: str = Field(min_length=1, max_length=100)
    source_url: str = Field(min_length=1, max_length=500)
    text: str = Field(min_length=1, max_length=200_000)


@router.post("/datasheets/extract", response_model=DatasheetExtraction)
def extract(payload: DatasheetRequest) -> DatasheetExtraction:
    try:
        return extract_datasheet(payload.text, payload.mpn, payload.source_url)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/compatibility/check", response_model=CircuitReport)
def check(payload: CircuitSpec) -> CircuitReport:
    return evaluate_circuit(payload)


class BinaryInput(BaseModel):
    content_base64: str = Field(min_length=4, max_length=11_184_812)

    def content(self) -> bytes:
        import base64
        import binascii

        try:
            content = base64.b64decode(self.content_base64, validate=True)
        except (ValueError, binascii.Error) as exc:
            raise HTTPException(status_code=422, detail="Invalid base64 document") from exc
        if not content or len(content) > MAX_BYTES:
            raise HTTPException(status_code=422, detail="Document exceeds the eight-MiB input limit")
        return content


PageNumber = Annotated[int, Field(strict=True, ge=1, le=200)]
NetIndex = Annotated[int, Field(strict=True, ge=0, le=199)]


class PDFDatasheetRequest(BinaryInput):
    mpn: str = Field(min_length=1, max_length=100)
    source_url: str = Field(min_length=1, max_length=500)
    pages: Optional[list[PageNumber]] = Field(default=None, min_length=1, max_length=20)
    ocr: Literal["auto", "always", "never"] = "auto"


class SchematicRequest(BinaryInput):
    media_type: Literal["image/png", "image/jpeg", "application/pdf"] = "image/png"
    page: int = Field(default=1, ge=1, le=200, strict=True)
    anchors: list[PinAnchor] = Field(default_factory=list, max_length=200)
    symbol_masks: list[ImageRegion] = Field(default_factory=list, max_length=100)
    use_ocr: bool = True


class ReviewRequest(BaseModel):
    extraction: SchematicExtraction
    parts: list[CircuitPart] = Field(min_length=1, max_length=100)
    accepted_nets: list[NetIndex] = Field(min_length=1, max_length=200)


class ReviewedCircuit(BaseModel):
    circuit: CircuitSpec
    report: CircuitReport


def document_failure(exc: ValueError) -> HTTPException:
    return HTTPException(
        status_code=503 if isinstance(exc, (DocumentDependencyError, DocumentBusyError)) else 422, detail=str(exc)
    )


@router.post("/datasheets/extract/pdf", response_model=PDFDatasheetExtraction)
def extract_pdf(payload: PDFDatasheetRequest) -> PDFDatasheetExtraction:
    try:
        return extract_pdf_datasheet(payload.content(), payload.mpn, payload.source_url, pages=payload.pages, ocr=payload.ocr)
    except ValueError as exc:
        raise document_failure(exc) from exc


@router.post("/documents/ocr", response_model=OCRResult)
def image_ocr(payload: BinaryInput) -> OCRResult:
    try:
        return ocr_image(payload.content())
    except ValueError as exc:
        raise document_failure(exc) from exc


@router.post("/schematics/extract", response_model=SchematicExtraction)
def schematic(payload: SchematicRequest) -> SchematicExtraction:
    try:
        if payload.media_type == "application/pdf":
            return extract_pdf_schematic(
                payload.content(),
                payload.page,
                anchors=payload.anchors,
                symbol_masks=payload.symbol_masks,
                use_ocr=payload.use_ocr,
            )
        return extract_schematic(
            payload.content(), anchors=payload.anchors, symbol_masks=payload.symbol_masks, use_ocr=payload.use_ocr
        )
    except ValueError as exc:
        raise document_failure(exc) from exc


class DatasheetOfferInput(BaseModel):
    name: str = Field(min_length=1, max_length=300)
    price: float = Field(gt=0, allow_inf_nan=False)
    currency: str = Field(default="TL", min_length=2, max_length=6)
    url: str = Field(min_length=1, max_length=2048)
    store: str = Field(min_length=1, max_length=60)
    mpn: Optional[str] = Field(default=None, max_length=120)
    manufacturer: Optional[str] = Field(default=None, max_length=120)
    package: Optional[str] = Field(default=None, max_length=60)
    specifications: dict[str, float] = Field(default_factory=dict)

    def to_product(self) -> Product:
        return Product(
            name=self.name,
            price=self.price,
            currency=self.currency,
            url=self.url,
            store=self.store,
            mpn=self.mpn,
            manufacturer=self.manufacturer,
            package=self.package,
            specifications=self.specifications,
        )


class DatasheetMatchRequest(DatasheetRequest):
    offers: list[DatasheetOfferInput] = Field(default_factory=list, max_length=100)


@router.post("/datasheets/match", response_model=list[ComponentMatch])
def match_datasheet(payload: DatasheetMatchRequest) -> list[ComponentMatch]:
    try:
        extraction = extract_datasheet(payload.text, payload.mpn, payload.source_url)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return match_datasheet_offers(extraction, [offer.to_product() for offer in payload.offers])


@router.post("/schematics/review", response_model=ReviewedCircuit)
def review(payload: ReviewRequest) -> ReviewedCircuit:
    try:
        circuit = circuit_from_review(payload.extraction, payload.parts, payload.accepted_nets)
        return ReviewedCircuit(circuit=circuit, report=evaluate_circuit(circuit))
    except ValueError as exc:
        raise document_failure(exc) from exc
