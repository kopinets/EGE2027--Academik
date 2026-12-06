"""UI layer regression tests; execution remains pending-T3."""
import io
import unittest

from ege2027.engine import render_solution
from ege2027.model import Solution
from ege2027.normalize import normalize_text
from ege2027.ui import (
    highlight_code, render_catalog_rich, render_plain, render_rich,
    should_render_rich, wrap_text,
)


class TTY:
    def isatty(self):
        return True


class PlainContractTests(unittest.TestCase):
    def test_plain_result_snapshot_is_legacy_byte_contract(self):
        result = Solution(3, "sample", "parse", "needs_input",
                          missing=["Путь к файлу"], confidence=50)
        expected = (
            "\n=== РЕЗУЛЬТАТ EGE2027 ===\n"
            "Номер задания: 3\n"
            "Семейство: sample; операция: parse\n"
            "Статус: needs_input\n"
            "Оценка полноты разбора: 50% (эвристическая оценка, не вероятность правильного ответа)\n"
            "\nНе хватает данных:\n- Путь к файлу"
        )
        self.assertEqual(render_plain(result), expected)
        self.assertEqual(render_plain(result), render_solution(result))

    def test_redirect_auto_and_no_color_choose_plain(self):
        self.assertFalse(should_render_rich(io.StringIO(), "auto"))
        self.assertFalse(should_render_rich(TTY(), "auto", environ={"NO_COLOR": ""}))
        self.assertFalse(should_render_rich(TTY(), "never"))
        self.assertFalse(should_render_rich(TTY(), "auto", plain=True))

    def test_ascii_and_width_wrapping(self):
        result = Solution(16, "recurrence", "iterate", "solved", 37861, confidence=100)
        rendered = render_rich(result, ascii_mode=True, width=60, force_color=False)
        self.assertNotIn("┌", rendered)
        self.assertIn("EGE2027 V4", rendered)
        self.assertEqual(wrap_text("abcdefghijk", 5), ["abcde", "fghij", "k"])

    def test_force_color_and_plain_highlighting_are_separate(self):
        source = "def f(n): return 12"
        self.assertEqual(highlight_code(source, force_color=False), source)
        self.assertIn("\x1b[", highlight_code(source, force_color=True))
        rendered = render_rich(Solution(1, "graph", "map", "solved", 3),
                               force_color=True, width=70)
        self.assertIn("\x1b[", rendered)

    def test_catalog_rich_has_status_and_t3_column(self):
        rendered = render_catalog_rich(exam="approved2027", width=100, force_color=True)
        self.assertIn("Тесты", rendered)
        self.assertIn("T3 pending", rendered)
        self.assertIn("T3 CASE OK", rendered)
        self.assertIn("SUPPORTED", rendered)


class NormalizationMojibakeTests(unittest.TestCase):
    def test_mojibake_and_underscore_between_digits_are_repaired(self):
        parsed = normalize_text("2 Г— 3 в‰¤ 8 в‰Ґ 1 7_5 в€’ 2")
        self.assertIn("2 * 3 <= 8 >= 1 7-5 - 2", parsed.text)


if __name__ == "__main__":
    unittest.main()
