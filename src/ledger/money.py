from decimal import Decimal, ROUND_HALF_UP


SCALE = {
    "AED": 2,
    "BHD": 3,
}


def quant(currency: str) -> Decimal:
    if currency not in SCALE:
        raise ValueError(f"Unsupported currency: {currency}")
    return Decimal("1").scaleb(-SCALE[currency])


def money(value: Decimal, currency: str) -> Decimal:
    if not value.is_finite():
        raise ValueError("Non-finite monetary amount")
    return value.quantize(quant(currency), rounding=ROUND_HALF_UP)


def fmt(value: Decimal, currency: str) -> str:
    return f"{money(value, currency):.{SCALE[currency]}f}"
