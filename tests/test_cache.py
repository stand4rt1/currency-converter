import json
import tempfile
import unittest
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from cache import CacheError, RateCache
from rate_provider import RateQuote, RateSet


def sample_rate_set():
    return RateSet(
        "BNM",
        date(2026, 12, 2),
        datetime(2026, 12, 2, 8, 30, tzinfo=timezone.utc),
        {
            code: RateQuote(code, 1, Decimal(value))
            for code, value in {
                "EUR": "20.1250",
                "USD": "18.0000",
                "RON": "4.0000",
                "UAH": "1.8000",
                "GBP": "23.0000",
            }.items()
        },
    )


class CacheTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "rates.json"
        self.cache = RateCache(self.path)

    def test_save_and_load_rate_set_exactly(self):
        expected = sample_rate_set()
        self.cache.save(expected)
        actual = self.cache.load()
        self.assertEqual(actual, expected)
        self.assertEqual(actual.rates["EUR"].value_mdl, Decimal("20.1250"))
        record = json.loads(self.path.read_text(encoding="utf-8"))
        self.assertIsInstance(record["rates"]["EUR"]["value_mdl"], str)

    def test_cache_survives_new_cache_instance(self):
        self.cache.save(sample_rate_set())
        restarted = RateCache(self.path)
        self.assertEqual(restarted.load(), sample_rate_set())

    def test_missing_cache_returns_none(self):
        self.assertIsNone(self.cache.load())

    def test_corrupted_json_is_reported(self):
        self.path.write_text("{", encoding="utf-8")
        with self.assertRaises(CacheError):
            self.cache.load()

    def test_invalid_schema_is_reported(self):
        self.path.write_text(json.dumps({"schema_version": 999}), encoding="utf-8")
        with self.assertRaises(CacheError):
            self.cache.load()

    def test_numeric_cache_rate_is_rejected_instead_of_loaded_as_float(self):
        self.cache.save(sample_rate_set())
        record = json.loads(self.path.read_text(encoding="utf-8"))
        record["rates"]["EUR"]["value_mdl"] = 20.125
        self.path.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaises(CacheError):
            self.cache.load()

    def test_partial_or_invalid_cache_is_not_returned(self):
        self.cache.save(sample_rate_set())
        record = json.loads(self.path.read_text(encoding="utf-8"))
        del record["rates"]["GBP"]
        self.path.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaises(CacheError):
            self.cache.load()

    def test_rejects_float_values_in_rate_set(self):
        original = sample_rate_set()
        self.cache.save(original)
        rate_set = sample_rate_set()
        invalid_rates = dict(rate_set.rates)
        invalid_rates["EUR"] = RateQuote("EUR", 1, 20.0)
        invalid = RateSet(
            rate_set.source, rate_set.rate_date, rate_set.downloaded_at, invalid_rates
        )
        with self.assertRaises(CacheError):
            self.cache.save(invalid)
        self.assertEqual(self.cache.load(), original)


if __name__ == "__main__":
    unittest.main()
