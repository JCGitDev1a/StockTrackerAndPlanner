from decimal import Decimal, ROUND_HALF_UP


MONEY_PLACES = Decimal("0.01")
PRICE_PLACES = Decimal("0.000001")
SHARE_PLACES = Decimal("0.000001")


def quantize_money(value: Decimal | None) -> Decimal | None:
    if value is None:
        return None

    return value.quantize(MONEY_PLACES, rounding=ROUND_HALF_UP)


def quantize_price(value: Decimal | None) -> Decimal | None:
    if value is None:
        return None

    return value.quantize(PRICE_PLACES, rounding=ROUND_HALF_UP)


def quantize_shares(value: Decimal | None) -> Decimal | None:
    if value is None:
        return None

    return value.quantize(SHARE_PLACES, rounding=ROUND_HALF_UP)


PAYMENTS_PER_YEAR = {
    "monthly": Decimal("12"),
    "quarterly": Decimal("4"),
    "semiannual": Decimal("2"),
    "annual": Decimal("1"),
}

FREQUENCY_ALIASES = {
    "semi-annual": "semiannual",
    "semi_annually": "semiannual",
    "annually": "annual",
}


def normalize_dividend_frequency(value: str) -> str:
    frequency = value.lower().strip()
    frequency = FREQUENCY_ALIASES.get(frequency, frequency)

    if frequency not in PAYMENTS_PER_YEAR:
        raise ValueError(
            "Dividend frequency must be one of: "
            + ", ".join(PAYMENTS_PER_YEAR)
        )

    return frequency


def annualization_factor(dividend_frequency: str | None) -> Decimal:
    """Payments per year. An unknown frequency counts as quarterly."""
    if dividend_frequency is None:
        return PAYMENTS_PER_YEAR["quarterly"]

    try:
        return PAYMENTS_PER_YEAR[normalize_dividend_frequency(dividend_frequency)]
    except ValueError:
        return PAYMENTS_PER_YEAR["quarterly"]
