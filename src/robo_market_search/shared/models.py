from collections.abc import Mapping
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from typing import Any, List, Literal, Optional, Tuple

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

    def __post_init__(self) -> None:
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
        return 0.0 if round(subtotal, 2) >= round(self.free_shipping_min, 2) else round(self.flat_rate, 2)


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
