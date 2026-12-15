from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any, List, Literal, Optional, Tuple, TypedDict

from robo_market_search.shared.components import CanonicalComponent, VendorOffer
from robo_market_search.shared.money import cents

StockStatus = Literal["in_stock", "out_of_stock", "preorder", "unknown"]


def stock_status_from_data(data: Mapping[str, Any]) -> Optional[StockStatus]:
    """Read explicit availability metadata without inferring it from a product title."""
    if data.get("preOrder") is True or data.get("isPreOrder") is True:
        return "preorder"
    if data.get("outOfStock") is True:
        return "out_of_stock"
    raw = data.get("stockStatus") or data.get("availability")
    if not isinstance(raw, str):
        return None
    value = raw.rsplit("/", 1)[-1].lower().replace("_", "").replace("-", "").replace(" ", "")
    statuses: dict[str, StockStatus] = {
        "instock": "in_stock",
        "outofstock": "out_of_stock",
        "soldout": "out_of_stock",
        "preorder": "preorder",
        "backorder": "preorder",
        "unknown": "unknown",
    }
    return statuses.get(value, "unknown")


@dataclass
class Product:
    name: str
    price: float
    currency: str
    url: str
    store: str
    image_url: str = ""
    in_stock: bool = True
    stock_quantity: Optional[int] = None
    stock_confirmed: bool = True
    stock_status: Optional[StockStatus] = None

    mpn: Optional[str] = None
    sku: Optional[str] = None
    manufacturer: Optional[str] = None
    package: Optional[str] = None
    footprint: Optional[str] = None
    specifications: dict[str, float] = field(default_factory=dict)
    component: Optional[CanonicalComponent] = None
    minimum_order_quantity: int = 1
    order_multiple: int = 1
    original_price: Optional[float] = None
    original_currency: Optional[str] = None
    exchange_rate: Optional[str] = None
    exchange_rate_date: Optional[str] = None
    exchange_rate_source: Optional[str] = None
    exchange_rate_method: Optional[str] = None

    def to_offer(self) -> VendorOffer:
        return VendorOffer(
            self.component,
            self.store,
            self.url,
            Decimal(str(self.price)),
            self.currency,
            self.stock_status or "unknown",
            self.stock_quantity,
            self.minimum_order_quantity,
            self.order_multiple,
        )

    def __post_init__(self) -> None:
        if any(type(value) is not int or value < 1 for value in (self.minimum_order_quantity, self.order_multiple)):
            raise ValueError("MOQ and order multiple must be positive integers")
        if self.stock_status is None:
            if not self.stock_confirmed:
                self.stock_status = "unknown"
            elif not self.in_stock or self.stock_quantity == 0:
                self.stock_status = "out_of_stock"
            else:
                self.stock_status = "in_stock"
        if self.stock_status not in {"in_stock", "out_of_stock", "preorder", "unknown"}:
            raise ValueError("Unknown stock status")
        if self.stock_status == "in_stock" and self.stock_quantity == 0:
            self.stock_status = "out_of_stock"
        self.in_stock = self.stock_status == "in_stock"
        self.stock_confirmed = self.stock_status != "unknown"


def parse_stock_quantity(value: object) -> Optional[int]:
    """Read a reported inventory count without turning unknown stock into zero."""
    try:
        count = Decimal(str(value))
    except InvalidOperation:
        return None
    if count.is_finite() and count >= 0 and count == count.to_integral_value():
        return int(count)
    return None


@dataclass
class ShippingInfo:
    flat_rate: float = 0.0
    free_shipping_min: float = 0.0

    def cost(self, subtotal: float) -> float:
        return 0.0 if cents(subtotal) >= cents(self.free_shipping_min) else cents(self.flat_rate) / 100


@dataclass
class CartItemResult:
    """Best price found for a single query/item in a specific store."""

    query: str
    product: Optional[Product] = None
    price: float = 0.0
    found: bool = False
    line_index: int = 0
    quantity: int = 1


@dataclass
class StoreCartSummary:
    """Breakdown of all items in a single store."""

    store: str
    items: List[CartItemResult]
    total_price: float = 0.0
    shipping_cost: float = 0.0
    total_with_shipping: float = 0.0
    missing_items: List[str] = field(default_factory=list)
    has_all_items: bool = False
    free_shipping_min: float = 0.0


@dataclass
class SplitAssignment:
    """One item→store assignment in a split purchase."""

    query: str
    store: str
    price: float
    product: Product
    line_index: int = 0
    quantity: int = 1


@dataclass
class SplitStoreGroup:
    """Group of items bought from the same store in a split."""

    store: str
    items: List[SplitAssignment]
    subtotal: float = 0.0
    shipping: float = 0.0
    total: float = 0.0


@dataclass
class SplitCombination:
    """A complete split-purchase plan covering all items."""

    groups: List[SplitStoreGroup]
    grand_total: float = 0.0


@dataclass
class CartSearchResult:
    """Overall cart search result across all stores."""

    queries: List[str]
    store_summaries: List[StoreCartSummary]
    cheapest_store: Optional[StoreCartSummary] = None
    best_split: Optional[SplitCombination] = None
    unassigned_line_indices: List[int] = field(default_factory=list)
    omitted_optional_line_indices: List[int] = field(default_factory=list)
    optimization_status: Literal["optimal", "feasible", "infeasible", "limit_reached"] = "feasible"
    explored_nodes: int = 0
    budget: Optional[float] = None
    searched_stores: List[str] = field(default_factory=list)
    candidate_counts: List[int] = field(default_factory=list)
    exchange_rate_info: Optional[dict[str, Any]] = None
    scope_note: Optional[str] = None

    def best_overall(self) -> Tuple[str, float]:
        """Return (label, total) for the cheapest option overall (single or split)."""
        best_total = float("inf")
        best_label = ""

        for s in self.store_summaries:
            if s.has_all_items and s.total_with_shipping < best_total:
                best_total = s.total_with_shipping
                best_label = f"{s.store} (tek market)"

        if self.best_split and self.best_split.grand_total < best_total:
            best_total = self.best_split.grand_total
            best_label = "bölünmüş sipariş"

        return best_label, best_total


class VendorMetadata(TypedDict):
    mpn: Optional[str]
    sku: Optional[str]
    manufacturer: Optional[str]
    package: Optional[str]
    footprint: Optional[str]
    minimum_order_quantity: int
    order_multiple: int


def vendor_metadata(data: Mapping[str, object]) -> VendorMetadata:
    """Read explicit supplier fields without interpreting a local SKU as an MPN."""

    def text(*keys: str) -> Optional[str]:
        for key in keys:
            value = data.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
        return None

    def quantity(*keys: str) -> int:
        value = next((data[key] for key in keys if key in data), 1)
        parsed = parse_stock_quantity(value)
        if parsed is None or parsed < 1 or isinstance(value, bool):
            raise ValueError("Invalid supplier order constraint")
        return parsed

    return VendorMetadata(
        mpn=text("mpn", "manufacturerPartNumber"),
        sku=text("sku", "productCode"),
        manufacturer=text("manufacturer"),
        package=text("package"),
        footprint=text("footprint"),
        minimum_order_quantity=quantity("minimum_order_quantity", "minimumOrderQuantity", "moq"),
        order_multiple=quantity("order_multiple", "orderMultiple"),
    )
