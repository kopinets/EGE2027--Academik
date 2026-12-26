"""Синтетические проверки графового движка рекуррентных функций."""
from __future__ import annotations

import unittest
from fractions import Fraction

from ege2027.recurrence_system import (
    BaseCase,
    RecurrenceFunction,
    RecurrenceSystem,
    chain_product_ratio,
)


class RecurrenceSystemTests(unittest.TestCase):
    def test_function_graph_f_to_g_to_h(self) -> None:
        system = RecurrenceSystem((
            RecurrenceFunction("H", (BaseCase(0, 0, 2),),
                               lambda n, get: get("H", n - 1) + 1,
                               (("H", 1),)),
            RecurrenceFunction("G", (BaseCase(0, 0, 3),),
                               lambda n, get: get("H", n - 1) * 2,
                               (("H", 1),)),
            RecurrenceFunction("F", (BaseCase(0, 0, 1),),
                               lambda n, get: get("G", n - 1) + get("H", n - 1),
                               (("G", 1), ("H", 1))),
        ))
        results = system.cross_check((("F", 3), ("G", 3), ("H", 3)))
        self.assertEqual(results["window"].values[("H", 3)], 5)
        self.assertEqual(results["full"].values, results["window"].values)

    def test_only_h_has_base_case(self) -> None:
        system = RecurrenceSystem((
            RecurrenceFunction("H", (BaseCase(0, 0, 2),),
                               lambda n, get: get("H", n - 1) + 1,
                               (("H", 1),)),
            RecurrenceFunction("G", (),
                               lambda n, get: get("H", n - 1) * 2,
                               (("H", 1),), start_n=1),
            RecurrenceFunction("F", (),
                               lambda n, get: get("G", n - 1) + get("H", n - 1),
                               (("G", 1), ("H", 1)), start_n=2),
        ))
        result = system.cross_check((("F", 4),))
        self.assertEqual(result["window"].values[("F", 4)], 13)

    def test_multiple_base_intervals_and_factorial(self) -> None:
        system = RecurrenceSystem((
            RecurrenceFunction("F", (BaseCase(0, 0, 1), BaseCase(1, 1, 1)),
                               lambda n, get: n * get("F", n - 1),
                               (("F", 1),)),
        ))
        results = system.cross_check((("F", 6),))
        self.assertEqual(results["window"].values[("F", 6)], 720)

    def test_fraction_and_mathematical_floor(self) -> None:
        system = RecurrenceSystem((
            RecurrenceFunction("Q", (BaseCase(0, 0, Fraction(1, 3)),),
                               lambda n, get: get("Q", n - 1) + Fraction(1, 3),
                               (("Q", 1),)),
        ))
        result = system.compute((("Q", 2),), "window")
        self.assertEqual(result.values[("Q", 2)], Fraction(1, 1))
        self.assertEqual(system.floor_value(Fraction(-4, 3)), -2)

    def test_analytic_strategy_cross_checked(self) -> None:
        system = RecurrenceSystem((
            RecurrenceFunction("F", (BaseCase(0, 0, 0),),
                               lambda n, get: get("F", n - 1) + 2,
                               (("F", 1),), analytic=lambda n: 2 * n),
        ))
        results = system.cross_check((("F", 10),))
        self.assertEqual(set(results), {"full", "window", "analytic"})
        self.assertEqual(results["analytic"].values[("F", 10)], 20)

    def test_non_decreasing_dependency_rejected(self) -> None:
        with self.assertRaises(ValueError):
            RecurrenceFunction("F", (BaseCase(0, 0, 1),),
                               lambda n, get: get("F", n),
                               (("F", 0),))

    def test_function_order_is_topological_even_when_declared_reverse(self) -> None:
        system = RecurrenceSystem((
            RecurrenceFunction("F", (), lambda n, get: get("G", n - 1) + get("H", n - 1),
                               (("G", 1), ("H", 1)), start_n=2),
            RecurrenceFunction("G", (), lambda n, get: 2 * get("H", n - 1),
                               (("H", 1),), start_n=1),
            RecurrenceFunction("H", (BaseCase(0, 0, 2),),
                               lambda n, get: get("H", n - 1) + 1,
                               (("H", 1),), start_n=0),
        ))
        self.assertEqual(system.topological_names, ("H", "G", "F"))
        result = system.compute((("F", 4),), "window")
        self.assertEqual(result.values[("F", 4)], 13)

    def test_cross_function_cycle_is_rejected(self) -> None:
        a = RecurrenceFunction("A", (), lambda n, get: get("B", n - 1), (("B", 1),))
        b = RecurrenceFunction("B", (), lambda n, get: get("A", n - 1), (("A", 1),))
        with self.assertRaisesRegex(ValueError, "образуют цикл"):
            RecurrenceSystem((a, b))

    def test_chain_product_ratio_avoids_recurrence_values(self) -> None:
        ratio = chain_product_ratio(12, 3, 3, lambda n: n + 3)
        self.assertEqual(ratio, 15 * 12 * 9)
        self.assertEqual(chain_product_ratio(8, 8, 2, lambda n: n), 1)
        with self.assertRaisesRegex(ValueError, "классу вычетов"):
            chain_product_ratio(10, 3, 3, lambda n: n + 1)
        with self.assertRaisesRegex(ValueError, "положительным"):
            chain_product_ratio(10, 0, 0, lambda n: n + 1)


if __name__ == "__main__":
    unittest.main()
