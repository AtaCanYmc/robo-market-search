"""Saved offer and notification contracts."""

from typing import Annotated, Literal, Optional

from pydantic import BaseModel, Field, StringConstraints

StoreId = Literal["robotistan", "robolink", "robo90", "direncnet", "ozdisan", "motorobit"]
PriceTarget = Annotated[float, Field(gt=0, le=1_000_000_000, allow_inf_nan=False)]


class WatchRequest(BaseModel):
    store: StoreId
    url: str = Field(max_length=2048)
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    target_price: Optional[PriceTarget] = None


class WatchTarget(BaseModel):
    target_price: Optional[PriceTarget]


class WatchOffer(BaseModel):
    id: int
    store: StoreId
    url: str
    title: str
    target_price: Optional[float]
    checked_at: Optional[int]
    observed_at: Optional[int]
    price: Optional[float]
    in_stock: Optional[bool]


class WatchObservation(BaseModel):
    observed_at: int
    price: Optional[float]
    in_stock: Optional[bool]


class WatchNotification(BaseModel):
    id: int
    offer_id: int
    title: str
    kind: Literal["target_price", "restock"]
    price: Optional[float]
    observed_at: int
    is_read: bool
