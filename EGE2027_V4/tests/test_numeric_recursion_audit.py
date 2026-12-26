"""Тесты AST-аудита float и рекурсивных лимитов."""
from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tools.audit_numeric_recursion import audit_paths, audit_source


class NumericRecursionAuditTests(unittest.TestCase):
    def test_float_division_cast_and_literal_detected(self) -> None:
        findings = audit_source("x = 10 / n\ny = float(x)\nz = 0.5")
        rules = {finding.rule for finding in findings}
        self.assertEqual(rules, {
            "I5-DIVISION-REVIEW", "I5-FLOAT-CAST", "I5-FLOAT-LITERAL"
        })

    def test_large_recursion_limit_detected(self) -> None:
        findings = audit_source("import sys\nsys.setrecursionlimit(10**8)")
        self.assertEqual(findings[0].rule, "I6-RECURSION-LIMIT")

    def test_small_recursion_limit_not_flagged(self) -> None:
        self.assertEqual(audit_source("sys.setrecursionlimit(1000)"), [])

    def test_directory_scan_is_deterministic(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "a.py").write_text("x = 1 / 2\n", encoding="utf-8")
            (root / "b.py").write_text("x = 3\n", encoding="utf-8")
            findings = audit_paths(root.glob("*.py"), root)
            self.assertEqual(len(findings), 1)
            self.assertEqual(findings[0].path, "a.py")


if __name__ == "__main__":
    unittest.main()
