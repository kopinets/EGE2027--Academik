import unittest
from decimal import Decimal
from fractions import Fraction

from ege2027.numeric_coercion import to_finite_float


class NumericCoercionTests(unittest.TestCase):
    def test_fraction_is_converted_without_string_roundtrip(self):
        self.assertEqual(to_finite_float(Fraction(3, 2)), 1.5)

    def test_decimal_and_integer_are_supported(self):
        self.assertEqual(to_finite_float(Decimal("1.25")), 1.25)
        self.assertEqual(to_finite_float(7), 7.0)

    def test_decimal_comma_string_is_normalized(self):
        self.assertEqual(to_finite_float("1,5"), 1.5)

    def test_boolean_is_not_accepted_as_numeric_measurement(self):
        with self.assertRaises(ValueError):
            to_finite_float(True)

    def test_nonfinite_values_are_rejected(self):
        for value in (float("nan"), float("inf"), Decimal("Infinity")):
            with self.subTest(value=value), self.assertRaises(ValueError):
                to_finite_float(value)

    def test_invalid_string_is_rejected(self):
        with self.assertRaises(ValueError):
            to_finite_float("1/2")


if __name__ == "__main__":
    unittest.main()
