"""Decimal-only currency conversion and amount validation."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
import re
from typing import Mapping

from rate_provider import RateQuote, RateSet


SUPPORTED_CURRENCIES = {
    "MDL": "Лей Молдовы",
    "EUR": "Евро",
    "USD": "Доллар США",
    "RON": "Румынский лей",
    "UAH": "Украинская гривна",
    "GBP": "Фунт стерлингов",
}
NO_EXTERNAL_RATE = "Без внешнего курса"
_AMOUNT_PATTERN = re.compile(r"(?:\d+(?:[.,]\d*)?|[.,]\d+)\Z")


class ConversionError(ValueError):
    """Raised when an amount or conversion request is invalid."""


@dataclass(frozen=True)
class Currency:
    code: str
    display_name_ru: str


@dataclass(frozen=True)
class ConversionRequest:
    amount: Decimal
    source_currency: str
    target_currency: str


@dataclass(frozen=True)
class ConversionResult:
    exact_amount: Decimal
    display_amount: str
    source_currency: str
    target_currency: str
    target_per_source_rate: Decimal
    display_rate: str
    rate_date: date | None
    source: str
    is_cached: bool


def parse_amount(value: str) -> Decimal:
    """Parse a positive decimal amount allowing either comma or period."""
    normalized = value.strip()
    if not normalized or not _AMOUNT_PATTERN.fullmatch(normalized):
        raise ConversionError("Введите корректную сумму.")
    try:
        amount = Decimal(normalized.replace(",", "."))
    except InvalidOperation as error:
        raise ConversionError("Введите корректную сумму.") from error
    if not amount.is_finite() or amount <= 0:
        raise ConversionError("Сумма должна быть больше нуля.")
    return amount


def convert(
    request: ConversionRequest,
    rates: Mapping[str, RateQuote] | RateSet | None = None,
    *,
    is_cached: bool = False,
) -> ConversionResult:
    """Convert through MDL rates and round only values intended for display."""
    if not isinstance(request.amount, Decimal) or not request.amount.is_finite():
        raise ConversionError("Сумма должна быть конечным десятичным числом.")
    if request.amount <= 0:
        raise ConversionError("Сумма должна быть больше нуля.")
    if request.source_currency not in SUPPORTED_CURRENCIES:
        raise ConversionError("Неизвестная исходная валюта.")
    if request.target_currency not in SUPPORTED_CURRENCIES:
        raise ConversionError("Неизвестная целевая валюта.")

    if request.source_currency == request.target_currency:
        with localcontext() as context:
            context.prec = max(50, len(request.amount.as_tuple().digits) + 10)
            exact = +request.amount
            display_amount = format(
                exact.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), ".2f"
            )
        return ConversionResult(
            exact_amount=exact,
            display_amount=display_amount,
            source_currency=request.source_currency,
            target_currency=request.target_currency,
            target_per_source_rate=Decimal("1"),
            display_rate="1",
            rate_date=None,
            source=NO_EXTERNAL_RATE,
            is_cached=False,
        )

    if rates is None:
        raise ConversionError("Курсы валют недоступны.")

    rate_set = rates if isinstance(rates, RateSet) else None
    rate_map = rate_set.rates if rate_set is not None else rates

    def mdl_per_unit(currency_code: str) -> Decimal:
        if currency_code == "MDL":
            return Decimal("1")
        quote = rate_map.get(currency_code)
        if quote is None:
            raise ConversionError(f"Курс {currency_code} недоступен.")
        try:
            value = quote.value_mdl
            nominal = quote.nominal
            if not isinstance(value, Decimal) or not value.is_finite():
                raise ValueError
            if isinstance(nominal, bool) or not isinstance(nominal, int) or nominal <= 0:
                raise ValueError
            if value <= 0:
                raise ValueError
            return value / Decimal(nominal)
        except (AttributeError, TypeError, ValueError, InvalidOperation) as error:
            raise ConversionError(f"Некорректный курс {currency_code}.") from error

    precision = max(50, len(request.amount.as_tuple().digits) + 50)
    with localcontext() as context:
        context.prec = precision
        source_rate = mdl_per_unit(request.source_currency)
        target_rate = mdl_per_unit(request.target_currency)
        rate = source_rate / target_rate
        exact = request.amount * rate
        try:
            amount_display = format(
                exact.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP), ".2f"
            )
            rounded_rate = rate.quantize(
                Decimal("0.000001"), rounding=ROUND_HALF_UP
            )
        except InvalidOperation as error:
            raise ConversionError("Сумма слишком велика для отображения.") from error
        rate_display = format(rounded_rate, "f").rstrip("0").rstrip(".") or "0"

    rate_date = getattr(rate_set, "rate_date", None)
    source = getattr(rate_set, "source", "BNM")
    return ConversionResult(
        exact_amount=exact,
        display_amount=amount_display,
        source_currency=request.source_currency,
        target_currency=request.target_currency,
        target_per_source_rate=rate,
        display_rate=rate_display,
        rate_date=rate_date,
        source=source,
        is_cached=is_cached,
    )
