import tempfile
import unittest
from datetime import date, datetime, timezone
from decimal import Decimal
from pathlib import Path

from cache import RateCache
from converter import ConversionRequest
from main import ConversionWorkflow, WorkflowError
from rate_provider import ProviderError, RateSet
from tests.test_cache import sample_rate_set


class WorkflowErrorTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cache = RateCache(Path(self.temp.name) / "rates.json")
        self.request = ConversionRequest(Decimal("1"), "EUR", "MDL")

    def test_network_failure_and_corrupt_cache_has_no_result(self):
        self.cache.path.parent.mkdir(parents=True, exist_ok=True)
        self.cache.path.write_text("{", encoding="utf-8")
        workflow = ConversionWorkflow(
            provider=lambda: (_ for _ in ()).throw(ProviderError("offline")),
            cache=self.cache,
        )
        with self.assertRaises(WorkflowError):
            workflow.convert(self.request)

    def test_invalid_incomplete_live_rate_set_is_not_saved(self):
        original = sample_rate_set()
        self.cache.save(original)
        incomplete = RateSet(
            "BNM", date.today(), datetime.now(timezone.utc), {}
        )
        workflow = ConversionWorkflow(provider=lambda: incomplete, cache=self.cache)
        with self.assertRaises(WorkflowError):
            workflow.convert(self.request)
        self.assertEqual(self.cache.load(), original)

    def test_incomplete_live_rates_fall_back_to_valid_cache(self):
        original = sample_rate_set()
        self.cache.save(original)
        workflow = ConversionWorkflow(
            provider=lambda: (_ for _ in ()).throw(ProviderError("incomplete")),
            cache=self.cache,
        )
        result = workflow.convert(self.request)
        self.assertTrue(result.is_cached)
        self.assertEqual(result.rate_date, original.rate_date)


if __name__ == "__main__":
    unittest.main()
