import sys
import unittest

from demo.discount import total


class DiscountTests(unittest.TestCase):
    def test_negative_amount(self):
        with self.assertRaises(ValueError):
            total(-1)

    def test_fractional_amount(self):
        with self.assertRaises(ValueError):
            total(1000.5)

    def test_boolean_amount(self):
        with self.assertRaises(ValueError):
            total(True)

    def test_zero(self):
        self.assertEqual(total(0), 0)

    def test_minimum_positive_amount(self):
        self.assertEqual(total(1), 1)

    def test_below_threshold(self):
        self.assertEqual(total(999), 999)

    def test_at_threshold(self):
        self.assertEqual(total(1000), 900)

    def test_above_threshold(self):
        self.assertEqual(total(1001), 901)

    def test_regular_discount(self):
        self.assertEqual(total(2000), 1800)


if __name__ == "__main__":
    if "--before" in sys.argv:
        from demo.before_fix import total

        sys.argv.remove("--before")

    unittest.main()
