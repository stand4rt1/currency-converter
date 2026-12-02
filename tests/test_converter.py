import unittest
from datetime import date, datetime, timezone
from decimal import Decimal

from converter import (
    ConversionError,
    ConversionRequest,
    convert,
    parse_amount,
)
from rate_provider import RateQuote, RateSet


def rate_set():
    return RateSet(
        "BNM",
        date(2026, 12, 2),
        datetime(2026, 12, 2, tzinfo=timezone.utc),
        {
            "EUR": RateQuote("EUR", 2, Decimal("40.00")),
            "USD": RateQuote("USD", 1, Decimal("18.00")),
            "RON": RateQuote("RON", 1, Decimal("4.00")),
            "UAH": RateQuote("UAH", 10, Decimal("40.00")),
            "GBP": RateQuote("GBP", 1, Decimal("23.00")),
        },
    )


class ConversionTests(unittest.TestCase):
    def test_eur_to_mdl_normalizes_nominal(self):
        result = convert(
            ConversionRequest(Decimal("2"), "EUR", "MDL"), rate_set()
        )
        self.assertEqual(result.exact_amount, Decimal("40"))
        self.assertEqual(result.display_amount, "40.00")
        self.assertEqual(result.target_per_source_rate, Decimal("20"))
        self.assertEqual(result.rate_date, date(2026, 12, 2))
        self.assertEqual(result.source, "BNM")

    def test_mdl_to_eur(self):
        result = convert(
            ConversionRequest(Decimal("40"), "MDL", "EUR"), rate_set()
        )
        self.assertEqual(result.display_amount, "2.00")
        self.assertEqual(result.target_per_source_rate, Decimal("0.05"))

    def test_cross_currency_conversion(self):
        result = convert(
            ConversionRequest(Decimal("2"), "EUR", "USD"), rate_set()
        )
        self.assertEqual(result.display_amount, "2.22")
        self.assertEqual(result.target_per_source_rate, Decimal("1.11111111111111111111111111111111111111111111111111"))

    def test_identical_currency_requires_no_rates(self):
        result = convert(ConversionRequest(Decimal("12.345"), "USD", "USD"))
        self.assertEqual(result.exact_amount, Decimal("12.345"))
        self.assertEqual(result.display_amount, "12.35")
        self.assertEqual(result.display_rate, "1")
        self.assertIsNone(result.rate_date)
        self.assertFalse(result.is_cached)
        self.assertNotEqual(result.source, "BNM")

    def test_display_rounding_is_half_up_without_rounding_rate_used(self):
        rates = rate_set()
        result = convert(
            ConversionRequest(Decimal("0.1"), "MDL", "EUR"), rates
        )
        self.assertEqual(result.exact_amount, Decimal("0.005"))
        self.assertEqual(result.display_amount, "0.01")
        self.assertEqual(result.target_per_source_rate, Decimal("0.05"))
        self.assertLessEqual(len(result.display_rate.split(".")[-1]), 6)

    def test_all_supported_currency_pairs_can_be_calculated(self):
        codes = ("MDL", "EUR", "USD", "RON", "UAH", "GBP")
        for source in codes:
            for target in codes:
                with self.subTest(source=source, target=target):
                    result = convert(
                        ConversionRequest(Decimal("1"), source, target),
                        rate_set(),
                    )
                    self.assertRegex(result.display_amount, r"^\d+\.\d{2}$")

    def test_amount_parser_accepts_comma_period_and_whitespace(self):
        self.assertEqual(parse_amount(" 12,50 "), Decimal("12.50"))
        self.assertEqual(parse_amount("12.50"), Decimal("12.50"))

    def test_amount_parser_rejects_invalid_values(self):
        for value in ("", "  ", "0", "-1", "abc", "1,2.3", "1,000.00", "NaN", "Infinity"):
            with self.subTest(value=value), self.assertRaises(ConversionError):
                parse_amount(value)

    def test_converter_rejects_invalid_request_amount(self):
        for amount in (Decimal("0"), Decimal("-1"), Decimal("NaN")):
            with self.subTest(amount=amount), self.assertRaises(ConversionError):
                convert(ConversionRequest(amount, "EUR", "MDL"), rate_set())

    def test_conversion_keeps_high_precision_result_before_display(self):
        result = convert(
            ConversionRequest(Decimal("1"), "EUR", "USD"), rate_set()
        )
        self.assertGreater(len(result.exact_amount.as_tuple().digits), 40)
        self.assertEqual(result.display_amount, "1.11")


if __name__ == "__main__":
    unittest.main()
