"""Regression tests for task 2 boolean-table text extraction."""
import unittest
from unittest.mock import patch

from ege2027.model import Solution, SolutionStatus
from ege2027.solvers_v3 import parse_task2, solve_task2_truth_table


EXPECTED_ROWS = [
    [None, 0, None, None, 0],
    [0, 1, None, 0, 0],
    [None, None, None, 1, 0],
]

TASK2_PREFIX = (
    "Миша заполнял таблицу истинности логической функции F\n"
    "¬w ∨ ((z → x) → y),\n"
    "но успел заполнить лишь фрагмент из трёх различных её строк, "
    "даже не указав соответствие переменных столбцам.\n"
)


class BooleanTableFragmentParsingTests(unittest.TestCase):
    def _assert_real_fragment_is_parsed(self, table: str) -> None:
        solved = Solution(
            2, "boolean_table", "column_mapping", "solved",
            parameters={"rows": EXPECTED_ROWS},
        )
        with patch(
            "ege2027.solvers_v3.solve_task2_truth_table",
            return_value=solved,
        ) as solve:
            result = parse_task2(TASK2_PREFIX + table)
        self.assertEqual(result.status, SolutionStatus.SOLVED)
        solve.assert_called_once()
        self.assertEqual(solve.call_args.args[1], EXPECTED_ROWS)
        self.assertEqual(result.parameters["rows"], EXPECTED_ROWS)


    def test_variant_fragment_solves_yxwz(self):
        result = solve_task2_truth_table(
            "¬w ∨ ((z → x) → y)",
            EXPECTED_ROWS,
        )
        self.assertEqual(result.status, SolutionStatus.SOLVED)
        self.assertEqual(result.answer, "yxwz")
        self.assertTrue(result.code_verified)

    def test_whitespace_grid_with_header_and_underscore(self):
        table = (
            "1   2   3   4  | F\n"
            "_   0   _   _  | 0\n"
            "0   1   _   0  | 0\n"
            "_   _   _   1  | 0\n"
        )
        self._assert_real_fragment_is_parsed(table)

    def test_semicolon_csv_with_empty_cells(self):
        table = (
            " ;0;;;0\n"
            "0;1;;0;0\n"
            ";;;1;0\n"
        )
        self._assert_real_fragment_is_parsed(table)

    def test_comma_csv_with_empty_cells(self):
        table = (
            ",0,,,0\n"
            "0,1,,0,0\n"
            ",,,1,0\n"
        )
        self._assert_real_fragment_is_parsed(table)

    def test_whitespace_grid_without_header(self):
        table = (
            "_   0   _   _   0\n"
            "0   1   _   0   0\n"
            "_   _   _   1   0\n"
        )
        self._assert_real_fragment_is_parsed(table)

    def test_whitespace_grid_without_header_and_blank_spacing(self):
        table = (
            "    0           0\n"
            "0   1       0   0\n"
            "            1   0\n"
        )
        self._assert_real_fragment_is_parsed(table)

    def test_existing_pipe_delimited_format_is_preserved(self):
        table = (
            "| _ | 0 | _ | _ | 0 |\n"
            "| 0 | 1 | _ | 0 | 0 |\n"
            "| _ | _ | _ | 1 | 0 |\n"
        )
        self._assert_real_fragment_is_parsed(table)


if __name__ == "__main__":
    unittest.main()
