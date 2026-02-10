"""Utilidades monetarias."""

from decimal import Decimal, ROUND_HALF_UP


def decimalize(value: object) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
