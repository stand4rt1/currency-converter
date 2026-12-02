import unittest
from decimal import Decimal

from converter import ConversionRequest, convert
from tests.test_cache import sample_rate_set
from ui import swap_currencies


class SwapWorkflowTests(unittest.TestCase):
    def test_swap_preserves_amount_and_reverses_conversion_direction(self):
        amount = Decimal("2")
        source, target = "EUR", "USD"
        reverse_source, reverse_target = swap_currencies(source, target)
        forward = convert(ConversionRequest(amount, source, target), sample_rate_set())
        reverse = convert(
            ConversionRequest(amount, reverse_source, reverse_target),
            sample_rate_set(),
        )
        self.assertEqual((reverse_source, reverse_target), ("USD", "EUR"))
        self.assertEqual(forward.display_amount, "2.24")
        self.assertEqual(reverse.display_amount, "1.79")
        self.assertEqual(amount, Decimal("2"))


if __name__ == "__main__":
    unittest.main()
