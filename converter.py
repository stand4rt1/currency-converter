"""Pure Decimal currency conversion, amount validation, and display formatting."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Context, Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
import re
from types import MappingProxyType
from typing import Mapping

from rate_provider import BNM_SOURCE, RateQuote, RateSet


MIN_DECIMAL_PRECISION = 50
AMOUNT_QUANTIZER = Decimal("0.01")
RATE_QUANTIZER = Decimal("0.000001")
NO_EXTERNAL_RATE_SOURCE_RU = "Внешний курс не требуется (1:1)"

_NEGATIVE_AMOUNT_PATTERN = re.compile(r"^-(?:\d+(?:[.,]\d+)?|[.,]\d+)$")
_POSITIVE_OR_ZERO_AMOUNT_PATTERN = re.compile(r"^(?:\d+(?:[.,]\d+)?|[.,]\d+)$")


@dataclass(frozen=True)
class Currency:
    """Supported currency metadata with ISO code and Russian display name."""

    code: str
    display_name_ru: str


SUPPORTED_CURRENCIES: tuple[Currency, ...] = (
    Currency("MDL", "Молдавский лей"),
    Currency("EUR", "Евро"),
    Currency("USD", "Доллар США"),
    Currency("RON", "Румынский лей"),
    Currency("UAH", "Украинская гривна"),
    Currency("GBP", "Фунт стерлингов"),
)

CURRENCY_BY_CODE: Mapping[str, Currency] = MappingProxyType(
    {currency.code: currency for currency in SUPPORTED_CURRENCIES}
)
SUPPORTED_CURRENCY_CODES: tuple[str, ...] = tuple(
    currency.code for currency in SUPPORTED_CURRENCIES
)


class ConversionError(Exception):
    """Base error for domain validation and conversion failures."""


class ValidationError(ConversionError):
    """Raised when user input (amount or currency selection) is invalid."""


class MissingRateError(ConversionError):
    """Raised when a required currency quote is missing from the supplied RateSet."""


@dataclass(frozen=True)
class ConversionRequest:
    """Validated user request for converting an amount between two currencies."""

    amount: Decimal
    source_currency: str
    target_currency: str

    def __post_init__(self) -> None:
        if (
            not isinstance(self.amount, Decimal)
            or not self.amount.is_finite()
            or self.amount <= Decimal("0")
        ):
            raise ValidationError("Сумма должна быть положительным числом больше нуля.")
        validate_currency_code(self.source_currency)
        validate_currency_code(self.target_currency)


@dataclass(frozen=True)
class ConversionResult:
    """Exact and display-formatted currency conversion result with metadata."""

    exact_amount: Decimal
    display_amount: Decimal
    target_per_source_rate: Decimal
    display_rate: Decimal
    rate_date: date | None
    source: str
    is_cached: bool


def validate_currency_code(code: str) -> str:
    """Verify that code is one of the supported ISO currency codes."""
    if not isinstance(code, str) or code not in CURRENCY_BY_CODE:
        raise ValidationError(f"Неподдерживаемая валюта: {code}.")
    return code


def parse_amount(raw_amount: str) -> Decimal:
    """Parse and validate user amount text into an exact positive Decimal."""
    if not isinstance(raw_amount, str):
        raise ValidationError("Введите сумму числом.")

    text = raw_amount.strip()
    if not text:
        raise ValidationError("Введите сумму для конвертации.")

    if _NEGATIVE_AMOUNT_PATTERN.match(text):
        raise ValidationError("Сумма должна быть положительным числом больше нуля.")

    if not _POSITIVE_OR_ZERO_AMOUNT_PATTERN.match(text):
        raise ValidationError(
            "Введите корректное положительное число (используйте точку или запятую "
            "для дробной части, без пробелов и разделителей разрядов)."
        )

    normalized = text.replace(",", ".")
    try:
        amount = Decimal(normalized)
    except InvalidOperation as exc:
        raise ValidationError("Не удалось распознать введённую сумму.") from exc

    if not amount.is_finite() or amount <= Decimal("0"):
        raise ValidationError("Сумма должна быть больше нуля.")

    return amount


def build_conversion_request(
    raw_amount: str,
    source_currency: str,
    target_currency: str,
) -> ConversionRequest:
    """Validate raw UI inputs and return a ConversionRequest."""
    amount = parse_amount(raw_amount)
    src = validate_currency_code(source_currency)
    dst = validate_currency_code(target_currency)
    return ConversionRequest(
        amount=amount,
        source_currency=src,
        target_currency=dst,
    )


def _significant_digits(value: Decimal) -> int:
    return len(value.as_tuple().digits)


def _calculation_context(*values: Decimal) -> Context:
    max_digits = max((_significant_digits(v) for v in values), default=0)
    precision = max(MIN_DECIMAL_PRECISION, max_digits + 30)
    return Context(prec=precision, rounding=ROUND_HALF_UP)


def _trim_fractional_zeros(value: Decimal) -> Decimal:
    """Remove trailing zeros after the decimal point without turning integers into scientific form."""
    text = format(value, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return Decimal(text)


def normalize_quote(quote: RateQuote, *, context: Context | None = None) -> Decimal:
    """Convert a BNM RateQuote into MDL per one unit of foreign currency."""
    if not isinstance(quote, RateQuote):
        raise MissingRateError("Отсутствует корректная котировка валюты.")
    ctx = context if context is not None else _calculation_context(quote.value_mdl)
    with localcontext(ctx):
        return quote.value_mdl / Decimal(quote.nominal)


def _resolve_mdl_per_unit(
    currency_code: str,
    rate_set: RateSet,
    context: Context,
) -> Decimal:
    if currency_code == "MDL":
        return Decimal("1")
    quote = rate_set.rates.get(currency_code)
    if quote is None:
        raise MissingRateError(
            f"Курс для валюты {currency_code} отсутствует в наборе данных."
        )
    return normalize_quote(quote, context=context)


def convert_amount(
    request: ConversionRequest,
    rate_set: RateSet | None = None,
    *,
    is_cached: bool = False,
) -> ConversionResult:
    """Execute exact Decimal currency conversion with final half-up display rounding."""
    if not isinstance(request, ConversionRequest):
        raise ValidationError("Некорректный запрос на конвертацию.")

    if request.source_currency == request.target_currency:
        ctx = _calculation_context(request.amount)
        with localcontext(ctx):
            display_amount = request.amount.quantize(
                AMOUNT_QUANTIZER, rounding=ROUND_HALF_UP
            )
        return ConversionResult(
            exact_amount=request.amount,
            display_amount=display_amount,
            target_per_source_rate=Decimal("1"),
            display_rate=Decimal("1"),
            rate_date=None,
            source=NO_EXTERNAL_RATE_SOURCE_RU,
            is_cached=False,
        )

    if rate_set is None:
        raise MissingRateError("Отсутствуют данные о курсах валют для расчёта.")

    relevant_values: list[Decimal] = [request.amount]
    for code in (request.source_currency, request.target_currency):
        if code != "MDL" and code in rate_set.rates:
            relevant_values.append(rate_set.rates[code].value_mdl)

    ctx = _calculation_context(*relevant_values)
    with localcontext(ctx):
        source_mdl = _resolve_mdl_per_unit(request.source_currency, rate_set, ctx)
        target_mdl = _resolve_mdl_per_unit(request.target_currency, rate_set, ctx)

        target_per_source_rate = source_mdl / target_mdl
        exact_amount = request.amount * target_per_source_rate

        display_amount = exact_amount.quantize(AMOUNT_QUANTIZER, rounding=ROUND_HALF_UP)
        quantized_rate = target_per_source_rate.quantize(
            RATE_QUANTIZER, rounding=ROUND_HALF_UP
        )
        display_rate = _trim_fractional_zeros(quantized_rate)

    return ConversionResult(
        exact_amount=exact_amount,
        display_amount=display_amount,
        target_per_source_rate=target_per_source_rate,
        display_rate=display_rate,
        rate_date=rate_set.rate_date,
        source=rate_set.source or BNM_SOURCE,
        is_cached=is_cached,
    )


def format_amount(value: Decimal) -> str:
    """Format a quantized Decimal amount with two fractional digits and no scientific notation."""
    return f"{value:.2f}"


def format_rate(value: Decimal) -> str:
    """Format a Decimal exchange rate with up to six fractional digits and no scientific notation."""
    trimmed = _trim_fractional_zeros(value)
    return format(trimmed, "f")
