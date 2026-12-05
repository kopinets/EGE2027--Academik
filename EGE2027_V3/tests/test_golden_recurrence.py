"""Golden №16: независимые якоря, стратегии и codegen-exec."""
from __future__ import annotations

import unittest

from ege2027.core import verify_code
from ege2027.golden_recurrence import golden_anchor_names, run_golden_anchor, solve_golden_anchor


class GoldenRecurrenceTests(unittest.TestCase):
    def _check(self, name: str, expected: int) -> None:
        result = run_golden_anchor(name)
        self.assertEqual(result.status, "pass", result.details)
        self.assertEqual(result.expected, expected)
        self.assertTrue(result.values)
        for strategy, actual in result.values.items():
            self.assertEqual(actual, expected, f"{name}/{strategy}: {result.details}")
        self.assertNotIn("lru_cache", "\\n".join(result.code_styles))
        if name in ("T2", "T3"):
            self.assertEqual(set(result.values), {"chain_product", "analytic_reduction"})
        for style_number, code in enumerate(result.code_styles, 1):
            ok, message = verify_code(code, expected)
            self.assertTrue(ok, f"{name}, style {style_number}: {message}")
        solution = solve_golden_anchor(name)
        self.assertEqual(solution.status, "solved", solution.warnings)

    def test_t1_dependency_system(self) -> None:
        self._check("T1", 37861)

    def test_t2_large_step_three_exact_ratio(self) -> None:
        self._check("T2", 1431)

    def test_t3_large_step_five_and_floor(self) -> None:
        self._check("T3", 24994270044009)

    def test_t4_factorial_ratio_exact(self) -> None:
        self._check("T4", 9241591)

    def test_t5_fibonacci_40(self) -> None:
        self._check("T5", 102334155)

    def test_t6_base_only_in_h(self) -> None:
        self._check("T6", 13)

    def test_anchor_catalog(self) -> None:
        self.assertEqual(golden_anchor_names(), ("T1", "T2", "T3", "T4", "T5", "T6"))


if __name__ == "__main__":
    unittest.main()
