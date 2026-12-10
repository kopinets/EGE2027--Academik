"""Regression tests for completing an incomplete Fano prefix code."""
import unittest

from ege2027.model import SolutionStatus
from ege2027.solvers_v3 import (
    optimal_additional_prefix_codes,
    parse_task4,
    solve_task4_fano_complete,
)


TASK4_TEXT = (
    "Для кодирования операций заданы коды: 3=100011, 4=11101, 5=10101. "
    "Нужно добавить 4 новых кодовых слова для операций +, -, * и /. "
    "Код должен удовлетворять условию Фано. Найдите минимальную суммарную "
    "длину четырёх дополнительных кодов."
)


class FanoCompleteTask4Tests(unittest.TestCase):
    def test_variant_condition_returns_11(self):
        result = parse_task4(TASK4_TEXT)
        self.assertEqual(result.status, SolutionStatus.SOLVED, result.warnings)
        self.assertEqual(result.answer, 11)
        self.assertEqual(result.parameters["additional_count"], 4)
        self.assertEqual(
            result.parameters["additional_codes"],
            ["00", "01", "1001", "110"],
        )
        self.assertTrue(result.code_verified)

    def test_selected_codes_are_prefix_free_with_fixed_codes(self):
        total, selected = optimal_additional_prefix_codes(
            ["100011", "11101", "10101"], 4
        )
        all_codes = ["100011", "11101", "10101", *selected]
        self.assertEqual(total, 11)
        for first in all_codes:
            for second in all_codes:
                if first != second:
                    self.assertFalse(second.startswith(first), (first, second))

    def test_direct_solver_returns_11(self):
        result = solve_task4_fano_complete(
            {"3": "100011", "4": "11101", "5": "10101"}, 4
        )
        self.assertEqual(result.status, SolutionStatus.SOLVED, result.warnings)
        self.assertEqual(result.answer, 11)
        self.assertTrue(result.code_verified)


if __name__ == "__main__":
    unittest.main()
