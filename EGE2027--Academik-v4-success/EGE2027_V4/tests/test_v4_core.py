"""Регрессии ядра V4: AST allowlist, subprocess и точная арифметика."""
from __future__ import annotations

from fractions import Fraction
import unittest

from ege2027.core import (
    floor_exact,
    safe_fraction_expression,
    safe_integer_expression,
    verify_code,
)


class ExactArithmeticTests(unittest.TestCase):
    def test_fraction_expression_preserves_large_integer_ratio(self) -> None:
        value = safe_fraction_expression("(10**120 + 1) / 3")
        self.assertEqual(value, Fraction(10**120 + 1, 3))
        self.assertIsInstance(value, Fraction)

    def test_floor_is_mathematical_for_negative_fraction(self) -> None:
        self.assertEqual(floor_exact(Fraction(-7, 3)), -3)
        self.assertEqual(floor_exact(Fraction(7, 3)), 2)

    def test_integer_expression_keeps_large_integer_exact(self) -> None:
        result = safe_integer_expression("10**150 + 17")
        self.assertEqual(result, 10**150 + 17)
        self.assertIsInstance(result, int)

    def test_fraction_parser_rejects_float_literal(self) -> None:
        with self.assertRaises(ValueError):
            safe_fraction_expression("1.25")


class GeneratedCodeVerificationTests(unittest.TestCase):
    def test_utf8_source_is_independent_of_windows_code_page(self) -> None:
        ok, message = verify_code("word = 'Ёж'\nprint(word)", "Ёж")
        self.assertTrue(ok, message)

    def test_allowed_fraction_import_executes_in_child_process(self) -> None:
        code = "from fractions import Fraction\nprint(Fraction(21, 6).numerator)"
        ok, message = verify_code(code, "7")
        self.assertTrue(ok, message)

    def test_forbidden_names_are_rejected_before_execution(self) -> None:
        cases = (
            "print(open('secret.txt').read())",
            "exec('print(1)')",
            "print(eval('1 + 1'))",
            "compile('print(1)', '<x>', 'exec')",
            "print(__import__('os'))",
            "input()",
            "print(getattr(1, 'real'))",
            "setattr([], 'x', 1)",
            "print(globals())",
            "print(locals())",
            "print(vars())",
            "print((1).__class__)",
        )
        for code in cases:
            with self.subTest(code=code):
                ok, message = verify_code(code, "unused")
                self.assertFalse(ok)
                self.assertTrue(
                    "Запрещ" in message or "не разреш" in message,
                    message,
                )

    def test_builtin_bytearray_used_by_number_theory_templates(self) -> None:
        code = "data = bytearray(b'abc')\nprint(len(data))"
        ok, message = verify_code(code, "3")
        self.assertTrue(ok, message)

    def test_import_outside_exact_allowlist_is_rejected(self) -> None:
        ok, message = verify_code("import os\nprint(1)", "1")
        self.assertFalse(ok)
        self.assertIn("не разреш", message)

    def test_generated_code_can_raise_on_invalid_control_data(self) -> None:
        code = "raise ValueError('invalid input')"
        ok, message = verify_code(code, "unused")
        self.assertFalse(ok)
        self.assertIn("ValueError", message)

    def test_wrong_output_is_not_verified(self) -> None:
        ok, message = verify_code("print(2)", "3")
        self.assertFalse(ok)
        self.assertIn("не совпал", message)

    def test_timeout_is_reported_without_raising_to_caller(self) -> None:
        ok, message = verify_code(
            "while True:\n    pass",
            "never",
            timeout_seconds=0.5,
        )
        self.assertFalse(ok)
        self.assertIn("лимит времени", message)

    def test_output_limit_is_enforced(self) -> None:
        ok, message = verify_code(
            "print('x' * 1000)",
            "x" * 1000,
            max_output_bytes=100,
        )
        self.assertFalse(ok)
        self.assertTrue(
            "лимит вывода" in message or "завершился с ошибкой" in message,
            message,
        )

    def test_stdout_and_stderr_share_one_output_limit(self) -> None:
        code = (
            "import sys\n"
            "print('x' * 60)\n"
            "sys.stderr.write('y' * 60)"
        )
        ok, message = verify_code(
            code,
            "x" * 60,
            max_output_bytes=100,
        )
        self.assertFalse(ok)
        self.assertIn("лимит вывода", message)

    def test_result_mismatch_does_not_claim_success(self) -> None:
        ok, _ = verify_code("print('correct')", "incorrect")
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
