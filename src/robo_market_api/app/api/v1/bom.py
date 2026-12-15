"""BOM revision diff and procurement analytics endpoints."""

import asyncio
import base64
import binascii
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from robo_market_api.app.dependencies.services import get_search_service
from robo_market_api.app.models.requests import OptimizeRequest
from robo_market_api.app.services.search_service import APISearchService
from robo_market_search.shared.components import SearchFilters, parse_universal_query
from robo_market_search.shared.currency import MissingExchangeRateError
from robo_market_search.shared.models import ShippingInfo
from robo_market_search.unified.client import shipping_defaults as get_shipping_defaults
from robo_market_service.analytics import ProcurementReport, build_procurement_report
from robo_market_service.bom_diff import BomDiffReport, BomLine, diff_bom_revisions
from robo_market_service.bom_excel import export_bom_xlsx, import_bom_xlsx
from robo_market_service.forecasting import (
    OfferForecast,
    PriceAnomaly,
    PricePoint,
    detect_price_anomalies,
    forecast_offer_procurement,
)

router = APIRouter(tags=["BOM & Analytics"])


class BomLineInput(BaseModel):
    name: str = Field(min_length=1, max_length=300)
    quantity: int = Field(default=1, ge=1, le=100_000, strict=True)
    mpn: Optional[str] = Field(default=None, max_length=120)
    manufacturer: Optional[str] = Field(default=None, max_length=120)
    package: Optional[str] = Field(default=None, max_length=60)
    reference: Optional[str] = Field(default=None, max_length=60)
    preferred_store: Optional[str] = Field(default=None, max_length=60)
    unit_price: Optional[float] = Field(default=None, gt=0, allow_inf_nan=False)

    def to_line(self) -> BomLine:
        return BomLine(
            name=self.name,
            quantity=self.quantity,
            mpn=self.mpn,
            manufacturer=self.manufacturer,
            package=self.package,
            reference=self.reference,
            preferred_store=self.preferred_store,
            unit_price=self.unit_price,
        )


class BomDiffRequest(BaseModel):
    base_version: str = Field(default="v1", min_length=1, max_length=64)
    target_version: str = Field(default="v2", min_length=1, max_length=64)
    base_lines: list[BomLineInput] = Field(default_factory=list, max_length=500)
    target_lines: list[BomLineInput] = Field(default_factory=list, max_length=500)


@router.post("/bom/diff", response_model=BomDiffReport, summary="Compare two BOM revisions")
def compare_bom_revisions(payload: BomDiffRequest) -> BomDiffReport:
    return diff_bom_revisions(
        [line.to_line() for line in payload.base_lines],
        [line.to_line() for line in payload.target_lines],
        base_version=payload.base_version,
        target_version=payload.target_version,
    )


@router.post(
    "/analytics/procurement",
    response_model=ProcurementReport,
    summary="Generate procurement cost, shipping, and stock-risk analytics",
)
async def procurement_analytics(
    payload: OptimizeRequest,
    service: APISearchService = Depends(get_search_service),
) -> ProcurementReport:
    lines = payload.cart_lines()
    shipping = {
        store: ShippingInfo(**rule.model_dump())
        for store in get_shipping_defaults()
        if (rule := payload.shipping_overrides.get(store.lower())) is not None
    }
    try:
        result = await asyncio.to_thread(
            service.unified_client.cart_search,
            [line.query for line in lines],
            quantities=[line.quantity for line in lines],
            optional_lines=[line.optional for line in lines],
            budget=payload.budget,
            max_nodes=payload.max_nodes,
            exchange_rates=payload.rate_snapshot(),
            shipping_overrides=shipping,
            use_cache=False,
        )
    except MissingExchangeRateError:
        raise HTTPException(status_code=422, detail="The supplied exchange-rate snapshot is missing an offer currency")
    return build_procurement_report(result)


class PricePointInput(BaseModel):
    observed_at: int = Field(gt=0, strict=True)
    price: Optional[float] = Field(default=None, gt=0, allow_inf_nan=False)
    in_stock: Optional[bool] = None


class ForecastRequest(BaseModel):
    offer_id: str = Field(min_length=1, max_length=120)
    horizon_days: int = Field(default=30, ge=1, le=180, strict=True)
    observations: list[PricePointInput] = Field(default_factory=list, max_length=500)


@router.post(
    "/analytics/forecast",
    response_model=OfferForecast,
    summary="Forecast price trend and stockout probability from historical observations",
)
def procurement_forecast(payload: ForecastRequest) -> OfferForecast:
    points = [PricePoint(o.observed_at, o.price, o.in_stock) for o in payload.observations]
    return forecast_offer_procurement(payload.offer_id, points, horizon_days=payload.horizon_days)


class UniversalQueryRequest(BaseModel):
    query: str = Field(min_length=1, max_length=300)


class AnomalyRequest(BaseModel):
    observations: list[PricePointInput] = Field(default_factory=list, max_length=500)
    threshold_pct: float = Field(default=25.0, gt=0, le=1000, allow_inf_nan=False)


@router.post(
    "/analytics/parse-query",
    response_model=SearchFilters,
    summary="Parse a natural-language component query into parametric SearchFilters",
)
def parse_query(payload: UniversalQueryRequest) -> SearchFilters:
    return parse_universal_query(payload.query)


@router.post(
    "/analytics/anomalies",
    response_model=list[PriceAnomaly],
    summary="Detect abnormal price spikes or drops from historical observations",
)
def price_anomalies(payload: AnomalyRequest) -> list[PriceAnomaly]:
    points = [PricePoint(o.observed_at, o.price, o.in_stock) for o in payload.observations]
    return detect_price_anomalies(points, threshold_pct=payload.threshold_pct)


class BomExportXlsxRequest(BaseModel):
    lines: list[BomLineInput] = Field(default_factory=list, max_length=500)


class BomImportXlsxRequest(BaseModel):
    content_base64: str = Field(min_length=4, max_length=11_184_812)


@router.post("/bom/export/xlsx", summary="Export BOM lines as an Excel (.xlsx) workbook")
def export_bom_excel(payload: BomExportXlsxRequest) -> Response:
    content = export_bom_xlsx([line.to_line() for line in payload.lines])
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="bom.xlsx"'},
    )


@router.post("/bom/import/xlsx", response_model=list[BomLine], summary="Import BOM lines from a base64 Excel (.xlsx) workbook")
def import_bom_excel(payload: BomImportXlsxRequest) -> list[BomLine]:
    try:
        raw = base64.b64decode(payload.content_base64, validate=True)
        return import_bom_xlsx(raw)
    except (ValueError, binascii.Error) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
