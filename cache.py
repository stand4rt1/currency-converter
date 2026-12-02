"""Persistent versioned JSON cache for validated BNM exchange rate sets."""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
import tempfile
from typing import Any

from rate_provider import BNM_SOURCE, REQUIRED_CURRENCY_CODES, RateDataError, RateQuote, RateSet


CACHE_SCHEMA_VERSION = 1
DEFAULT_APP_DIR_NAME = "CurrencyConverterBNM"
DEFAULT_CACHE_FILENAME = "bnm_rates_cache.json"


class CacheError(Exception):
    """Base exception for exchange-rate cache failures."""


class CacheNotFoundError(CacheError):
    """Raised when no cache file exists on disk."""


class CacheCorruptError(CacheError):
    """Raised when the cache file cannot be read, parsed, or validated."""


class CacheSchemaError(CacheError):
    """Raised when the cache file specifies an unsupported schema version."""


def get_default_cache_path() -> Path:
    """Return the default persistent cache path in the user's application data directory."""
    base_dir = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    if base_dir:
        return Path(base_dir) / DEFAULT_APP_DIR_NAME / DEFAULT_CACHE_FILENAME
    return Path.home() / ".local" / "share" / DEFAULT_APP_DIR_NAME / DEFAULT_CACHE_FILENAME


def _validate_iso_date(raw_value: Any) -> date:
    if not isinstance(raw_value, str) or not raw_value.strip():
        raise CacheCorruptError(f"Invalid cached rate_date: {raw_value!r}")
    try:
        return date.fromisoformat(raw_value.strip())
    except ValueError as exc:
        raise CacheCorruptError(f"Unparseable cached rate_date: {raw_value!r}") from exc


def _validate_iso_timestamp(raw_value: Any) -> datetime:
    if not isinstance(raw_value, str) or not raw_value.strip():
        raise CacheCorruptError(f"Invalid cached downloaded_at: {raw_value!r}")
    try:
        parsed = datetime.fromisoformat(raw_value.strip())
    except ValueError as exc:
        raise CacheCorruptError(f"Unparseable cached downloaded_at: {raw_value!r}") from exc
    if parsed.tzinfo is None:
        raise CacheCorruptError("Cached downloaded_at must include UTC timezone offset.")
    return parsed.astimezone(timezone.utc)


def _validate_quote_record(code: str, record: Any) -> RateQuote:
    if not isinstance(record, dict):
        raise CacheCorruptError(f"Cache entry for {code} must be a JSON object.")

    nominal = record.get("nominal")
    if isinstance(nominal, bool) or not isinstance(nominal, int) or nominal <= 0:
        raise CacheCorruptError(f"Invalid cached nominal for {code}: {nominal!r}")

    value_raw = record.get("value_mdl")
    if not isinstance(value_raw, str) or not value_raw.strip():
        raise CacheCorruptError(f"Cached value_mdl for {code} must be a decimal string.")
    try:
        value_mdl = Decimal(value_raw.strip())
    except InvalidOperation as exc:
        raise CacheCorruptError(f"Invalid cached Decimal value_mdl for {code}: {value_raw!r}") from exc
    if not value_mdl.is_finite() or value_mdl <= Decimal("0"):
        raise CacheCorruptError(f"Cached value_mdl for {code} must be positive: {value_raw!r}")

    try:
        return RateQuote(currency_code=code, nominal=nominal, value_mdl=value_mdl)
    except RateDataError as exc:
        raise CacheCorruptError(str(exc)) from exc


class RateCache:
    """Load, validate, and atomically persist the latest valid BNM RateSet."""

    def __init__(self, cache_path: Path | str | None = None) -> None:
        self.cache_path = Path(cache_path) if cache_path is not None else get_default_cache_path()

    def load(self) -> RateSet:
        """Read and validate the cached RateSet from disk without returning partial data."""
        if not self.cache_path.exists():
            raise CacheNotFoundError(f"Cache file does not exist: {self.cache_path}")

        try:
            raw_text = self.cache_path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise CacheCorruptError(f"Unable to read cache file: {exc}") from exc

        try:
            payload = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise CacheCorruptError(f"Malformed JSON in cache file: {exc}") from exc

        if not isinstance(payload, dict):
            raise CacheCorruptError("Cache JSON root must be an object.")

        schema_version = payload.get("schema_version")
        if isinstance(schema_version, bool) or not isinstance(schema_version, int):
            raise CacheCorruptError(f"Invalid cache schema_version: {schema_version!r}")
        if schema_version != CACHE_SCHEMA_VERSION:
            raise CacheSchemaError(f"Unsupported cache schema version: {schema_version}")

        source = payload.get("source")
        if source != BNM_SOURCE:
            raise CacheCorruptError(f"Invalid cached source: {source!r}")

        rate_date = _validate_iso_date(payload.get("rate_date"))
        downloaded_at = _validate_iso_timestamp(payload.get("downloaded_at"))

        rates_obj = payload.get("rates")
        if not isinstance(rates_obj, dict):
            raise CacheCorruptError("Cached 'rates' field must be a JSON object.")

        if set(rates_obj.keys()) != set(REQUIRED_CURRENCY_CODES):
            raise CacheCorruptError(
                "Cached 'rates' must contain all required non-MDL currencies exactly once."
            )

        quotes = {
            code: _validate_quote_record(code, rates_obj[code])
            for code in REQUIRED_CURRENCY_CODES
        }

        try:
            return RateSet(
                source=source,
                rate_date=rate_date,
                downloaded_at=downloaded_at,
                rates=quotes,
            )
        except RateDataError as exc:
            raise CacheCorruptError(str(exc)) from exc

    def save(self, rate_set: RateSet) -> None:
        """Validate rate_set and atomically replace the cache file via a temporary sibling file."""
        if not isinstance(rate_set, RateSet):
            raise CacheCorruptError("Only a validated RateSet can be saved to cache.")

        # Re-verify required currencies and positive values before touching disk.
        if rate_set.source != BNM_SOURCE or set(rate_set.rates.keys()) != set(REQUIRED_CURRENCY_CODES):
            raise CacheCorruptError("Incomplete or invalid RateSet cannot be cached.")

        serialized = {
            "schema_version": CACHE_SCHEMA_VERSION,
            "source": rate_set.source,
            "rate_date": rate_set.rate_date.isoformat(),
            "downloaded_at": rate_set.downloaded_at.astimezone(timezone.utc).isoformat(),
            "rates": {
                code: {
                    "nominal": rate_set.rates[code].nominal,
                    "value_mdl": str(rate_set.rates[code].value_mdl),
                }
                for code in REQUIRED_CURRENCY_CODES
            },
        }
        json_text = json.dumps(serialized, ensure_ascii=False, indent=2) + "\n"

        parent_dir = self.cache_path.parent
        parent_dir.mkdir(parents=True, exist_ok=True)

        tmp_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=parent_dir,
                prefix=f".{self.cache_path.name}.",
                suffix=".tmp",
                delete=False,
            ) as tmp_file:
                tmp_path = Path(tmp_file.name)
                tmp_file.write(json_text)
                tmp_file.flush()
                os.fsync(tmp_file.fileno())
            os.replace(tmp_path, self.cache_path)
        except OSError as exc:
            if tmp_path is not None and tmp_path.exists():
                try:
                    tmp_path.unlink()
                except OSError:
                    pass
            raise CacheError(f"Failed to persist cache file: {exc}") from exc
