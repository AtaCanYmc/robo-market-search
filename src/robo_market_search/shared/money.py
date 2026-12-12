"""Currency amounts at the purchasing boundary use integer minor units."""

from decimal import ROUND_HALF_UP, Decimal


def cents(value: float) -> int:
    amount = Decimal(str(value))
    if not amount.is_finite() or amount < 0:
        raise ValueError("Money must be finite and nonnegative")
    return int((amount * 100).quantize(Decimal(1), rounding=ROUND_HALF_UP))
