"""Order 62: seven-column sum-of-rows solver tests."""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

from ege2027.engine import solve_text
from ege2027.solvers_v3 import solve_task9_five_numbers, solve_task9_seven_numbers

CONDITION = (
    "Откройте файл электронной таблицы, содержащей в каждой строке семь целых чисел. "
    "Определите сумму чисел строк таблицы, для чисел которых выполнены оба условия. "
    "В строке все числа различны. Удвоенная сумма максимального и минимального числа "
    "строки не меньше квадрата минимального из оставшихся чисел."
)


def _run_cli(project_root: Path) -> subprocess.CompletedProcess[str]:
    data_file = project_root / "data" / "Faily_IN11" / "9.ods"
    command = [
        sys.executable, str(project_root / "EGE2027.py"), "solve",
        "--task", "9", "--exam", "approved2027",
        "--text", CONDITION, "--file", str(data_file), "--plain",
    ]
    return subprocess.run(
        command, cwd=project_root, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=45,
    )


class Task9SevenNumberSumTests(unittest.TestCase):
    def test_strictly_distinct_and_remaining_minimum_with_equality(self):
        rows = [
            [-5, 2, 3, 4, 5, 6, 7],       # 2*(-5+7) = 2**2: include
            [1, 20, 21, 22, 23, 24, 25],  # 2*(1+25) < 20**2: exclude
            [1, 2, 3, 4, 5, 6, 6],        # duplicate: exclude
            [1, 2, 3, 4, 5, 6, 7],        # include
        ]
        result = solve_task9_seven_numbers(rows)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 50)
        self.assertEqual(result.parameters["checked_rows"], 4)
        self.assertEqual(result.parameters["matching_rows"], 2)
        self.assertEqual(result.parameters["independent_answer"], 50)
        self.assertTrue(result.code_verified)

    def test_incomplete_or_fractional_rows_return_needs_input(self):
        incomplete = solve_task9_seven_numbers([[1, 2, 3, 4, 5, 6]])
        fractional = solve_task9_seven_numbers([[1, 2, 3, 4, 5, 6, "7.5"]])
        self.assertEqual(incomplete.status, "needs_input")
        self.assertEqual(fractional.status, "needs_input")
        self.assertIsNone(incomplete.answer)
        self.assertIsNone(fractional.answer)

    def test_old_five_column_solver_is_unchanged(self):
        old_rows = [
            ["A", "B", "C", "D", "E"],
            [1, 2, 3, 4, 10],
            [1, 1, 2, 3, 9],
            [1, 2, 3, 4, 5],
        ]
        result = solve_task9_five_numbers(old_rows)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 2)

    def test_real_in2610201_ods_answer(self):
        project_root = Path(__file__).resolve().parents[1]
        data_file = project_root / "data" / "Faily_IN11" / "9.ods"
        self.assertTrue(data_file.is_file(), data_file)
        result = solve_text(CONDITION, task=9, exam="approved2027", data_file=str(data_file))
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 365003)
        self.assertTrue(result.code_verified)
        self.assertEqual(result.parameters["columns_per_row"], 7)
        self.assertEqual(result.parameters["checked_rows"], 20000)
        self.assertEqual(result.answer, result.parameters["independent_answer"])

    def test_auto_detection_selects_seven_column_sum_subtype(self):
        project_root = Path(__file__).resolve().parents[1]
        data_file = project_root / "data" / "Faily_IN11" / "9.ods"
        result = solve_text(CONDITION, task=None, exam="auto", data_file=str(data_file))
        self.assertEqual(result.task, 9)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 365003)


def test_real_task9_cli_stdout_is_visible_in_ci(capsys):
    project_root = Path(__file__).resolve().parents[1]
    completed = _run_cli(project_root)
    assert completed.returncode == 0, (completed.stdout or "") + (completed.stderr or "")
    assert "ОТВЕТ: 365003" in completed.stdout
    with capsys.disabled():
        print("\nORDER62_TASK9_CLI_OUTPUT_BEGIN")
        print(completed.stdout.rstrip())
        print("ORDER62_TASK9_CLI_OUTPUT_END")


if __name__ == "__main__":
    unittest.main()
