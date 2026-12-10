"""Regression tests for task 15 linear-inequality parameter search."""
import unittest

from ege2027.model import SolutionStatus
from ege2027.solvers_v3 import parse_task15, solve_task15_logic_inequality


TASK15_TEXT = (
    "Для задания №15 найдите наименьшее целое неотрицательное A, при котором "
    "выражение (y < A) ∧ (x < A) ∨ (89 241 < 5y + x) "
    "истинно для всех положительных целых x и y."
)


class LogicInequalityTask15Tests(unittest.TestCase):
    def test_variant_formula_returns_89237(self):
        result = parse_task15(TASK15_TEXT)
        self.assertEqual(result.status, SolutionStatus.SOLVED, result.warnings)
        self.assertEqual(result.answer, 89237)
        self.assertEqual(result.parameters["coefficient_y"], 5)
        self.assertEqual(result.parameters["coefficient_x"], 1)
        self.assertEqual(result.parameters["threshold"], 89241)
        self.assertTrue(result.code_verified)

    def test_predecessor_has_a_counterexample(self):
        self.assertLessEqual(5 * 1 + 89236, 89241)
        self.assertGreater(5 * 1 + 89237, 89241)

    def test_direct_solver_handles_implicit_unit_coefficient(self):
        result = solve_task15_logic_inequality(5, 1, 89241)
        self.assertEqual(result.answer, 89237)
        self.assertTrue(result.code_verified)
        self.assertIn("A = 0", result.code)


if __name__ == "__main__":
    unittest.main()
