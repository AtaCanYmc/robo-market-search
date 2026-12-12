"""
Pydantic Request Schemas.
"""

from datetime import date
from decimal import Decimal
from typing import Annotated, Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field, StringConstraints, model_validator
from pydantic_core import PydanticCustomError

from robo_market_search.shared.components import SearchFilters
from robo_market_search.shared.currency import ExchangeRates
from robo_market_search.unified.client import shipping_defaults
from robo_market_service.component_alternatives import catalog_component


class SearchRequest(BaseModel):
    """
    Search request payload for unified or multi-store product queries.
    """

    filters: Optional[SearchFilters] = None

    query: str = Field(
        ...,
        min_length=1,
        description="Product search keyword (e.g. 'ESP32-WROOM', 'Arduino Uno')",
        json_schema_extra={"example": "ESP32"},
    )
    limit: Optional[int] = Field(
        default=None,
        ge=1,
        le=100,
        description="Maximum number of results to return per store",
        json_schema_extra={"example": 5},
    )
    sort_by_price: bool = Field(
        default=True, description="Whether to sort results by price in ascending order", json_schema_extra={"example": True}
    )
    use_cache: bool = Field(
        default=True,
        description="Whether to utilize SQLite search cache in service layer",
        json_schema_extra={"example": True},
    )
    expand_synonyms: bool = Field(
        default=True, description="Whether to perform electronic term synonym expansion", json_schema_extra={"example": True}
    )


class BatchSearchRequest(BaseModel):
    """
    Batch search request payload for multiple products.
    """

    queries: List[str] = Field(
        ...,
        min_length=1,
        max_length=20,
        description="List of search queries",
        json_schema_extra={"example": ["ESP32", "Relay 5V", "OLED 0.96"]},
    )
    limit: Optional[int] = Field(
        default=5, ge=1, le=50, description="Max results per query per store", json_schema_extra={"example": 5}
    )


class ProviderSearchRequest(BaseModel):
    """
    Search request targeting a specific store provider.
    """

    query: str = Field(
        ..., min_length=1, description="Search term for the targeted store provider", json_schema_extra={"example": "ESP32"}
    )
    limit: Optional[int] = Field(
        default=None, ge=1, le=50, description="Maximum items to retrieve", json_schema_extra={"example": 5}
    )


CartQuery = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
CartQuantity = Annotated[int, Field(strict=True, ge=1, le=1_000_000)]


class CartLineRequest(BaseModel):
    query: CartQuery
    quantity: CartQuantity = 1
    optional: bool = False
    exact_mpn: bool = Field(default=False, description="Require a verified offer for this catalog order code")

    @model_validator(mode="after")
    def validate_exact_mpn(self) -> "CartLineRequest":
        if self.exact_mpn:
            component = catalog_component(self.query)
            if component is None:
                raise PydanticCustomError("cart_exact_mpn", "Exact MPN lines require a supported catalog order code")
            self.query = component.mpn
        return self


class CartShippingRequest(BaseModel):
    flat_rate: float = Field(ge=0, allow_inf_nan=False)
    free_shipping_min: float = Field(ge=0, allow_inf_nan=False)


class OptimizeRequest(BaseModel):
    """Cart lines, with support for the original list of names and quantity map."""

    items: List[Union[CartLineRequest, CartQuery]] = Field(min_length=1, max_length=50)
    quantities: Optional[Dict[CartQuery, CartQuantity]] = None
    shipping_overrides: Dict[str, CartShippingRequest] = Field(default_factory=dict)
    budget: Optional[float] = Field(default=None, ge=0, allow_inf_nan=False)
    max_nodes: int = Field(default=100_000, ge=1, le=1_000_000, strict=True)
    exchange_rates: Optional[Dict[str, Decimal]] = None
    exchange_rate_date: Optional[date] = None

    def rate_snapshot(self) -> Optional[ExchangeRates]:
        if self.exchange_rates is None:
            return None
        if self.exchange_rate_date is None:
            raise ValueError("Exchange rate date is required")
        return ExchangeRates(self.exchange_rate_date, self.exchange_rates, source="request")

    @model_validator(mode="after")
    def validate_cart_options(self) -> "OptimizeRequest":
        if (self.exchange_rates is None) != (self.exchange_rate_date is None):
            raise ValueError("Exchange rates and date must be supplied together")
        self.rate_snapshot()
        legacy_queries = {item for item in self.items if isinstance(item, str)}
        if self.quantities and self.quantities.keys() - legacy_queries:
            raise PydanticCustomError("cart_quantity_key", "Quantity overrides must match a string item")
        if self.shipping_overrides.keys() - {store.lower() for store in shipping_defaults()}:
            raise PydanticCustomError("cart_store_id", "Shipping overrides must use known lowercase store IDs")
        return self

    def cart_lines(self) -> List[CartLineRequest]:
        quantities = self.quantities or {}
        return [
            CartLineRequest(query=item, quantity=quantities.get(item, 1)) if isinstance(item, str) else item
            for item in self.items
        ]


class AgentRequest(BaseModel):
    """
    AI Agent analysis or BOM generation request with Bring Your Own API Key (BYOK) support.
    Supports standard OpenAI connection schema (base_url, api_key, model_name, etc.).
    """

    prompt: str = Field(
        ...,
        min_length=3,
        description="Natural language hardware requirement or project description",
        json_schema_extra={"example": "I want to build a smart plant watering system with WiFi."},
    )
    project_type: Optional[str] = Field(
        default=None, description="Optional project category", json_schema_extra={"example": "IoT / Smart Home"}
    )
    budget: Optional[float] = Field(default=None, description="Target budget in TRY", json_schema_extra={"example": 500.0})
    api_key: Optional[str] = Field(
        default=None,
        description="Bring Your Own API Key (OpenAI, OpenRouter, DeepSeek, Groq, etc.)",
        json_schema_extra={"example": "sk-proj-..."},
    )
    base_url: Optional[str] = Field(
        default=None,
        description="OpenAI-compatible API Base URL (e.g. https://api.openai.com/v1, https://openrouter.ai/api/v1, http://localhost:11434/v1)",
        json_schema_extra={"example": "https://api.openai.com/v1"},
    )
    provider: Optional[str] = Field(
        default=None,
        description="LLM Provider: openai (default when omitted, supports any OpenAI-compatible endpoint), deepseek, groq, gemini, anthropic, ollama, mock",
        json_schema_extra={"example": "openai"},
    )
    model_name: Optional[str] = Field(
        default=None,
        description="Model name override (e.g. gpt-4o, deepseek-chat, llama-3.3-70b-versatile)",
        json_schema_extra={"example": "gpt-4o"},
    )
    temperature: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=2.0,
        description="Sampling temperature for LLM generation",
        json_schema_extra={"example": 0.2},
    )
    openai_config: Optional[Dict[str, Any]] = Field(
        default=None,
        description="Optional full OpenAI connection schema configuration object",
    )
