import unittest
from decimal import Decimal

from converter import ConversionError, parse_amount


class InputValidationTests(unittest.TestCase):
    def test_empty_zero_negative_and_non_numeric_are_rejected(self):
        for value in ("", "  ", "0", "-1", "hello"):
            with self.subTest(value=value), self.assertRaises(ConversionError):
                parse_amount(value)

    def test_decimal_comma_and_period_are_accepted(self):
        self.assertEqual(parse_amount("1,25"), Decimal("1.25"))
        self.assertEqual(parse_amount("1.25"), Decimal("1.25"))


if __name__ == "__main__":
    unittest.main()
