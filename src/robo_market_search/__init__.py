from importlib.metadata import PackageNotFoundError, version

from .direncnet.client import DirencnetClient
from .motorobit.client import MotorobitClient
from .ozdisan.client import OzdisanClient
from .robo90.client import Robo90Client
from .robolink.client import RobolinkClient
from .robotistan.client import RobotistanClient
from .search.api import search, search_multiple, search_provider
from .shared.components import CanonicalComponent, SearchFilters, ValueRange, VendorOffer
from .shared.currency import ExchangeRates, fetch_tcmb, parse_tcmb
from .shared.exceptions import (
    CaptchaDetectedError,
    NetworkError,
    ParsingError,
    PartialResponseError,
    RateLimitError,
    RoboMarketError,
    SchemaDriftError,
    StoreUnavailableError,
    TimeoutError,
)
from .shared.models import (
    CartItemResult,
    CartSearchResult,
    Product,
    ShippingInfo,
    SplitAssignment,
    SplitCombination,
    SplitStoreGroup,
    StockStatus,
    StoreCartSummary,
)
from .unified.client import UnifiedSearchClient

# Convenient alias for Developer Experience (DX)
Client = UnifiedSearchClient

try:
    __version__ = version("robo-market-search")
except PackageNotFoundError:
    __version__ = "1.13.0"  # x-release-please-version

__all__ = [
    "CanonicalComponent",
    "CaptchaDetectedError",
    "CartItemResult",
    "CartSearchResult",
    "Client",
    "DirencnetClient",
    "ExchangeRates",
    "MotorobitClient",
    "NetworkError",
    "OzdisanClient",
    "ParsingError",
    "PartialResponseError",
    "Product",
    "RateLimitError",
    "Robo90Client",
    "RoboMarketError",
    "RobolinkClient",
    "RobotistanClient",
    "SchemaDriftError",
    "SearchFilters",
    "ShippingInfo",
    "SplitAssignment",
    "SplitCombination",
    "SplitStoreGroup",
    "StockStatus",
    "StoreCartSummary",
    "StoreUnavailableError",
    "TimeoutError",
    "UnifiedSearchClient",
    "ValueRange",
    "VendorOffer",
    "__version__",
    "fetch_tcmb",
    "parse_tcmb",
    "search",
    "search_multiple",
    "search_provider",
]
