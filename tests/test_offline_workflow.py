import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from cache import RateCache
from converter import ConversionRequest
from main import ConversionWorkflow
from rate_provider import ProviderError
from tests.test_cache import sample_rate_set


class OfflineWorkflowTests(unittest.TestCase):
    def test_all_supported_pairs_work_from_cached_rates(self):
        with tempfile.TemporaryDirectory() as directory:
            cache = RateCache(Path(directory) / "rates.json")
            cache.save(sample_rate_set())
            workflow = ConversionWorkflow(
                provider=lambda: (_ for _ in ()).throw(ProviderError("offline")),
                cache=cache,
            )
            codes = ("MDL", "EUR", "USD", "RON", "UAH", "GBP")
            for source in codes:
                for target in codes:
                    with self.subTest(source=source, target=target):
                        result = workflow.convert(
                            ConversionRequest(Decimal("1"), source, target)
                        )
                        self.assertTrue(result.is_cached if source != target else not result.is_cached)


if __name__ == "__main__":
    unittest.main()
