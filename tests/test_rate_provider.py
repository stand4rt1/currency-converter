import unittest
from datetime import date
from pathlib import Path
from unittest.mock import Mock, patch
from urllib.error import HTTPError, URLError

from rate_provider import ProviderError, fetch_rate_set, parse_rate_xml


FIXTURE = Path(__file__).parent / "fixtures" / "bnm_rates.xml"


class ProviderTests(unittest.TestCase):
    def setUp(self):
        self.xml = FIXTURE.read_bytes()

    def test_parses_valid_xml_and_normalizes_quote_data(self):
        rates = parse_rate_xml(self.xml)
        self.assertEqual(rates.source, "BNM")
        self.assertEqual(rates.rate_date, date(2026, 12, 2))
        self.assertEqual(set(rates.rates), {"EUR", "USD", "RON", "UAH", "GBP"})
        self.assertEqual(rates.rates["EUR"].nominal, 2)
        self.assertEqual(str(rates.rates["EUR"].value_mdl), "40.0000")

    def test_rejects_invalid_xml(self):
        with self.assertRaises(ProviderError):
            parse_rate_xml(b"<ValCurs>")

    def test_rejects_missing_currency(self):
        xml = self.xml.replace(b"<CharCode>GBP</CharCode>", b"<CharCode>CAD</CharCode>")
        with self.assertRaises(ProviderError):
            parse_rate_xml(xml)

    def test_rejects_duplicate_required_currency(self):
        xml = self.xml.replace(
            b"</ValCurs>",
            b"<Valute><CharCode>EUR</CharCode><Nominal>1</Nominal><Value>1</Value></Valute></ValCurs>",
        )
        with self.assertRaises(ProviderError):
            parse_rate_xml(xml)

    def test_rejects_nonpositive_or_malformed_quote(self):
        for bad_value in (b"0", b"-1", b"not-a-number"):
            with self.subTest(value=bad_value):
                xml = self.xml.replace(b"<Value>40.0000</Value>", b"<Value>" + bad_value + b"</Value>")
                with self.assertRaises(ProviderError):
                    parse_rate_xml(xml)

    def test_fetch_uses_requested_weekend_and_holiday_dates(self):
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = self.xml
        for requested in (date(2026, 11, 29), date(2026, 8, 27)):
            with self.subTest(requested=requested), patch(
                "urllib.request.urlopen", return_value=response
            ) as urlopen:
                rate_set = fetch_rate_set(requested)
                self.assertEqual(rate_set.rate_date, date(2026, 12, 2))
                url, = urlopen.call_args.args
                self.assertIn(requested.strftime("%d.%m.%Y"), url)
                self.assertEqual(urlopen.call_args.kwargs["timeout"], 10)

    def test_network_timeout_is_a_provider_error(self):
        with patch("urllib.request.urlopen", side_effect=TimeoutError):
            with self.assertRaises(ProviderError):
                fetch_rate_set(date(2026, 12, 2))

    def test_url_error_is_a_provider_error(self):
        with patch("urllib.request.urlopen", side_effect=URLError("offline")):
            with self.assertRaises(ProviderError):
                fetch_rate_set(date(2026, 12, 2))

    def test_http_error_is_a_provider_error(self):
        error = HTTPError("https://www.bnm.md", 503, "Unavailable", {}, None)
        with patch("urllib.request.urlopen", side_effect=error):
            with self.assertRaises(ProviderError):
                fetch_rate_set(date(2026, 12, 2))


if __name__ == "__main__":
    unittest.main()
