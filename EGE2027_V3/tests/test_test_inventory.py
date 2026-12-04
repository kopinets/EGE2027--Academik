"""Тесты AST-инвентаризатора тестовых определений."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.test_inventory import count_tests


class TestInventoryTests(unittest.TestCase):
    def test_counts_module_functions_and_collectable_test_methods(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "test_sample.py").write_text(
                "def test_one(): pass\n"
                "class TestSample(unittest.TestCase):\n"
                "    def test_two(self): pass\n"
                "    def helper(self): pass\n",
                encoding="utf-8",
            )
            self.assertEqual(count_tests(root)[0], 2)

    def test_ignores_non_test_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "sample.py").write_text("def test_hidden(): pass\n", encoding="utf-8")
            self.assertEqual(count_tests(root), (0, []))

    def test_reports_parse_errors_without_counting_them(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "test_broken.py").write_text("def test_bad(:\n", encoding="utf-8")
            total, details = count_tests(root)
            self.assertEqual(total, 0)
            self.assertEqual(details[0][1], -1)

    def test_ignores_nested_functions_and_non_test_classes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "test_scope.py").write_text(
                "def helper():\n"
                "    def test_nested(): pass\n"
                "class Ordinary:\n"
                "    def test_not_collected(self): pass\n"
                "class TestCollected:\n"
                "    def test_method(self): pass\n",
                encoding="utf-8",
            )
            self.assertEqual(count_tests(root)[0], 1)


if __name__ == "__main__":
    unittest.main()
