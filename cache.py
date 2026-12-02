"""Validated, atomic JSON persistence for BNM rate sets."""

from datetime import date, datetime, timezone
from decimal import Decimal, InvalidOperation
import json
import os
from pathlib import Path
import tempfile

from rate_provider import REQUIRED_CURRENCIES, RateQuote, RateSet


SCHEMA_VERSION = 1


class CacheError(RuntimeError):
    """Raised when cached rate data cannot be trusted or persisted."""


def default_cache_path() -> Path:
    app_data = os.environ.get("LOCALAPPDATA") or os.environ.get("APPDATA")
    base = Path(app_data) if app_data else Path.home() / ".currency-converter"
    return base / "currency-converter" / "rates.json" if app_data else base / "rates.json"


class RateCache:
    def __init__(self, path: str | Path | None = None):
        self.path = Path(path) if path is not None else default_cache_path()

    def load(self) -> RateSet | None:
        if not self.path.exists():
            return None
        try:
            with self.path.open("r", encoding="utf-8") as file:
                record = json.load(file)
            return self._decode(record)
        except CacheError:
            raise
        except (OSError, json.JSONDecodeError, UnicodeDecodeError, TypeError, ValueError) as error:
            raise CacheError("Локальный файл курсов повреждён.") from error

    def save(self, rate_set: RateSet) -> None:
        record = self._encode(rate_set)
        temporary_path: Path | None = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(
                "w",
                encoding="utf-8",
                dir=self.path.parent,
                prefix=self.path.name + ".",
                suffix=".tmp",
                delete=False,
            ) as file:
                temporary_path = Path(file.name)
                json.dump(record, file, ensure_ascii=False, separators=(",", ":"))
                file.flush()
                os.fsync(file.fileno())
            os.replace(temporary_path, self.path)
        except (OSError, TypeError, ValueError) as error:
            raise CacheError("Не удалось сохранить локальный кеш курсов.") from error
        finally:
            if temporary_path is not None:
                try:
                    temporary_path.unlink(missing_ok=True)
                except OSError:
                    pass

    @staticmethod
    def _encode(rate_set: RateSet) -> dict:
        RateCache._validate_rate_set(rate_set)
        return {
            "schema_version": SCHEMA_VERSION,
            "source": rate_set.source,
            "rate_date": rate_set.rate_date.isoformat(),
            "downloaded_at": rate_set.downloaded_at.astimezone(timezone.utc).isoformat(),
            "rates": {
                code: {
                    "nominal": quote.nominal,
                    "value_mdl": str(quote.value_mdl),
                }
                for code, quote in sorted(rate_set.rates.items())
            },
        }

    @staticmethod
    def _decode(record: object) -> RateSet:
        if not isinstance(record, dict):
            raise CacheError("Формат локального кеша курсов недопустим.")
        version = record.get("schema_version")
        if isinstance(version, bool) or not isinstance(version, int) or version != SCHEMA_VERSION:
            raise CacheError("Версия локального кеша курсов не поддерживается.")
        if record.get("source") != "BNM":
            raise CacheError("Источник локального кеша курсов недопустим.")
        try:
            rate_date = date.fromisoformat(record["rate_date"])
            downloaded_at = datetime.fromisoformat(record["downloaded_at"])
            if downloaded_at.tzinfo is None or downloaded_at.utcoffset() is None:
                raise ValueError("timestamp must include timezone")
            raw_rates = record["rates"]
            if not isinstance(raw_rates, dict) or set(raw_rates) != REQUIRED_CURRENCIES:
                raise ValueError("incomplete rates")
            rates = {}
            for code, raw_quote in raw_rates.items():
                if not isinstance(raw_quote, dict):
                    raise ValueError("invalid quote")
                nominal = raw_quote["nominal"]
                if isinstance(nominal, bool) or not isinstance(nominal, int) or nominal <= 0:
                    raise ValueError("invalid nominal")
                raw_value = raw_quote["value_mdl"]
                if not isinstance(raw_value, str):
                    raise ValueError("rate must be stored as a decimal string")
                value = Decimal(raw_value)
                if not value.is_finite() or value <= 0:
                    raise ValueError("invalid rate")
                rates[code] = RateQuote(code, nominal, value)
        except (KeyError, TypeError, ValueError, InvalidOperation) as error:
            raise CacheError("Локальный кеш курсов неполон или содержит неверные данные.") from error
        result = RateSet("BNM", rate_date, downloaded_at, rates)
        RateCache._validate_rate_set(result)
        return result

    @staticmethod
    def _validate_rate_set(rate_set: RateSet) -> None:
        if rate_set.source != "BNM" or not isinstance(rate_set.rate_date, date):
            raise CacheError("Набор курсов имеет неверный источник или дату.")
        if not isinstance(rate_set.downloaded_at, datetime):
            raise CacheError("Набор курсов не содержит времени загрузки.")
        if rate_set.downloaded_at.tzinfo is None:
            raise CacheError("Время загрузки должно содержать часовой пояс.")
        if set(rate_set.rates) != REQUIRED_CURRENCIES:
            raise CacheError("Набор курсов неполон.")
        for code, quote in rate_set.rates.items():
            if (
                quote.currency_code != code
                or isinstance(quote.nominal, bool)
                or not isinstance(quote.nominal, int)
                or quote.nominal <= 0
                or not isinstance(quote.value_mdl, Decimal)
                or not quote.value_mdl.is_finite()
                or quote.value_mdl <= 0
            ):
                raise CacheError(f"Курс {code} недопустим.")
