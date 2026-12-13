"""Saved offer and notification contracts."""

from typing import Annotated, Literal, Optional

from pydantic import BaseModel, Field, StringConstraints, field_validator

from robo_market_search.providers.registry import default_registry

StoreId = Annotated[str, StringConstraints(strip_whitespace=True, to_lower=True, pattern=r"^[a-z0-9][a-z0-9_-]*$")]
PriceTarget = Annotated[float, Field(gt=0, le=1_000_000_000, allow_inf_nan=False)]


class WatchRequest(BaseModel):
    store: StoreId
    url: str = Field(max_length=2048)
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    target_price: Optional[PriceTarget] = None

    @field_validator("store")
    @classmethod
    def registered_store(cls, value: str) -> str:
        try:
            default_registry.get_by_key(value)
        except KeyError:
            raise ValueError("Store is not registered") from None
        return value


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
