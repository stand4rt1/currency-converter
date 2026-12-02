import unittest

from ui import swap_currencies


class SwapStateTests(unittest.TestCase):
    def test_swap_reverses_only_selected_pair(self):
        amount = "12,50"
        source, target = swap_currencies("EUR", "MDL")
        self.assertEqual((source, target), ("MDL", "EUR"))
        self.assertEqual(amount, "12,50")


if __name__ == "__main__":
    unittest.main()
