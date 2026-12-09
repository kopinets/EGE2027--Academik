"""Тесты стратегий точных рекуррентных вычислений."""
from __future__ import annotations

from fractions import Fraction
import unittest

from ege2027.strategies import (
    analytical_multiplicative_ratio,
    compare_recurrence_strategies,
    compute_bottom_up_window,
    compute_lru_warmed,
)


class RecurrenceStrategyTests(unittest.TestCase):
    def test_fibonacci_bottom_up_and_warmed_cache_match(self) -> None:
        transition = lambda n, get: get(n - 1) + get(n - 2)
        result = compare_recurrence_strategies(
            {1: 1, 2: 1}, 40, transition, window_size=2
        )
        self.assertTrue(result.agrees)
        self.assertEqual(result.bottom_up, 102334155)

    def test_step_three_window_strategy(self) -> None:
        transition = lambda n, get: get(n - 3) + 1
        result = compute_bottom_up_window(
            {1: 3, 2: 3, 3: 3}, 15, transition, window_size=3
        )
        self.assertEqual(result, 7)

    def test_lru_strategy_warms_increasing_argument_order(self) -> None:
        transition = lambda n, get: get(n - 3) + 1
        result = compute_lru_warmed(
            {1: 3, 2: 3, 3: 3}, 15, transition
        )
        self.assertEqual(result, 7)

    def test_ratio_cancels_common_recurrence_prefix(self) -> None:
        ratio = analytical_multiplicative_ratio(
            14, 4, 5, lambda n: n + 4
        )
        self.assertEqual(ratio, Fraction(13 * 18, 1))

    def test_ratio_can_be_reversed_exactly(self) -> None:
        forward = analytical_multiplicative_ratio(
            14, 4, 5, lambda n: n + 4
        )
        backward = analytical_multiplicative_ratio(
            4, 14, 5, lambda n: n + 4
        )
        self.assertEqual(forward * backward, 1)

    def test_ratio_rejects_different_residue_classes(self) -> None:
        with self.assertRaises(ValueError):
            analytical_multiplicative_ratio(12, 4, 5, lambda n: n)

    def test_window_rejects_missing_lag(self) -> None:
        transition = lambda n, get: get(n - 5) + 1
        with self.assertRaises(ValueError):
            compute_bottom_up_window(
                {1: 0}, 7, transition, window_size=2
            )

    def test_float_is_rejected_by_exact_strategy(self) -> None:
        transition = lambda n, get: 1.5
        with self.assertRaises(TypeError):
            compute_bottom_up_window(
                {1: 0}, 2, transition, window_size=1
            )


if __name__ == "__main__":
    unittest.main()
