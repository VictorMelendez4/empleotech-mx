from decimal import ROUND_HALF_UP, Decimal

MIN_VALID_MONTHLY_MXN = Decimal("5000")
MAX_VALID_MONTHLY_MXN = Decimal("350000")


def _to_decimal(value: float | int | Decimal | None) -> Decimal | None:
    if value is None:
        return None
    try:
        dec = Decimal(str(value))
    except Exception:
        return None
    return dec if dec > 0 else None


def normalize_salary_to_monthly_mxn(
    salary_min: float | None,
    salary_max: float | None,
    currency: str | None,
    period: str | None,
    usd_to_mxn_rate: float = 18.5,
) -> tuple[Decimal | None, Decimal | None, str | None, Decimal | None, Decimal | None]:
    """Normalize raw salary bounds into gross monthly MXN while keeping original figures."""
    raw_min = _to_decimal(salary_min)
    raw_max = _to_decimal(salary_max)
    if raw_min is None and raw_max is None:
        return None, None, None, None, None

    if raw_min is not None and raw_max is not None and raw_min > raw_max:
        raw_min, raw_max = raw_max, raw_min

    curr = (currency or "MXN").upper().strip()
    rate = Decimal(str(usd_to_mxn_rate))
    divisor = Decimal("12") if _is_yearly(raw_min, raw_max, curr, period) else Decimal("1")

    def _convert(amount: Decimal | None) -> Decimal | None:
        if amount is None:
            return None
        monthly = amount / divisor
        if curr == "USD":
            mxn = monthly * rate
        elif curr == "EUR":
            mxn = monthly * (rate * Decimal("1.08"))
        elif curr == "MXN":
            mxn = monthly
        else:
            return None
        mxn = mxn.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        if mxn < MIN_VALID_MONTHLY_MXN or mxn > MAX_VALID_MONTHLY_MXN:
            return None
        return mxn

    mxn_min = _convert(raw_min)
    mxn_max = _convert(raw_max)
    if mxn_min is None and mxn_max is None:
        return None, None, curr, raw_min, raw_max

    return mxn_min, mxn_max, curr, raw_min, raw_max


def _is_yearly(
    raw_min: Decimal | None,
    raw_max: Decimal | None,
    currency: str,
    period: str | None,
) -> bool:
    if period:
        p = period.lower().strip()
        if p in ("year", "yearly", "annual", "annually"):
            return True
        if p in ("month", "monthly"):
            return False

    probe = raw_max or raw_min or Decimal("0")
    if currency in ("USD", "EUR") and probe >= Decimal("20000"):
        return True
    return bool(currency == "MXN" and probe >= Decimal("360000"))
