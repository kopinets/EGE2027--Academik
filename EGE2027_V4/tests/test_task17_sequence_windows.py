"""Синтетические тесты потоковой обработки соседних окон."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from ege2027.sequence_windows import (
    WindowCondition,
    analyze_windows,
    iter_integers,
    solve_task17_sequence_file,
    verify_windows_bruteforce,
)


class SequenceWindowsTests(unittest.TestCase):
    def test_pairs_stream_and_bruteforce(self) -> None:
        values = [1, 2, 3, 4, 5]
        condition = WindowCondition(2, 3, 0)
        self.assertEqual(analyze_windows(iter(values), condition),
                         verify_windows_bruteforce(values, condition))

    def test_triples_negative_values(self) -> None:
        values = [-4, 1, 3, 2, 7, -2]
        condition = WindowCondition(3, 2, 0)
        self.assertEqual(analyze_windows(values, condition),
                         verify_windows_bruteforce(values, condition))

    def test_file_loader_and_solver(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "numbers with spaces.txt"
            path.write_text("1 2\n3 4 5\n", encoding="utf-8")
            self.assertEqual(list(iter_integers(path)), [1, 2, 3, 4, 5])
            result = solve_task17_sequence_file(path, WindowCondition(2, 3, 0))
            self.assertEqual(result.answer, 2)

    def test_invalid_condition_and_bad_token(self) -> None:
        with self.assertRaises(ValueError):
            WindowCondition(4, 2)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.txt"
            path.write_text("1 nope 3", encoding="utf-8")
            with self.assertRaises(ValueError):
                list(iter_integers(path))


if __name__ == "__main__":
    unittest.main()
