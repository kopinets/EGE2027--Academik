"""Order 62: topological schedule, count processes completed within first N ms."""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

from ege2027.engine import solve_text
from ege2027.solvers_v3 import solve_task22_completed_by, solve_task22_processes

CONDITION = (
    "Определите количество процессов, которые завершатся за первые 26 мс. "
    "Считать, что каждый процесс начинается в самое раннее допустимое время. "
    "Нумерация миллисекунд начинается с 1."
)


class Task22CompletedByDeadlineTests(unittest.TestCase):
    def _example_rows(self):
        return [
            [1, 3, 0],
            [2, 4, "1"],
            [3, 2, "2; 4"],
            [4, 5, 0],
            [5, 8, "1; 4"],
            [6, 3, "1"],
        ]

    def test_published_example_uses_inclusive_millisecond_numbering(self):
        result = solve_task22_completed_by(self._example_rows(), 9)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, "5")
        self.assertEqual(result.parameters["finish_ms_by_id"], {
            1: 3, 2: 7, 3: 9, 4: 5, 5: 13, 6: 6,
        })
        self.assertEqual(result.parameters["completed_ids"], [1, 2, 3, 4, 6])
        self.assertTrue(result.code_verified)

    def test_old_active_at_time_solver_is_unchanged(self):
        result = solve_task22_processes(self._example_rows(), target_ms=7)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, "3")
        self.assertEqual(result.parameters["active_ids"], [2, 3, 5])

    def test_cycle_and_missing_dependency_return_needs_input(self):
        cycle = solve_task22_completed_by([[1, 1, 2], [2, 1, 1]], 26)
        missing = solve_task22_completed_by([[1, 1, 99]], 26)
        self.assertEqual(cycle.status, "needs_input")
        self.assertEqual(missing.status, "needs_input")
        self.assertIsNone(cycle.answer)
        self.assertIsNone(missing.answer)

    def test_real_in2610201_ods_result(self):
        project_root = Path(__file__).resolve().parents[1]
        data_file = project_root / "data" / "Faily_IN11" / "22.ods"
        self.assertTrue(data_file.is_file(), data_file)
        result = solve_text(
            CONDITION,
            task=22,
            exam="approved2027",
            data_file=str(data_file),
            sheet="Лист1",
        )
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, "FILL_EXPECTED_ANSWER", result.parameters)
        self.assertTrue(result.code_verified)
        self.assertEqual(result.parameters["deadline_ms"], 26)
        self.assertEqual(result.parameters["process_count"], 23)

    def test_auto_detection_selects_completed_by_deadline_subtype(self):
        project_root = Path(__file__).resolve().parents[1]
        data_file = project_root / "data" / "Faily_IN11" / "22.ods"
        result = solve_text(
            CONDITION, task=None, exam="auto",
            data_file=str(data_file), sheet="Лист1",
        )
        self.assertEqual(result.task, 22)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, "FILL_EXPECTED_ANSWER")


def test_real_task22_cli_output(capsys):
    project_root = Path(__file__).resolve().parents[1]
    data_file = project_root / "data" / "Faily_IN11" / "22.ods"
    completed = subprocess.run(
        [
            sys.executable, str(project_root / "EGE2027.py"), "solve",
            "--task", "22", "--exam", "approved2027",
            "--text", CONDITION, "--file", str(data_file),
            "--sheet", "Лист1", "--plain",
        ],
        cwd=project_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=45,
    )
    assert completed.returncode == 0, (completed.stdout or "") + (completed.stderr or "")
    assert "ОТВЕТ: FILL_EXPECTED_ANSWER" in completed.stdout
    with capsys.disabled():
        print("\nORDER62_TASK22_CLI_OUTPUT_BEGIN")
        print(completed.stdout.rstrip())
        print("ORDER62_TASK22_CLI_OUTPUT_END")


if __name__ == "__main__":
    unittest.main()
