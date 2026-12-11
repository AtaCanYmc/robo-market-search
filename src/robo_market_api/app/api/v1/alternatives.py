"""Component comparisons and verified in-stock offers."""

import asyncio
import logging
from math import isfinite
from typing import Annotated, Literal, Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, StringConstraints

from robo_market_api.app.dependencies.services import get_search_service
from robo_market_api.app.services.search_service import APISearchService
from robo_market_service.component_alternatives import ComparisonStatus, Component, compare_components, matches_listing

router = APIRouter(prefix="/alternatives", tags=["Component Alternatives"])
logger = logging.getLogger(__name__)

Uncertainty = Literal["board_supply", "logic_thresholds", "output_drive", "timing", "temperature", "footprint_tolerances"]


class AlternativesRequest(BaseModel):
    identifier: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    supply_v: Optional[float] = Field(default=None, gt=0, le=100, allow_inf_nan=False)
    required_quantity: int = Field(default=1, ge=1, le=1_000_000, strict=True)


class AlternativeOffer(BaseModel):
    store: str
    title: str
    url: str
    price: float
    stock_quantity: Optional[int]


class AlternativeCandidate(BaseModel):
    component: Component
    offers: list[AlternativeOffer]
    stock_status: Literal["in_stock", "unverified", "lookup_failed"]


class AlternativesResponse(BaseModel):
    status: ComparisonStatus
    reference: Optional[Component]
    supply_v: Optional[float]
    required_quantity: int
    candidates: list[AlternativeCandidate]
    uncertainties: list[Uncertainty]


def lookup_candidate(component: Component, service: APISearchService, quantity: int) -> AlternativeCandidate:
    try:
        products = service.unified_client.search(component.mpn, limit_per_store=6, use_cache=False)
    except Exception:
        logger.exception("Alternative offer lookup failed for %s", component.mpn)
        return AlternativeCandidate(component=component, offers=[], stock_status="lookup_failed")
    offers = sorted(
        (
            AlternativeOffer(
                store=product.store,
                title=product.name,
                url=product.url,
                price=product.price,
                stock_quantity=product.stock_quantity,
            )
            for product in products
            if product.in_stock is True
            and product.stock_confirmed
            and (product.stock_quantity if product.stock_quantity is not None else 1) >= quantity
            and product.currency.upper() in {"TRY", "TL"}
            and isfinite(product.price)
            and product.price > 0
            and product.url.startswith(("http://", "https://"))
            and matches_listing(component, product.name, getattr(product, "sku", None))
        ),
        key=lambda offer: offer.price,
    )
    unique: dict[tuple[str, str], AlternativeOffer] = {}
    for offer in offers:
        unique.setdefault((offer.store, offer.url), offer)
    return AlternativeCandidate(
        component=component,
        offers=list(unique.values())[:5],
        stock_status="in_stock" if offers else "unverified",
    )


@router.post("", response_model=AlternativesResponse, summary="Compare datasheet-backed component alternatives")
async def alternatives(
    payload: AlternativesRequest,
    service: APISearchService = Depends(get_search_service),
) -> AlternativesResponse:
    comparison = compare_components(payload.identifier, payload.supply_v)
    candidates = await asyncio.gather(
        *(
            asyncio.to_thread(lookup_candidate, component, service, payload.required_quantity)
            for component in comparison.candidates
        )
    )
    uncertainties: list[Uncertainty] = ["logic_thresholds", "output_drive", "timing", "temperature", "footprint_tolerances"]
    if payload.supply_v is None:
        uncertainties.insert(0, "board_supply")
    return AlternativesResponse(
        status=comparison.status,
        reference=comparison.reference,
        supply_v=payload.supply_v,
        required_quantity=payload.required_quantity,
        candidates=sorted(candidates, key=lambda candidate: not candidate.offers),
        uncertainties=uncertainties if candidates else [],
    )
