"""Official National Bank of Moldova (BNM) XML exchange rate provider."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import re
from types import MappingProxyType
from typing import Mapping
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET


BNM_SOURCE = "BNM"
BNM_XML_BASE_URL = "https://www.bnm.md/en/official_exchange_rates"
REQUEST_TIMEOUT_SECONDS = 10
REQUIRED_CURRENCY_CODES: tuple[str, ...] = ("EUR", "USD", "RON", "UAH", "GBP")

_INTEGER_PATTERN = re.compile(r"^\d+$")
_DECIMAL_PERIOD_PATTERN = re.compile(r"^-?\d+(?:\.\d+)?$")


class RateProviderError(Exception):
    """Base error raised when BNM exchange rates cannot be retrieved or parsed."""


class RateNetworkError(RateProviderError):
    """Raised when an HTTP, URL, socket, or timeout failure prevents fetching rates."""


class RateDataError(RateProviderError):
    """Raised when the BNM XML document is malformed, incomplete, or invalid."""


@dataclass(frozen=True)
class RateQuote:
    """Single BNM exchange-rate quote normalized by nominal in converter logic."""

    currency_code: str
    nominal: int
    value_mdl: Decimal

    def __post_init__(self) -> None:
        if self.currency_code not in REQUIRED_CURRENCY_CODES:
            raise RateDataError(f"Unsupported rate currency code: {self.currency_code!r}")
        if isinstance(self.nominal, bool) or not isinstance(self.nominal, int) or self.nominal <= 0:
            raise RateDataError(f"Invalid nominal for {self.currency_code}: {self.nominal!r}")
        if (
            not isinstance(self.value_mdl, Decimal)
            or not self.value_mdl.is_finite()
            or self.value_mdl <= Decimal("0")
        ):
            raise RateDataError(f"Invalid MDL value for {self.currency_code}: {self.value_mdl!r}")


@dataclass(frozen=True)
class RateSet:
    """Validated collection of official BNM rates for a single BNM publication date."""

    source: str
    rate_date: date
    downloaded_at: datetime
    rates: Mapping[str, RateQuote]

    def __post_init__(self) -> None:
        if self.source != BNM_SOURCE:
            raise RateDataError(f"Invalid rate source: {self.source!r}")
        if not isinstance(self.rate_date, date) or isinstance(self.rate_date, datetime):
            raise RateDataError(f"Invalid rate date: {self.rate_date!r}")
        if not isinstance(self.downloaded_at, datetime) or self.downloaded_at.tzinfo is None:
            raise RateDataError(f"downloaded_at must be a timezone-aware datetime: {self.downloaded_at!r}")

        if not isinstance(self.rates, Mapping):
            raise RateDataError("rates must be a mapping of currency codes to RateQuote.")
        if set(self.rates.keys()) != set(REQUIRED_CURRENCY_CODES):
            missing = [code for code in REQUIRED_CURRENCY_CODES if code not in self.rates]
            extra = [code for code in self.rates if code not in REQUIRED_CURRENCY_CODES]
            raise RateDataError(
                f"RateSet must contain exact required currencies; missing={missing}, extra={extra}"
            )

        normalized_rates: dict[str, RateQuote] = {}
        for code, quote in self.rates.items():
            if not isinstance(quote, RateQuote) or quote.currency_code != code:
                raise RateDataError(f"Invalid quote entry for currency {code!r}")
            normalized_rates[code] = quote
        object.__setattr__(self, "rates", MappingProxyType(normalized_rates))


def build_bnm_url(target_date: date) -> str:
    """Build the dated BNM official XML export URL using DD.MM.YYYY formatting."""
    if not isinstance(target_date, date) or isinstance(target_date, datetime):
        raise ValueError(f"target_date must be a date, got {target_date!r}")
    query = urllib.parse.urlencode(
        {
            "get_xml": "1",
            "date": target_date.strftime("%d.%m.%Y"),
        }
    )
    return f"{BNM_XML_BASE_URL}?{query}"


def fetch_bnm_xml(
    target_date: date | None = None,
    *,
    timeout: float = REQUEST_TIMEOUT_SECONDS,
) -> bytes:
    """Fetch raw UTF-8 XML bytes from the official BNM dated rate endpoint."""
    effective_date = target_date if target_date is not None else date.today()
    url = build_bnm_url(effective_date)
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            status = getattr(response, "status", 200)
            if status is not None and status >= 400:
                raise RateNetworkError(f"BNM endpoint returned HTTP status {status}.")
            payload = response.read()
    except RateNetworkError:
        raise
    except (
        urllib.error.HTTPError,
        urllib.error.URLError,
        TimeoutError,
        OSError,
        ValueError,
    ) as exc:
        raise RateNetworkError(f"Failed to retrieve BNM rates from {url}: {exc}") from exc

    if not isinstance(payload, (bytes, bytearray)) or not payload:
        raise RateDataError("BNM response body is empty.")
    return bytes(payload)


def _read_child_text(parent: ET.Element, tag: str) -> str:
    child = parent.find(tag)
    if child is None or child.text is None:
        raise RateDataError(f"Missing <{tag}> element in <{parent.tag}>.")
    text = child.text.strip()
    if not text:
        raise RateDataError(f"Empty <{tag}> element in <{parent.tag}>.")
    return text


def _parse_bnm_date(raw_date: str | None) -> date:
    if raw_date is None or not raw_date.strip():
        raise RateDataError("Missing ValCurs Date attribute in BNM XML.")
    try:
        return datetime.strptime(raw_date.strip(), "%d.%m.%Y").date()
    except ValueError as exc:
        raise RateDataError(f"Invalid ValCurs Date format: {raw_date!r}") from exc


def _parse_nominal(raw_nominal: str, currency_code: str) -> int:
    if not _INTEGER_PATTERN.match(raw_nominal):
        raise RateDataError(f"Invalid Nominal for {currency_code}: {raw_nominal!r}")
    nominal = int(raw_nominal)
    if nominal <= 0:
        raise RateDataError(f"Nominal must be positive for {currency_code}: {raw_nominal!r}")
    return nominal


def _parse_value_mdl(raw_value: str, currency_code: str) -> Decimal:
    if not _DECIMAL_PERIOD_PATTERN.match(raw_value):
        raise RateDataError(f"Invalid Value format for {currency_code}: {raw_value!r}")
    try:
        value = Decimal(raw_value)
    except InvalidOperation as exc:
        raise RateDataError(f"Unparseable Decimal Value for {currency_code}: {raw_value!r}") from exc
    if not value.is_finite() or value <= Decimal("0"):
        raise RateDataError(f"Value must be positive for {currency_code}: {raw_value!r}")
    return value


def parse_bnm_xml(
    xml_data: bytes | str,
    *,
    downloaded_at: datetime | None = None,
) -> RateSet:
    """Parse and validate an official BNM XML payload into a RateSet."""
    if not isinstance(xml_data, (bytes, bytearray, str)):
        raise RateDataError("XML payload must be bytes or str.")

    try:
        root = ET.fromstring(xml_data)
    except ET.ParseError as exc:
        raise RateDataError(f"Malformed BNM XML: {exc}") from exc

    if root.tag != "ValCurs":
        raise RateDataError(f"Unexpected XML root element: {root.tag!r}")

    rate_date = _parse_bnm_date(root.attrib.get("Date"))
    quotes: dict[str, RateQuote] = {}

    for valute in root.findall("Valute"):
        char_code = _read_child_text(valute, "CharCode")
        if char_code not in REQUIRED_CURRENCY_CODES:
            continue
        if char_code in quotes:
            raise RateDataError(f"Duplicate currency entry for {char_code} in BNM XML.")

        nominal = _parse_nominal(_read_child_text(valute, "Nominal"), char_code)
        value_mdl = _parse_value_mdl(_read_child_text(valute, "Value"), char_code)
        quotes[char_code] = RateQuote(
            currency_code=char_code,
            nominal=nominal,
            value_mdl=value_mdl,
        )

    missing = [code for code in REQUIRED_CURRENCY_CODES if code not in quotes]
    if missing:
        raise RateDataError(
            f"Incomplete BNM XML rate set; missing required currencies: {', '.join(missing)}"
        )

    timestamp = downloaded_at if downloaded_at is not None else datetime.now(timezone.utc)
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    else:
        timestamp = timestamp.astimezone(timezone.utc)

    return RateSet(
        source=BNM_SOURCE,
        rate_date=rate_date,
        downloaded_at=timestamp,
        rates=quotes,
    )


class BnmRateProvider:
    """Client for retrieving official National Bank of Moldova exchange rates."""

    def __init__(self, *, timeout: float = REQUEST_TIMEOUT_SECONDS) -> None:
        self.timeout = timeout

    def get_rates(self, target_date: date | None = None) -> RateSet:
        """Download and validate the official BNM RateSet for target_date (default today)."""
        xml_bytes = fetch_bnm_xml(target_date, timeout=self.timeout)
        return parse_bnm_xml(xml_bytes)
