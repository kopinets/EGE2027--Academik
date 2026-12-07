"""UI layer regression tests; execution remains pending-T3."""
import io
import os
import re
import unittest
from unittest.mock import patch

from ege2027.engine import render_solution
from ege2027.model import Solution
from ege2027.normalize import normalize_text
from ege2027.ui import (
    ColorTheme, CodeHighlighter, PanelBuilder, ProgressBar, Sparkline,
    TableRenderer, TerminalWidth, build_frame, highlight_code, menu_width_changed,
    render_catalog_rich, render_menu, render_plain, render_rich,
    render_runtime_sparkline, render_selftest_progress, should_render_rich, wrap_text,
    _STATUS_ROLE,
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
        self.assertIn("PENDING", rendered)
        self.assertIn("T3 OK", rendered)
        self.assertIn("SUPPORTED", rendered)




def _visible_lines(rendered):
    return [
        re.sub(r"\x1b\[[0-9;]*m", "", line)
        for line in rendered.splitlines()
    ]


class ResponsiveLayoutTests(unittest.TestCase):
    def test_menu_card_and_catalog_fit_supported_widths(self):
        result = Solution(
            16, "рекуррентные функции", "iterate", "solved", 37861,
            parameters={"exam": "ЕГЭ-2027"},
            steps=[
                "G(37808) = G(20) + 12596 = 12618",
                "F(37811) = 3 × 12618 + 7 = 37861",
            ],
            formulas=["F(n) = 3 × G(n - 3) + 7"],
            code="def f(n):\n    return 3 * n + 7",
            checks=["Результат проверен на контрольных значениях"],
            warnings=["Проверьте исходные данные перед применением"],
            confidence=96,
            code_verified=True,
        )
        for requested_width in (64, 80, 100, 120, 140, 200):
            expected_width = min(requested_width, 140)
            screens = (
                render_menu(width=requested_width, force_color=True),
                render_rich(result, width=requested_width, force_color=True),
                render_catalog_rich("approved2027", width=requested_width, force_color=True),
            )
            for screen in screens:
                lines = _visible_lines(screen)
                self.assertTrue(lines)
                self.assertTrue(all(len(line) == expected_width for line in lines))
                self.assertTrue(lines[0].startswith("┌") and lines[0].endswith("┐"))
                self.assertTrue(lines[-1].startswith("└") and lines[-1].endswith("┘"))
                self.assertTrue(all(
                    line.startswith("│") and line.endswith("│")
                    for line in lines[1:-1]
                ))
                self.assertEqual(len(lines[1][2:-2]), expected_width - 4)

    def test_terminal_width_is_clamped_to_64_140(self):
        from ege2027.ui import terminal_width
        self.assertEqual(terminal_width(40), 64)
        self.assertEqual(terminal_width(64), 64)
        self.assertEqual(terminal_width(140), 140)
        self.assertEqual(terminal_width(200), 140)

    def test_status_bar_and_panel_table_structure(self):
        result = Solution(
            16, "рекуррентные функции", "iterate", "solved", 37861,
            steps=["Первый шаг", "Второй шаг"], confidence=96,
        )
        menu = _visible_lines(render_menu(width=80))
        card = _visible_lines(render_rich(result, width=80))
        catalog = _visible_lines(render_catalog_rich("approved2027", width=80))

        status_lines = (menu[1][2:-2], card[1][2:-2], catalog[1][2:-2])
        for status_line in status_lines:
            self.assertIn("EGE2027 V4", status_line)
            self.assertIn("4.0.0-dev", status_line)
            self.assertIn("карта: ЕГЭ-2027", status_line)
            self.assertIn("offline", status_line)
            self.assertIn("Python ", status_line)
        self.assertIn("╔", "\n".join(card))
        self.assertIn("ОТВЕТ", "\n".join(card))
        self.assertIn("├─ Ход решения", "\n".join(card))
        header_index = next(i for i, line in enumerate(catalog) if "Семейство" in line)
        self.assertIn("Статус", catalog[header_index])
        self.assertIn("Тесты", catalog[header_index])
        self.assertEqual(catalog[header_index + 2][2:5], "  1")

    def test_ascii_status_bar_and_dividers_use_ascii_separators(self):
        result = Solution(1, "graph", "map", "solved", 3, confidence=100)
        screens = (
            render_menu(width=64, ascii_mode=True),
            render_rich(result, width=64, ascii_mode=True),
            render_catalog_rich(width=64, ascii_mode=True),
        )
        for screen in screens:
            status_line = screen.splitlines()[1]
            self.assertIn(" | ", status_line)
            self.assertNotIn("·", status_line)
            self.assertNotIn("├", screen)
            self.assertNotIn("┌", screen)
            self.assertIn("+", screen)

    def test_elapsed_runtime_confidence_and_semantic_color_roles(self):
        result = Solution(16, "recurrence", "iterate", "solved", 37861, confidence=96)
        rendered = render_rich(
            result, width=64, force_color=True,
            elapsed_seconds=0.123, interactive=True,
        )
        self.assertIn("Время выполнения:", rendered)
        self.assertIn("0.123 с", rendered)
        self.assertIn("Enter — вернуться в меню", rendered)
        self.assertIn("[█████████░] 96%", rendered)
        self.assertEqual(_STATUS_ROLE["solved"], "success")
        self.assertEqual(_STATUS_ROLE["ok"], "success")
        self.assertEqual(_STATUS_ROLE["needs_input"], "warning")
        self.assertEqual(_STATUS_ROLE["partial"], "warning")
        self.assertEqual(_STATUS_ROLE["error"], "error")
        self.assertEqual(_STATUS_ROLE["unsupported"], "error")
        self.assertEqual(_STATUS_ROLE["not_ready"], "error")
        self.assertEqual(_STATUS_ROLE["file_partial"], "warning")

    def test_no_color_and_mono_suppress_ansi_even_when_forced(self):
        result = Solution(1, "graph", "map", "solved", 3, confidence=100)
        with patch.dict(os.environ, {"NO_COLOR": ""}, clear=False):
            no_color = render_rich(result, width=64, force_color=True)
            no_color_menu = render_menu(width=64, force_color=True)
            no_color_catalog = render_catalog_rich(width=64, force_color=True)
        mono = render_rich(result, width=64, force_color=True, theme="mono")
        self.assertNotIn("\x1b[", no_color)
        self.assertNotIn("\x1b[", no_color_menu)
        self.assertNotIn("\x1b[", no_color_catalog)
        self.assertNotIn("\x1b[", mono)

    def test_catalog_footer_distinguishes_interactive_and_cli(self):
        interactive_catalog = render_catalog_rich(width=80, interactive=True)
        cli_catalog = render_catalog_rich(width=80, interactive=False)
        self.assertIn("Enter — назад", interactive_catalog)
        self.assertIn("справка: EGE2027.py --help", cli_catalog)

    def test_command_navigator_switches_to_two_columns_at_100(self):
        compact = "\n".join(_visible_lines(render_menu(width=80)))
        expanded = "\n".join(_visible_lines(render_menu(width=100)))
        self.assertNotIn("│ АНАЛИЗ", compact)
        self.assertIn("АНАЛИЗ", expanded)
        self.assertIn("[10] Каталог заданий", expanded)
        self.assertIn("[1] Решить задачу", expanded)

    def test_answer_spotlight_is_centered_and_separate(self):
        result = Solution(13, "ipv4", "network", "solved", 37861, confidence=100)
        with patch.dict(os.environ, {}, clear=True):
            rendered = render_rich(result, width=80, force_color=True)
        visible = "\n".join(_visible_lines(rendered))
        self.assertIn("╔", visible)
        self.assertIn("ОТВЕТ", visible)
        self.assertIn(">>> 37861 <<<", visible)
        self.assertIn("\x1b[1;32;7m", rendered)

    def test_tokenize_highlighter_preserves_plain_and_colors_tokens(self):
        source = "def solve():\n    value = 'x'  # note\n    return value"
        self.assertEqual(CodeHighlighter.highlight(source, force_color=False), source)
        with patch.dict(os.environ, {}, clear=True):
            highlighted = CodeHighlighter.highlight(source, force_color=True)
        self.assertIn("\x1b[", highlighted)
        self.assertIn("solve", highlighted)
        self.assertIn("'x'", highlighted)
        self.assertIn("# note", highlighted)

    def test_truecolor_theme_and_mono_fallback(self):
        with patch.dict(os.environ, {"COLORTERM": "truecolor"}, clear=True):
            accent = ColorTheme(enabled=True, theme="dark").paint("brand", "header", bold=True)
            plain = ColorTheme(enabled=True, theme="mono").paint("brand", "header", bold=True)
        self.assertIn("\x1b[1;38;2;80;190;255m", accent)
        self.assertEqual(plain, "brand")

    def test_progress_bar_and_runtime_sparkline_use_real_values(self):
        bar = ProgressBar.render(6, 10, width=10)
        self.assertIn("60%", bar)
        sparkline = Sparkline.render(
            [("fast", 0.1), ("slow", 1.2), ("middle", 0.5)]
        )
        self.assertEqual(sparkline[1].split()[0], "slow")
        self.assertIn("1.200s", sparkline[1])
        self.assertEqual(Sparkline.render([], ascii_mode=True), [])
        rendered = render_runtime_sparkline([("task", 0.25)])
        self.assertIn("task", rendered)

    def test_live_selftest_progress_displays_aggregated_counters(self):
        progress = {
            "event": "complete", "completed": 6, "total": 10,
            "counts": {"PASS": 5, "FAIL": 1, "ERROR": 0, "TIMEOUT": 0},
            "name": "test_task13_ipv4",
        }
        rendered = render_selftest_progress(progress, width=100, plain=True)
        self.assertIn("60%", rendered)
        self.assertIn("P:5", rendered)
        self.assertIn("F:1", rendered)
        self.assertIn("LAST: test_task13_ipv4", rendered)

    def test_panel_builder_and_plain_api_are_available(self):
        panel = build_frame(["Answer", "37861"], "TEST", 64)
        self.assertIn("┌", panel)
        self.assertIn("TEST", panel)
        self.assertEqual(PanelBuilder.build_frame(["x"], "T", 64), build_frame(["x"], "T", 64))
        self.assertGreaterEqual(TerminalWidth.get(), 64)
        catalog = TableRenderer.render("approved2027", width=80, plain=True)
        self.assertIn("КАТАЛОГ ЕГЭ", catalog)
        self.assertIn("1. ", catalog)
        self.assertIn("1. Ввести условие", render_menu(plain=True))
        self.assertNotIn("\x1b[", render_menu(plain=True))

    def test_width_change_between_menu_renders_is_detected(self):
        with patch("ege2027.ui.get_terminal_width", side_effect=(80, 140)):
            first = render_menu()
            second = render_menu()
        first_lines = _visible_lines(first)
        second_lines = _visible_lines(second)
        self.assertEqual(len(first_lines[0]), 80)
        self.assertEqual(len(second_lines[0]), 140)
        self.assertEqual(len(first_lines[1][2:-2]), 76)
        self.assertEqual(len(second_lines[1][2:-2]), 136)
        self.assertFalse(menu_width_changed(80, 80))
        self.assertTrue(menu_width_changed(80, 140))
        self.assertFalse(menu_width_changed(None, 140))


class NormalizationMojibakeTests(unittest.TestCase):
    def test_mojibake_and_underscore_between_digits_are_repaired(self):
        parsed = normalize_text("2 Г— 3 в‰¤ 8 в‰Ґ 1 7_5 в€’ 2")
        self.assertIn("2 * 3 <= 8 >= 1 7-5 - 2", parsed.text)


if __name__ == "__main__":
    unittest.main()
