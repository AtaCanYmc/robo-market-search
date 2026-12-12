"""Cart optimization API."""

import asyncio
from functools import partial
from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException

from robo_market_api.app.dependencies.services import get_search_service
from robo_market_api.app.models.requests import OptimizeRequest
from robo_market_api.app.models.responses import ErrorResponse, OptimizationResponse
from robo_market_api.app.services.search_service import APISearchService
from robo_market_search.shared.currency import MissingExchangeRateError
from robo_market_search.shared.models import ShippingInfo
from robo_market_search.unified.client import shipping_defaults as get_shipping_defaults
from robo_market_service.component_alternatives import VERIFIED_OFFER_SEARCH_LIMIT, catalog_component, is_verified_offer

router = APIRouter(prefix="/optimize", tags=["Cart Optimization"])


@router.get("/shipping", summary="Get Default Cart Shipping Rules")
async def shipping_defaults() -> dict[str, ShippingInfo]:
    return {store.lower(): rule for store, rule in get_shipping_defaults().items()}


@router.post(
    "",
    response_model=OptimizationResponse,
    responses={422: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Optimize Multi-Item Component Cart Across Stores",
)
async def optimize_cart(
    payload: OptimizeRequest,
    service: APISearchService = Depends(get_search_service),
) -> OptimizationResponse:
    lines = payload.cart_lines()
    shipping = {
        store: ShippingInfo(**rule.model_dump())
        for store in get_shipping_defaults()
        if (rule := payload.shipping_overrides.get(store.lower())) is not None
    }
    offer_filters = {
        index: partial(is_verified_offer, component, quantity=line.quantity)
        for index, line in enumerate(lines)
        if line.exact_mpn and (component := catalog_component(line.query)) is not None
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
            offer_filters=offer_filters,
            limit_per_store=VERIFIED_OFFER_SEARCH_LIMIT if offer_filters else 5,
            shipping_overrides=shipping,
            use_cache=False,
        )
    except MissingExchangeRateError:
        raise HTTPException(status_code=422, detail="The supplied exchange-rate snapshot is missing an offer currency")
    recommended: Optional[Literal["single_store", "split"]] = None
    total_cost = None
    if result.best_split and (
        result.omitted_optional_line_indices
        or result.cheapest_store is None
        or result.best_split.grand_total < result.cheapest_store.total_with_shipping
    ):
        recommended = "split"
        total_cost = result.best_split.grand_total
    elif result.cheapest_store:
        recommended = "single_store"
        total_cost = result.cheapest_store.total_with_shipping

    return OptimizationResponse(
        message="Cart optimization processed" if recommended else "No complete cart found",
        total_cost=total_cost,
        recommended=recommended,
        details=result,
    )
