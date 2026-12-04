"""Тесты нормализации и AST-санитайзера codegen."""
from __future__ import annotations

import unittest

from ege2027.codegen import sanitize_generated_code, verify_generated_artifact


class CodegenSanitizerTests(unittest.TestCase):
    def test_removes_numbered_lines_and_preserves_execution(self) -> None:
        source = "1. value = 20\n2. value += 22\n3. print(value)"
        code = sanitize_generated_code(source)
        self.assertEqual(code, "value = 20\nvalue += 22\nprint(value)\n")
        self.assertEqual(verify_generated_artifact(source, 42)[0], True)

    def test_dedents_code_block(self) -> None:
        source = "    answer = 6 * 7\n    print(answer)"
        self.assertEqual(sanitize_generated_code(source), "answer = 6 * 7\nprint(answer)\n")

    def test_rejects_forbidden_import(self) -> None:
        with self.assertRaisesRegex(ValueError, "allowlist"):
            sanitize_generated_code("import os\nprint('x')")

    def test_rejects_dynamic_execution(self) -> None:
        with self.assertRaisesRegex(ValueError, "allowlist"):
            sanitize_generated_code("exec('print(1)')")

    def test_rejects_malformed_syntax(self) -> None:
        with self.assertRaisesRegex(ValueError, "Синтаксически"):
            sanitize_generated_code("for value in range(3)\n    print(value)")

    def test_empty_source_rejected(self) -> None:
        with self.assertRaisesRegex(ValueError, "пуст"):
            sanitize_generated_code(" \n")


if __name__ == "__main__":
    unittest.main()
