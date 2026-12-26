from __future__ import annotations

import time
import unittest
from pathlib import Path

from ege2027.engine import solve_text
from ege2027.task24_radix18 import (
    solve_task24_radix18_text,
    verify_task24_radix18_bruteforce,
)

CONDITION = (
    "Задание №24. Файл состоит из символов 0-9 и A-Z. "
    "Допустимые цифры 18-ричной системы — 0-9 и A-H; буквы I-Z являются "
    "разделителями. Найдите максимальную по значению непрерывную подстроку, "
    "которая начинается на нечётную цифру и оканчивается цифрой 6. "
    "Ответ переведите в десятичную систему."
)


class Task24Radix18Tests(unittest.TestCase):
    def test_small_known_example(self):
        result = solve_task24_radix18_text("1A6Z3H6ZA96")
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, "1284")
        self.assertEqual(result.parameters["winning_substring"], "3H6")
        self.assertEqual(result.parameters["eligible_segments"], 2)
        self.assertTrue(result.code_verified)

    def test_no_eligible_substring_returns_needs_input(self):
        result = solve_task24_radix18_text("2A6Z3B5Z0H6")
        self.assertEqual(result.status, "needs_input")
        self.assertIsNone(result.answer)
        self.assertIn("Подходящая 18-ричная подстрока", result.missing)

    def test_real_file_answer_and_independent_check(self):
        root = Path(__file__).resolve().parents[1]
        data_file = root / "data" / "Faily_IN11" / "24.txt"
        self.assertTrue(data_file.is_file(), data_file)
        text = data_file.read_text(encoding="utf-8-sig")
        started = time.perf_counter()
        direct = solve_task24_radix18_text(text, str(data_file))
        elapsed = time.perf_counter() - started
        self.assertEqual(direct.status, "solved", direct.warnings)
        self.assertEqual(direct.answer, "33190170")
        self.assertEqual(direct.parameters["winning_substring"], "HA30E6")
        self.assertEqual(direct.parameters["eligible_segments"], 2976)
        self.assertTrue(verify_task24_radix18_bruteforce(text, 33190170))
        self.assertLess(elapsed, 10.0)

        routed = solve_text(CONDITION, task=24, data_file=str(data_file), exam="approved2027")
        self.assertEqual(routed.status, "solved", routed.warnings)
        self.assertEqual(routed.answer, "33190170")

    def test_auto_detection_recognizes_radix18_delimited_variant(self):
        from ege2027.engine import detect_task, classify_task_ir
        ir = classify_task_ir(CONDITION, exam="approved2027")
        self.assertEqual(ir.task_number, 24)
        self.assertEqual(ir.subtype, "radix18_delimited_maximum_substring")
        self.assertEqual(detect_task(CONDITION, exam="approved2027"), 24)

    def test_legacy_arithmetic_fragment_solver_is_preserved(self):
        from ege2027.solvers_v3 import solve_task24_longest_expression
        old = solve_task24_longest_expression("12*34-56+78")
        self.assertEqual(old.operation, "longest_valid_arithmetic_fragment")
        self.assertGreater(old.answer, 0)


if __name__ == "__main__":
    unittest.main()
