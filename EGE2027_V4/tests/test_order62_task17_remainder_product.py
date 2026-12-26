"""Order 62: remainder-product adjacent-pair solver tests."""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

from ege2027.engine import solve_text
from ege2027.sequence_windows import (
    analyze_remainder_product_pairs,
    solve_task17_remainder_pair_file,
)

CONDITION = (
    "В файле содержится последовательность целых неотрицательных чисел. "
    "Определите количество пар последовательности, в которых произведение "
    "остатков от деления обоих элементов на 181 равно минимальному элементу "
    "последовательности. Под парой подразумеваются два идущих подряд элемента."
)


def _run_cli(project_root: Path) -> subprocess.CompletedProcess[str]:
    data_file = project_root / "data" / "Faily_IN11" / "17.txt"
    command = [
        sys.executable, str(project_root / "EGE2027.py"), "solve",
        "--task", "17", "--exam", "approved2027",
        "--text", CONDITION, "--file", str(data_file), "--plain",
    ]
    return subprocess.run(
        command, cwd=project_root, capture_output=True, text=True,
        encoding="utf-8", errors="replace", timeout=45,
    )


class Task17RemainderProductTests(unittest.TestCase):
    def test_literal_condition_and_both_alternative_readings(self):
        values = [1, 181, 1, 182, 5]
        result = analyze_remainder_product_pairs(values)
        self.assertEqual(result["minimum"], 1)
        self.assertEqual(result["remainder_product"], {"count": 1, "maximum_sum": 183})
        self.assertEqual(
            result["raw_product_equals_min_times_divisor"],
            {"count": 2, "maximum_sum": 182},
        )
        self.assertEqual(
            result["raw_product_times_divisor_equals_min"],
            {"count": 0, "maximum_sum": None},
        )

    def test_minimum_zero_makes_two_literal_readings_coincide(self):
        values = [0, 181, 0, 4, 0]
        result = analyze_remainder_product_pairs(values)
        self.assertEqual(
            result["raw_product_equals_min_times_divisor"],
            {"count": 4, "maximum_sum": 181},
        )
        self.assertEqual(
            result["raw_product_times_divisor_equals_min"],
            {"count": 4, "maximum_sum": 181},
        )

    def test_invalid_values_are_rejected(self):
        for values in ([-1, 2], [0, 100001], [1]):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    analyze_remainder_product_pairs(values)

    def test_real_in2610201_file(self):
        project_root = Path(__file__).resolve().parents[1]
        data_file = project_root / "data" / "Faily_IN11" / "17.txt"
        self.assertTrue(data_file.is_file(), data_file)
        # Трактовка: произведение остатков от деления обоих элементов на 181 равно минимуму последовательности.
        values = [int(token) for token in data_file.read_text(encoding="utf-8-sig").split()]
        self.assertEqual(min(values), 0)
        result = solve_task17_remainder_pair_file(data_file)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, "98 19084")
        self.assertTrue(result.code_verified)
        self.assertEqual(result.parameters["numbers"], 10001)
        self.assertEqual(result.parameters["minimum"], 0)
        self.assertEqual(result.parameters["remainder_product"], {
            "count": 98, "maximum_sum": 19084,
        })
        self.assertEqual(result.parameters["raw_product_equals_min_times_divisor"]["count"], 2)
        self.assertEqual(result.parameters["raw_product_times_divisor_equals_min"]["count"], 2)

    def test_auto_detection_routes_to_task17(self):
        project_root = Path(__file__).resolve().parents[1]
        data_file = project_root / "data" / "Faily_IN11" / "17.txt"
        result = solve_text(CONDITION, task=None, exam="approved2027", data_file=str(data_file))
        self.assertEqual(result.task, 17)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, "98 19084")


def test_real_task17_cli_stdout_is_visible_in_ci(capsys):
    project_root = Path(__file__).resolve().parents[1]
    completed = _run_cli(project_root)
    assert completed.returncode == 0, (completed.stdout or "") + (completed.stderr or "")
    assert "ОТВЕТ: 98 19084" in completed.stdout
    with capsys.disabled():
        print("\nORDER62_TASK17_CLI_OUTPUT_BEGIN")
        print(completed.stdout.rstrip())
        print("ORDER62_TASK17_CLI_OUTPUT_END")


if __name__ == "__main__":
    unittest.main()
