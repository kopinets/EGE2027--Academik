from __future__ import annotations

import unittest

from ege2027.engine import solve_text
from ege2027.task16_recurrence_system import parse_task16_recurrence_system


VARIANT_301 = """
F(n) = F(n - 4) + 4620, если n >= 20
F(n) = 8 * (G(n - 12) - 21), если n < 20
G(n) = n/4 + 18, если n >= 384242
G(n) = 12 + G(n + 41), если n < 384242
Чему равно значение функции F(913)?
"""

VARIANT_302 = """
F(n) = F(n - 5) + 5580, если n >= 25
F(n) = 12 * (G(n - 11) - 14), если n < 25
G(n) = n/6 + 34, если n >= 395881
G(n) = 13 + G(n + 39), если n < 395881
Чему равно значение функции F(937)?
"""


class CoupledRecurrenceTask16Tests(unittest.TestCase):
    def test_variant_in2510301_answer_and_codegen(self) -> None:
        result = parse_task16_recurrence_system(VARIANT_301)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 2703082)
        self.assertTrue(result.code_verified)
        self.assertEqual(result.parameters["f_steps"], 224)
        self.assertEqual(result.parameters["g_steps"], 9372)

    def test_variant_302_regression(self) -> None:
        result = parse_task16_recurrence_system(VARIANT_302)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 3396736)
        self.assertTrue(result.code_verified)

    def test_engine_routes_task16_to_coupled_solver(self) -> None:
        result = solve_text(VARIANT_301, task=16, exam="approved2027")
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 2703082)

    def test_incomplete_forward_branch_is_not_guessed(self) -> None:
        incomplete = VARIANT_301.replace("G(n) = 12 + G(n + 41), если n < 384242", "")
        result = parse_task16_recurrence_system(incomplete)
        self.assertEqual(result.status, "needs_input")
        self.assertIsNone(result.answer)


if __name__ == "__main__":
    unittest.main()
