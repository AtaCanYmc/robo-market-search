"""Explicit, dated exchange-rate snapshots. Core never fetches rates implicitly."""

from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import TYPE_CHECKING
import xml.etree.ElementTree as ET

if TYPE_CHECKING:
    from robo_market_search.shared.models import Product

TCMB_URL = "https://www.tcmb.gov.tr/kurlar/today.xml"


class MissingExchangeRateError(ValueError):
    """A foreign-currency offer has no rate in the supplied snapshot."""


@dataclass(frozen=True)
class ExchangeRates:
    as_of: date
    try_per_unit: dict[str, Decimal]
    source: str

    def __post_init__(self) -> None:
        for code, rate in self.try_per_unit.items():
            if code != code.upper() or not rate.is_finite() or rate <= 0:
                raise ValueError("Exchange rates must have uppercase codes and finite positive values")
        if any(self.try_per_unit.get(code, Decimal(1)) != 1 for code in ("TL", "TRY")):
            raise ValueError("The TRY base rate must be one")

    def to_try(self, product: Product) -> Product:
        if product.currency.upper() in {"TL", "TRY"}:
            return product
        rate = self.try_per_unit.get(product.currency.upper())
        if rate is None:
            raise MissingExchangeRateError(f"Missing exchange rate for {product.currency}")
        price = (Decimal(str(product.price)) * rate).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        method = "ForexSelling/Unit (ROUND_HALF_UP)" if self.source == TCMB_URL else "snapshot_rate (ROUND_HALF_UP)"
        return replace(
            product,
            price=float(price),
            currency="TL",
            original_price=product.price,
            original_currency=product.currency,
            exchange_rate=str(rate),
            exchange_rate_date=self.as_of.isoformat(),
            exchange_rate_source=self.source,
            exchange_rate_method=method,
        )


def parse_tcmb(xml: str, *, today: date | None = None) -> ExchangeRates:
    if "<!DOCTYPE" in xml.upper() or "<!ENTITY" in xml.upper():
        raise ValueError("DTD and entities are not supported")
    root = ET.fromstring(xml)
    as_of = datetime.strptime(root.attrib["Tarih"], "%d.%m.%Y").date()
    age = ((today or date.today()) - as_of).days
    if age < 0 or age > 7:
        raise ValueError("TCMB snapshot must be no more than seven days old")
    rates = {"TRY": Decimal(1), "TL": Decimal(1)}
    for item in root.findall("Currency"):
        code = item.attrib["CurrencyCode"].upper()
        value = item.findtext("ForexSelling")
        if value and value.strip():
            unit = Decimal(item.findtext("Unit") or "1")
            if not unit.is_finite() or unit <= 0:
                raise ValueError("Invalid currency unit")
            rates[code] = Decimal(value) / unit
    if len(rates) == 2:
        raise ValueError("TCMB snapshot has no rates")
    return ExchangeRates(as_of, rates, TCMB_URL)


def fetch_tcmb(*, today: date | None = None) -> ExchangeRates:
    """Explicitly fetch the fixed TCMB feed; errors propagate, with no stale fallback."""
    from curl_cffi import requests

    response = requests.get(TCMB_URL, timeout=10)
    response.raise_for_status()
    return parse_tcmb(response.text, today=today)
