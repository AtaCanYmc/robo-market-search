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


ObservationSource = Literal["server_poll", "bom_tr", "sdk", "cli", "manual"]
MatchTypeLabel = Literal["exact", "probable", "ambiguous", "different"]
StockStatusLabel = Literal["in_stock", "out_of_stock", "preorder", "unknown"]


class CanonicalOffer(BaseModel):
    """Canonical offer contract shared between robo-market-search and bomTR."""

    id: int
    component_id: Optional[str] = None
    store_id: StoreId
    external_product_id: Optional[str] = None
    product_url: str
    title: str
    price: Optional[float] = None
    currency: str = "TRY"
    stock_status: StockStatusLabel = "unknown"
    in_stock: Optional[bool] = None
    min_order_quantity: int = 1
    pack_multiple: int = 1
    observed_at: Optional[int] = None
    confidence: Optional[float] = None


class PriceObservationRecord(BaseModel):
    """Timestamped historical price/stock observation separated from current offer state."""

    offer_id: int
    price: Optional[float] = None
    currency: str = "TRY"
    stock_status: StockStatusLabel = "unknown"
    in_stock: Optional[bool] = None
    observed_at: int
    source: ObservationSource = "server_poll"
    match_type: Optional[MatchTypeLabel] = None
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)


class RecordObservationRequest(BaseModel):
    """External price/stock observation submitted by clients such as bomTR."""

    price: Optional[PriceTarget] = None
    currency: str = Field(default="TRY", min_length=2, max_length=6)
    stock_status: StockStatusLabel = "unknown"
    in_stock: Optional[bool] = None
    observed_at: Optional[int] = Field(default=None, gt=0)
    source: ObservationSource = "bom_tr"
    match_type: Optional[MatchTypeLabel] = None
    confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)
