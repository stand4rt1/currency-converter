"""Retrieval and validation of official BNM exchange-rate XML."""

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET


BNM_BASE_URL = "https://www.bnm.md/en/official_exchange_rates"
REQUIRED_CURRENCIES = frozenset({"EUR", "USD", "RON", "UAH", "GBP"})


class ProviderError(RuntimeError):
    """Raised for network failures or invalid BNM data."""


@dataclass(frozen=True)
class RateQuote:
    currency_code: str
    nominal: int
    value_mdl: Decimal


@dataclass(frozen=True)
class RateSet:
    source: str
    rate_date: date
    downloaded_at: datetime
    rates: dict[str, RateQuote]


def parse_rate_xml(xml_data: bytes | str, *, downloaded_at: datetime | None = None) -> RateSet:
    """Parse a complete, validated BNM XML rate set."""
    try:
        root = ET.fromstring(xml_data)
    except (ET.ParseError, TypeError, ValueError) as error:
        raise ProviderError("Ответ BNM содержит некорректный XML.") from error
    if root.tag != "ValCurs":
        raise ProviderError("Ответ BNM имеет неизвестный формат.")
    date_text = root.get("Date")
    try:
        if not date_text:
            raise ValueError
        rate_date = datetime.strptime(date_text, "%d.%m.%Y").date()
    except ValueError as error:
        raise ProviderError("Ответ BNM не содержит корректную дату курса.") from error

    rates: dict[str, RateQuote] = {}
    for entry in root.findall("Valute"):
        code = (entry.findtext("CharCode") or "").strip().upper()
        if code not in REQUIRED_CURRENCIES:
            continue
        if code in rates:
            raise ProviderError(f"Ответ BNM содержит повторный курс {code}.")
        nominal_text = (entry.findtext("Nominal") or "").strip()
        value_text = (entry.findtext("Value") or "").strip()
        try:
            nominal = int(nominal_text)
            value = Decimal(value_text)
        except (ValueError, InvalidOperation) as error:
            raise ProviderError(f"Некорректный курс {code} в ответе BNM.") from error
        if nominal <= 0 or not value.is_finite() or value <= 0:
            raise ProviderError(f"Некорректный курс {code} в ответе BNM.")
        rates[code] = RateQuote(code, nominal, value)

    missing = REQUIRED_CURRENCIES - rates.keys()
    if missing:
        raise ProviderError(
            "В ответе BNM отсутствуют курсы: " + ", ".join(sorted(missing)) + "."
        )

    timestamp = downloaded_at or datetime.now(timezone.utc)
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    return RateSet("BNM", rate_date, timestamp, rates)


def fetch_rate_set(rate_date: date | None = None) -> RateSet:
    """Fetch the BNM rate export for a date with a bounded network timeout."""
    requested_date = rate_date or date.today()
    query = urllib.parse.urlencode(
        {"get_xml": "1", "date": requested_date.strftime("%d.%m.%Y")}
    )
    url = f"{BNM_BASE_URL}?{query}"
    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            payload = response.read()
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        raise ProviderError("Не удалось получить курсы валют от BNM.") from error
    return parse_rate_xml(payload)
