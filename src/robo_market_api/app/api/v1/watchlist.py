"""Offer tracking and in-app notification endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response

from robo_market_api.app.models.watchlist import (
    CanonicalOffer,
    PriceObservationRecord,
    RecordObservationRequest,
    WatchNotification,
    WatchObservation,
    WatchOffer,
    WatchRequest,
    WatchTarget,
)
from robo_market_api.app.services.watchlist import Watchlist
from robo_market_service.forecasting import OfferForecast, PricePoint, forecast_offer_procurement


def private_response(response: Response) -> None:
    response.headers["Cache-Control"] = "no-store"


router = APIRouter(prefix="/watchlist", tags=["Watchlist"], dependencies=[Depends(private_response)])
WatchKey = Annotated[UUID, Header(alias="X-Watch-Key")]


def get_watchlist(request: Request) -> Watchlist:
    watchlist = getattr(request.app.state, "watchlist", None)
    if not isinstance(watchlist, Watchlist):
        raise HTTPException(503, "Watchlist storage is unavailable")
    return watchlist


Storage = Annotated[Watchlist, Depends(get_watchlist)]


@router.get("/offers")
def list_offers(key: WatchKey, watchlist: Storage) -> list[WatchOffer]:
    return watchlist.offers(key.hex)


@router.get("/canonical-offers")
def list_canonical_offers(key: WatchKey, watchlist: Storage) -> list[CanonicalOffer]:
    return watchlist.canonical_offers(key.hex)


@router.post("/offers", status_code=201)
def save_offer(payload: WatchRequest, key: WatchKey, watchlist: Storage) -> dict[str, int]:
    try:
        return {"id": watchlist.save(key.hex, payload)}
    except ValueError as error:
        raise HTTPException(422, str(error))
    except OverflowError as error:
        raise HTTPException(409, str(error))


@router.get("/offers/{offer_id}/history")
def offer_history(offer_id: int, key: WatchKey, watchlist: Storage) -> list[WatchObservation]:
    history = watchlist.history(key.hex, offer_id)
    if history is None:
        raise HTTPException(404, "Tracked offer not found")
    return history


@router.get("/offers/{offer_id}/observations")
def list_offer_observations(offer_id: int, key: WatchKey, watchlist: Storage) -> list[PriceObservationRecord]:
    observations = watchlist.observations(key.hex, offer_id)
    if observations is None:
        raise HTTPException(404, "Tracked offer not found")
    return observations


@router.get("/offers/{offer_id}/forecast", response_model=OfferForecast)
def forecast_tracked_offer(
    offer_id: int,
    key: WatchKey,
    watchlist: Storage,
    horizon_days: int = Query(default=30, ge=1, le=180),
) -> OfferForecast:
    observations = watchlist.observations(key.hex, offer_id, limit=500)
    if observations is None:
        raise HTTPException(404, "Tracked offer not found")
    points = [PricePoint(obs.observed_at, obs.price, obs.in_stock) for obs in observations]
    return forecast_offer_procurement(str(offer_id), points, horizon_days=horizon_days)


@router.post("/offers/{offer_id}/observations", status_code=201)
def record_offer_observation(
    offer_id: int,
    payload: RecordObservationRequest,
    key: WatchKey,
    watchlist: Storage,
) -> PriceObservationRecord:
    record = watchlist.record_external_observation(key.hex, offer_id, payload)
    if record is None:
        raise HTTPException(404, "Tracked offer not found")
    return record


@router.patch("/offers/{offer_id}", status_code=204)
def update_offer(offer_id: int, payload: WatchTarget, key: WatchKey, watchlist: Storage) -> Response:
    if not watchlist.set_target(key.hex, offer_id, payload.target_price):
        raise HTTPException(404, "Tracked offer not found")
    return Response(status_code=204)


@router.delete("/offers/{offer_id}", status_code=204)
def delete_offer(offer_id: int, key: WatchKey, watchlist: Storage) -> Response:
    if not watchlist.remove(key.hex, offer_id):
        raise HTTPException(404, "Tracked offer not found")
    return Response(status_code=204)


@router.get("/notifications")
def list_notifications(key: WatchKey, watchlist: Storage) -> list[WatchNotification]:
    return watchlist.notifications(key.hex)


@router.post("/notifications/{notification_id}/read", status_code=204)
def read_notification(notification_id: int, key: WatchKey, watchlist: Storage) -> Response:
    if not watchlist.mark_read(key.hex, notification_id):
        raise HTTPException(404, "Notification not found")
    return Response(status_code=204)
