"""Синтетические тесты строкового исполнителя «Редактор»."""
from __future__ import annotations

import unittest

from ege2027.string_editor import (
    EditorRule,
    parse_editor_program,
    run_editor,
    solve_task12_editor,
    verify_editor_run,
)


class StringEditorTests(unittest.TestCase):
    def test_ordered_replacements(self) -> None:
        rules = (EditorRule("00", "1"), EditorRule("11", "0"))
        result = run_editor("0000", rules)
        self.assertEqual(result.value, "11")
        self.assertTrue(verify_editor_run("0000", rules, result))

    def test_parser_extracts_commands(self) -> None:
        rules = parse_editor_program(
            "ПОКА нашлось(00)\nЗАМЕНИТЬ(00, 1)\nКОНЕЦ ПОКА"
        )
        self.assertEqual(rules, (EditorRule("00", "1"),))

    def test_solver_codegen(self) -> None:
        rules = (EditorRule("ab", "c"),)
        result = solve_task12_editor("abab", rules)
        self.assertEqual(result.answer, "cc")
        namespace: dict[str, object] = {}
        exec(result.code, namespace)
        self.assertEqual(namespace["line"], "cc")

    def test_empty_needle_and_limits_rejected(self) -> None:
        with self.assertRaises(ValueError):
            EditorRule("", "x")
        with self.assertRaises(TimeoutError):
            run_editor("aaaa", (EditorRule("a", "aa"),), max_replacements=3)
        with self.assertRaises(OverflowError):
            run_editor("a", (EditorRule("a", "aa"),), max_length=2)


if __name__ == "__main__":
    unittest.main()
