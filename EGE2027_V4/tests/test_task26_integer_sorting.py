from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

from ege2027.engine import solve_text
from ege2027.task26_integer_sorting import (
    load_task26_file, parse_task26_condition, solve_task26_integer,
    solve_task26_integer_file, verify_task26_integer_bruteforce,
)


class Task26IntegerSortingTests(unittest.TestCase):
    def _write_file(self, values):
        directory = tempfile.TemporaryDirectory()
        path = Path(directory.name) / "26.txt"
        path.write_text(str(len(values)) + "\n" + "\n".join(map(str, values)) + "\n", encoding="utf-8")
        return directory, path

    def test_pairs_sum_divisible_by_k_and_cli_route(self):
        values = [1, 4, 2, 3, 5, 0, 10, 6, 9, 11]
        directory, path = self._write_file(values)
        try:
            self.assertEqual(load_task26_file(path), values)
            condition = "Задание №26. Найдите количество пар элементов, сумма которых делится на 5."
            kind, params = parse_task26_condition(condition)
            self.assertEqual(kind, "pairs_sum_divisible")
            result = solve_task26_integer(load_task26_file(path), kind, params)
            self.assertEqual(result.status, "solved")
            self.assertEqual(result.answer, "10")
            self.assertEqual(solve_task26_integer_file(path, condition).answer, "10")
            routed = solve_text(condition, 26, str(path), exam="approved2027")
            self.assertEqual(routed.status, "solved")
            self.assertEqual(routed.answer, "10")
            script = Path(__file__).resolve().parents[1] / "EGE2027.py"
            cli = subprocess.run(
                [sys.executable, str(script), "solve", "--task", "26", "--file", str(path),
                 "--text", condition, "--exam", "approved2027", "--plain"],
                capture_output=True, text=True, encoding="utf-8", check=False,
            )
            self.assertEqual(cli.returncode, 0, cli.stderr)
            self.assertIn("10", cli.stdout)
        finally:
            directory.cleanup()

    def test_pairs_difference_not_greater_than_d(self):
        values = [1, 3, 6, 8, 10, 12, 16, 20, 25, 30]
        kind, params = parse_task26_condition("Найдите количество пар элементов, разность которых не превышает 5.")
        result = solve_task26_integer(values, kind, params)
        self.assertEqual(result.answer, "13")
        self.assertTrue(verify_task26_integer_bruteforce(values, kind, params, 13))

    def test_zero_difference_counts_only_equal_values(self):
        values = [7, 7, 5, 5, 1]
        kind, params = parse_task26_condition(
            "Найдите количество пар элементов, разность которых не превышает 0."
        )
        self.assertEqual(params["max_difference"], 0)
        result = solve_task26_integer(values, kind, params)
        self.assertEqual(result.answer, "2")
        self.assertTrue(verify_task26_integer_bruteforce(values, kind, params, 2))

    def test_triples_product_divisible_by_k(self):
        values = [2, 3, 4, 6, 9, 10, 12, 15]
        kind, params = parse_task26_condition("Найдите количество троек элементов, произведение которых кратно 12.")
        result = solve_task26_integer(values, kind, params)
        self.assertEqual(result.answer, "45")
        self.assertTrue(verify_task26_integer_bruteforce(values, kind, params, 45))

    def test_maximum_sum_of_two_elements_with_difference_limit(self):
        values = [12, -5, 7, 30, 1, 18, 24, 0, 9, 16]
        kind, params = parse_task26_condition(
            "Найдите максимальную сумму двух элементов, разность которых не превышает 3."
        )
        result = solve_task26_integer(values, kind, params)
        self.assertEqual(kind, "max_sum_two")
        self.assertEqual(result.answer, "34")
        self.assertEqual(solve_task26_integer(values, "max_sum_two", {}).answer, "54")

    def test_count_elements_strictly_above_arithmetic_mean(self):
        values = list(range(1, 11))
        kind, params = parse_task26_condition("Найдите количество элементов, больших среднего арифметического.")
        self.assertEqual(solve_task26_integer(values, kind, params).answer, "5")

    def test_pairs_first_element_greater_than_second(self):
        values = [5, 1, 4, 2, 3, 3, 0, 6, 1, 8]
        kind, params = parse_task26_condition("Найдите количество пар, где первый элемент больше второго.")
        self.assertEqual(solve_task26_integer(values, kind, params).answer, "20")

    def test_large_input_10000_under_two_seconds(self):
        values = list(range(10_000))
        started = time.perf_counter()
        result = solve_task26_integer(values, "pairs_sum_divisible", {"divisor": 7})
        self.assertEqual(result.answer, "7142142")
        self.assertLess(time.perf_counter() - started, 2.0)


if __name__ == "__main__":
    unittest.main()
