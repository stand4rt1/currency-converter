import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path
from threading import Event
from unittest.mock import patch

from cache import RateCache
from converter import ConversionRequest
from main import ConversionController, ConversionWorkflow, WorkflowError
from rate_provider import ProviderError, fetch_rate_set

from tests.test_cache import sample_rate_set


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.cache = RateCache(Path(self.temp.name) / "rates.json")
        self.request = ConversionRequest(Decimal("2"), "EUR", "USD")

    def test_successful_online_conversion_flows_from_mocked_bnm_xml(self):
        fixture_path = Path(__file__).parent / "fixtures" / "bnm_rates.xml"
        from unittest.mock import Mock

        mocked_response = Mock()
        mocked_response.__enter__ = Mock(return_value=mocked_response)
        mocked_response.__exit__ = Mock(return_value=False)
        mocked_response.read.return_value = fixture_path.read_bytes()
        with patch("urllib.request.urlopen", return_value=mocked_response):
            workflow = ConversionWorkflow(fetch_rate_set, self.cache)
            result = workflow.convert(self.request)
        self.assertEqual(result.display_amount, "2.22")
        self.assertEqual(result.rate_date, date(2026, 12, 2))
        self.assertEqual(result.source, "BNM")
        self.assertFalse(result.is_cached)
        self.assertIsNotNone(self.cache.load())

    def test_offline_fallback_uses_cache_and_marks_result(self):
        self.cache.save(sample_rate_set())
        workflow = ConversionWorkflow(
            provider=lambda: (_ for _ in ()).throw(ProviderError("offline")),
            cache=self.cache,
        )
        result = workflow.convert(self.request)
        self.assertEqual(result.display_amount, "2.24")
        self.assertEqual(result.rate_date, date(2026, 12, 2))
        self.assertTrue(result.is_cached)

    def test_network_failure_without_valid_cache_is_recoverable(self):
        workflow = ConversionWorkflow(
            provider=lambda: (_ for _ in ()).throw(ProviderError("offline")),
            cache=self.cache,
        )
        with self.assertRaises(WorkflowError):
            workflow.convert(self.request)

    def test_identical_currency_conversion_does_not_request_rates(self):
        provider = unittest.mock.Mock(side_effect=AssertionError("network called"))
        workflow = ConversionWorkflow(provider=provider, cache=self.cache)
        result = workflow.convert(ConversionRequest(Decimal("5"), "EUR", "EUR"))
        self.assertEqual(result.display_amount, "5.00")
        provider.assert_not_called()

    def test_corrupt_cache_does_not_hide_successful_online_rates(self):
        self.cache.path.parent.mkdir(parents=True, exist_ok=True)
        self.cache.path.write_text("{", encoding="utf-8")
        workflow = ConversionWorkflow(provider=lambda: sample_rate_set(), cache=self.cache)
        result = workflow.convert(self.request)
        self.assertFalse(result.is_cached)
        self.assertEqual(self.cache.load().source, "BNM")

    def test_corrupt_cache_and_network_failure_returns_error(self):
        self.cache.path.parent.mkdir(parents=True, exist_ok=True)
        self.cache.path.write_text("{", encoding="utf-8")
        workflow = ConversionWorkflow(
            provider=lambda: (_ for _ in ()).throw(ProviderError("offline")),
            cache=self.cache,
        )
        with self.assertRaises(WorkflowError):
            workflow.convert(self.request)

    def test_controller_delivers_worker_result_to_callbacks(self):
        result = object()
        delivered = []
        completed = Event()

        def finish(request):
            completed.set()
            return result

        controller = ConversionController(
            workflow=unittest.mock.Mock(convert=finish),
            on_result=delivered.append,
            on_error=delivered.append,
        )
        worker = controller.submit(self.request)
        worker.join(2)
        self.assertFalse(worker.is_alive())
        self.assertTrue(completed.is_set())
        controller.deliver_pending()
        self.assertEqual(delivered, [result])


if __name__ == "__main__":
    unittest.main()
