from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest

from ege2027.task26_server_log import parse_task26_line, solve_task26, solve_task26_text, time_to_seconds
from ege2027.engine import solve_text


class Task26ServerLogTests(unittest.TestCase):
    def _solve_file(self, text: str):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "26.txt"
            path.write_text(text, encoding="utf-8")
            return solve_task26(path)

    def test_fipi_2027_perspective_example_and_cli_route(self):
        source = (
            "8 140000\n"
            "01:01:01 101 20000\n"
            "03:03:03 202 110000\n"
            "05:05:05 101 90000\n"
            "07:07:07 303 62000\n"
            "10:10:10 101 48000\n"
            "15:15:15 202 12000\n"
            "21:21:21 303 120000\n"
            "23:23:23 404 134000\n"
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "26.txt"
            path.write_text(source, encoding="utf-8")
            result = solve_task26(path)
            routed = solve_text("Задание №26. Сервер выполняет запросы на передачу данных и создаёт резервные копии.",
                                26, str(path), exam="perspective")
            script = Path(__file__).resolve().parents[1] / "EGE2027.py"
            cli_result = subprocess.run(
                [sys.executable, str(script), "solve", "--task", "26", "--file", str(path),
                 "--text", "Задание №26. Журнал запросов сервера и резервные копии.",
                 "--exam", "perspective", "--plain"],
                capture_output=True, text=True, encoding="utf-8", check=False,
            )
        self.assertEqual(cli_result.returncode, 0, cli_result.stderr)
        self.assertIn("303 220000", cli_result.stdout)
        self.assertEqual(str(result.status), "solved")
        self.assertEqual(result.answer, "303 220000")
        self.assertEqual(routed.answer, "303 220000")
        self.assertEqual(parse_task26_line("11:59:59 42 100"), ("11:59:59", 42, 100))
        self.assertEqual(time_to_seconds("11:59:59"), 43199)

    def test_small_input_manual_calculation(self):
        source = ("5 100\n08:00:00 10 40\n09:00:00 20 50\n10:00:00 10 20\n"
                  "11:00:00 30 30\n12:00:00 20 60\n")
        self.assertEqual(self._solve_file(source).answer, "20 90")

    def test_all_requests_fit_without_backup(self):
        result = solve_task26_text("3 100\n08:00:00 1 10\n08:01:00 2 20\n08:02:00 2 30\n")
        self.assertEqual(result.answer, "2 0")
        self.assertEqual(result.parameters["backups"], [])

    def test_all_backups_after_cutoff_are_excluded(self):
        source = "3 100\n12:00:00 1 60\n12:01:00 2 50\n13:00:00 1 70\n"
        self.assertEqual(solve_task26_text(source).answer, "1 0")

    def test_equal_client_totals_choose_maximum_id(self):
        self.assertEqual(solve_task26_text("2 100\n08:00:00 10 40\n08:01:00 20 40\n").answer, "20 0")

    def test_large_input_1000_records_under_two_seconds(self):
        rows = ["1000 500"]
        for second in range(1000):
            hh, remainder = divmod(second, 3600)
            mm, ss = divmod(remainder, 60)
            rows.append(f"{hh:02d}:{mm:02d}:{ss:02d} {second % 10 + 1} 1")
        started = time.perf_counter()
        result = solve_task26_text("\n".join(rows) + "\n")
        self.assertEqual(result.answer, "10 500")
        self.assertLess(time.perf_counter() - started, 2.0)


if __name__ == "__main__":
    unittest.main()
