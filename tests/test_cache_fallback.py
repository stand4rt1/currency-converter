import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from cache import RateCache
from converter import ConversionRequest
from main import ConversionWorkflow, WorkflowError
from rate_provider import ProviderError

from tests.test_cache import sample_rate_set


class CacheFallbackTests(unittest.TestCase):
    def test_missing_or_corrupted_cache_never_produces_a_result(self):
        with tempfile.TemporaryDirectory() as directory:
            cache = RateCache(Path(directory) / "rates.json")
            workflow = ConversionWorkflow(
                provider=lambda: (_ for _ in ()).throw(ProviderError("offline")),
                cache=cache,
            )
            request = ConversionRequest(Decimal("1"), "EUR", "USD")
            with self.assertRaises(WorkflowError):
                workflow.convert(request)
            cache.path.write_text("{", encoding="utf-8")
            with self.assertRaises(WorkflowError):
                workflow.convert(request)

    def test_cached_data_supplies_required_conversion_and_metadata(self):
        with tempfile.TemporaryDirectory() as directory:
            cache = RateCache(Path(directory) / "rates.json")
            cache.save(sample_rate_set())
            workflow = ConversionWorkflow(
                provider=lambda: (_ for _ in ()).throw(ProviderError("offline")),
                cache=cache,
            )
            result = workflow.convert(ConversionRequest(Decimal("1"), "EUR", "USD"))
            self.assertTrue(result.is_cached)
            self.assertEqual(result.source, "BNM")
            self.assertEqual(result.rate_date.isoformat(), "2026-12-02")


if __name__ == "__main__":
    unittest.main()
