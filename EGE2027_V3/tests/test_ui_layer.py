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
    TableRenderer, TerminalWidth, build_frame, clear_screen, get_terminal_width,
    highlight_code, menu_width_changed, prepare_status_bar, render_catalog_rich,
    render_menu, render_menu_rich, render_plain, render_rich,
    render_runtime_sparkline, render_selftest_progress, should_render_rich,
    SCREEN_MODE_CONTENT, SCREEN_MODE_MENU, should_clear_screen,
    wrap_text, wrap_words, write_rich_screen,
    show_screen, _STATUS_ROLE,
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
            expected_width = min(requested_width, 200)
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

    def test_terminal_width_is_clamped_to_64_200(self):
        from ege2027.ui import terminal_width
        self.assertEqual(get_terminal_width(40), 64)
        self.assertEqual(get_terminal_width(64), 64)
        self.assertEqual(get_terminal_width(140), 140)
        self.assertEqual(get_terminal_width(200), 200)
        self.assertEqual(get_terminal_width(240), 200)
        self.assertEqual(terminal_width(40), 64)
        self.assertEqual(terminal_width(200), 200)

    def test_status_bar_and_panel_table_structure(self):
        result = Solution(
            16, "рекуррентные функции", "iterate", "solved", 37861,
            steps=["Первый шаг", "Второй шаг"], confidence=96,
        )
        menu = _visible_lines(render_menu(width=120))
        card = _visible_lines(render_rich(result, width=120))
        catalog = _visible_lines(render_catalog_rich("approved2027", width=120))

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
        compact_lines = _visible_lines(render_menu(width=80))
        compact = "\n".join(compact_lines)
        expanded_lines = _visible_lines(render_menu(width=100))
        expanded = "\n".join(expanded_lines)
        self.assertIn("АНАЛИЗ", compact)
        self.assertFalse(any(
            "СТАРТ" in line and "АНАЛИЗ" in line and " │ " in line
            for line in compact_lines
        ))
        self.assertTrue(any(
            "СТАРТ" in line and "АНАЛИЗ" in line and " │ " in line
            for line in expanded_lines
        ))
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
        with patch("ege2027.ui.get_terminal_width", side_effect=(80, 200)):
            first = render_menu()
            second = render_menu()
        first_lines = _visible_lines(first)
        second_lines = _visible_lines(second)
        self.assertEqual(len(first_lines[0]), 80)
        self.assertEqual(len(second_lines[0]), 200)
        self.assertEqual(len(first_lines[1][2:-2]), 76)
        self.assertEqual(len(second_lines[1][2:-2]), 196)
        self.assertFalse(menu_width_changed(80, 80))
        self.assertTrue(menu_width_changed(80, 200))
        self.assertFalse(menu_width_changed(None, 200))


class AdaptiveLayoutTests(unittest.TestCase):
    def _assert_frame_fits(self, output, width, ascii: bool = False):
        lines = _visible_lines(output)
        self.assertTrue(lines)
        # Exact width remains mandatory in both modes (not merely <= width).
        self.assertTrue(all(len(line) == width for line in lines))
        if ascii:
            top_left, top_right = "+", "+"
            bottom_left, bottom_right = "+", "+"
            vertical = "|"
        else:
            top_left, top_right = "┌", "┐"
            bottom_left, bottom_right = "└", "┘"
            vertical = "│"
        self.assertTrue(lines[0].startswith(top_left) and lines[0].endswith(top_right))
        self.assertTrue(lines[-1].startswith(bottom_left) and lines[-1].endswith(bottom_right))
        self.assertTrue(all(
            line.startswith(vertical) and line.endswith(vertical)
            for line in lines[1:-1]
        ))

    def test_menu_at_width_64(self):
        output = render_menu_rich(64)
        self._assert_frame_fits(output, 64)
        self.assertIn("EGE2027 V4 · offline", output)
        self.assertNotIn("4.0.0-dev", output)

    def test_menu_at_width_80(self):
        output = render_menu_rich(80)
        self._assert_frame_fits(output, 80)
        self.assertIn("4.0.0-dev", output)
        self.assertIn("АНАЛИЗ", output)
        self.assertNotIn("карта: ЕГЭ-2027", output)

    def test_menu_at_width_100_uses_two_columns(self):
        output = render_menu_rich(100)
        self._assert_frame_fits(output, 100)
        lines = _visible_lines(output)
        self.assertTrue(any("СТАРТ" in line and "АНАЛИЗ" in line and " │ " in line
                            for line in lines))

    def test_menu_at_width_120(self):
        output = render_menu_rich(120)
        self._assert_frame_fits(output, 120)
        self.assertIn("карта: ЕГЭ-2027", output)
        self.assertIn("Python ", output)

    def test_menu_at_width_200(self):
        output = render_menu_rich(200)
        self._assert_frame_fits(output, 200)
        self.assertIn("СТАРТ", output)
        self.assertIn("АНАЛИЗ", output)


    def test_ascii_two_column_menu_uses_ascii_separators(self):
        output = render_menu_rich(100, ascii_mode=True)
        self._assert_frame_fits(output, 100, ascii=True)
        self.assertIn(" | ", output)
        self.assertNotIn(" │ ", output)

    def test_catalog_wraps_long_titles_without_overflow(self):
        output = render_catalog_rich("approved2027", width=80)
        self._assert_frame_fits(output, 80)
        lines = _visible_lines(output)
        long_row = next(
            index for index, line in enumerate(lines)
            if line.startswith("│  12 ") and "Исполнение алгоритма" in line
        )
        self.assertIn("Исполнение алгоритма", lines[long_row])
        self.assertTrue(any("подтип" in line for line in lines[long_row + 1:long_row + 4]))

    def test_status_bar_adapts_to_outer_width(self):
        bar_120 = prepare_status_bar(120)
        bar_80 = prepare_status_bar(80)
        bar_60 = prepare_status_bar(60)
        self.assertGreater(len(bar_120), len(bar_80))
        self.assertGreater(len(bar_80), len(bar_60))
        self.assertIn("карта: ЕГЭ-2027", bar_120)
        self.assertIn("Python ", bar_120)
        self.assertNotIn("Python ", bar_80)
        self.assertNotIn("4.0.0-dev", bar_60)

    def test_solution_card_wraps_long_sections(self):
        result = Solution(
            13, "IPv4", "network", "solved", 336,
            steps=["Определяем адрес сети по IP-адресу и маске подсети " * 3],
            formulas=["network = address AND subnet_mask"],
            code="def solve_network(address, subnet_mask):\n    return address & subnet_mask\n"
                 + "    # " + "explanatory_code_token_" * 8,
            checks=["Проверяем каждый октет и подтверждаем сумму результата"],
            confidence=100,
            code_verified=True,
        )
        output = render_rich(result, width=64, interactive=True)
        self._assert_frame_fits(output, 64)
        self.assertIn("Ход решения", output)
        self.assertIn("Формулы", output)
        self.assertIn("Проверка", output)
        self.assertIn("PYTHON-КОД", output)

    def test_selftest_progress_wraps_instead_of_truncating(self):
        progress = {
            "event": "complete", "completed": 100, "total": 100,
            "counts": {"PASS": 100, "FAIL": 0, "ERROR": 0, "TIMEOUT": 0},
            "name": "test_with_a_long_descriptive_identifier_that_must_remain_visible",
        }
        output = render_selftest_progress(progress, width=64, plain=True)
        lines = output.splitlines()
        self.assertTrue(lines)
        self.assertTrue(all(len(line) <= 64 for line in lines))
        self.assertIn("must_remain_visible", output)

    def test_prose_wrap_preserves_word_boundaries(self):
        self.assertEqual(
            wrap_words("Длинное название заданий", 10),
            ["Длинное", "название", "заданий"],
        )


class NormalizationMojibakeTests(unittest.TestCase):
    def test_mojibake_and_underscore_between_digits_are_repaired(self):
        parsed = normalize_text("2 Г— 3 в‰¤ 8 в‰Ґ 1 7_5 в€’ 2")
        self.assertIn("2 * 3 <= 8 >= 1 7-5 - 2", parsed.text)




class TerminalBuffer:
    """Minimal TTY that models clear-screen semantics for UI tests."""

    def __init__(self):
        self.buffer = ""
        self.scrollback = ""
        self.writes = []
        self.pending_scroll_height = None

    def isatty(self):
        return True

    def write(self, value):
        self.writes.append(value)
        scroll_match = re.fullmatch(r"\x1b\[(\d+);1H", value)
        if scroll_match:
            self.pending_scroll_height = int(scroll_match.group(1))
        elif (
            self.pending_scroll_height is not None
            and value == "\n" * self.pending_scroll_height
        ):
            self.scrollback += self.buffer
            self.buffer = ""
            self.pending_scroll_height = None
        elif "\x1b[2J\x1b[H" in value:
            self.buffer = ""
        else:
            self.buffer += value
        return len(value)

    def flush(self):
        return None

    def getvalue(self):
        return self.scrollback + self.buffer


class ScreenClearingTests(unittest.TestCase):
    def test_enable_vt_mode_called_before_clear(self):
        stream = TerminalBuffer()
        events = []
        original_write = stream.write

        def observed_write(value):
            if "\x1b" in value:
                events.append("escape")
            return original_write(value)

        stream.write = observed_write
        with patch("ege2027.ui.should_render_rich", return_value=True), patch(
            "ege2027.ui.enable_vt_mode",
            side_effect=lambda target: events.append("vt") or True,
        ):
            self.assertTrue(write_rich_screen("FRAME", stream, color_mode="always"))
        self.assertLess(events.index("vt"), events.index("escape"))

    def test_clear_screen_emits_full_sequence(self):
        stream = TerminalBuffer()
        with patch("ege2027.ui.should_render_rich", return_value=True), patch(
            "ege2027.ui.enable_vt_mode", return_value=True
        ):
            self.assertTrue(clear_screen(stream, color_mode="always"))
        emitted = "".join(stream.writes)
        self.assertIn("\x1b[2J", emitted)
        self.assertNotIn("\x1b[3J", emitted)
        self.assertIn("\x1b[H", emitted)

    def test_clear_screen_fallback_to_cls(self):
        stream = TerminalBuffer()
        with patch("ege2027.ui.os.name", "nt"), patch(
            "ege2027.ui.should_render_rich", return_value=True
        ), patch("ege2027.ui.enable_vt_mode", return_value=False), patch(
            "ege2027.ui.os.system", return_value=0
        ) as cls, patch.object(
            stream, "write", side_effect=OSError("VT write failed")
        ):
            self.assertTrue(clear_screen(stream, color_mode="always"))
        cls.assert_called_once_with("cls")
        self.assertEqual(stream.writes, [])

    def test_no_accumulation_on_resize(self):
        stream = TerminalBuffer()
        with patch("ege2027.ui.should_render_rich", return_value=True), patch(
            "ege2027.ui.enable_vt_mode", return_value=True
        ):
            first_width = 80
            second_width = 120
            self.assertTrue(write_rich_screen(
                render_menu(width=first_width), stream, color_mode="always"
            ))
            self.assertTrue(menu_width_changed(first_width, second_width))
            self.assertTrue(write_rich_screen(
                render_menu(width=second_width), stream,
                color_mode="always", resize=True,
            ))
        self.assertEqual(stream.buffer.count("Главное меню"), 1)
        self.assertEqual(stream.scrollback, "")
        self.assertTrue(stream.buffer.startswith("┌"))

    def test_plain_and_redirect_no_escape(self):
        plain_stream = TerminalBuffer()
        redirect_stream = io.StringIO()
        no_color_stream = TerminalBuffer()
        self.assertFalse(clear_screen(plain_stream, plain=True))
        self.assertFalse(clear_screen(redirect_stream))
        self.assertFalse(clear_screen(
            no_color_stream, environ={"NO_COLOR": ""}, color_mode="always"
        ))
        self.assertNotIn("\x1b", "".join(plain_stream.writes))
        self.assertNotIn("\x1b", redirect_stream.getvalue())
        self.assertNotIn("\x1b", "".join(no_color_stream.writes))

    def test_main_menu_single_frame(self):
        stream = TerminalBuffer()
        with patch("ege2027.ui.should_render_rich", return_value=True), patch(
            "ege2027.ui.enable_vt_mode", return_value=True
        ):
            self.assertTrue(write_rich_screen(
                render_menu(width=80), stream, color_mode="always"
            ))
        self.assertEqual(stream.getvalue().count("Главное меню"), 1)


    def test_no_clear_on_menu_to_content_transition(self):
        stream = TerminalBuffer()
        with patch("ege2027.ui.should_render_rich", return_value=True), patch(
            "ege2027.ui.enable_vt_mode", return_value=True
        ):
            self.assertTrue(write_rich_screen(
                "MENU", stream, color_mode="always"
            ))
            with patch("ege2027.ui.clear_screen", wraps=clear_screen) as clear:
                action = show_screen(
                    lambda width: "CARD",
                    "Enter...",
                    stream=stream,
                    color_mode="always",
                    width=80,
                    wait=False,
                    current_mode=SCREEN_MODE_MENU,
                )
        self.assertEqual(action, ("ENTER", None))
        self.assertFalse(should_clear_screen(SCREEN_MODE_MENU, SCREEN_MODE_CONTENT))
        clear.assert_not_called()
        self.assertTrue(stream.buffer.endswith("MENU\nCARD\n"))

    def test_clear_on_content_to_menu_transition(self):
        stream = TerminalBuffer()
        with patch("ege2027.ui.should_render_rich", return_value=True), patch(
            "ege2027.ui.enable_vt_mode", return_value=True
        ):
            self.assertTrue(write_rich_screen(
                "CARD", stream, color_mode="always"
            ))
            with patch("ege2027.ui.clear_screen", wraps=clear_screen) as clear:
                self.assertTrue(write_rich_screen(
                    "MENU",
                    stream,
                    color_mode="always",
                    current_mode=SCREEN_MODE_CONTENT,
                    next_mode=SCREEN_MODE_MENU,
                ))
        clear.assert_called_once()
        self.assertTrue(should_clear_screen(SCREEN_MODE_CONTENT, SCREEN_MODE_MENU))
        self.assertEqual(stream.scrollback, "")
        self.assertEqual(stream.buffer, "MENU\n")

    def test_clear_on_resize(self):
        stream = TerminalBuffer()
        widths = []

        def renderer(width):
            widths.append(width)
            return f"CARD-{width}"

        with patch("ege2027.ui.should_render_rich", return_value=True), patch(
            "ege2027.ui.enable_vt_mode", return_value=True
        ), patch(
            "ege2027.ui.wait_for_action_or_resize",
            side_effect=[("RESIZE", 120), ("ENTER", None)],
        ), patch(
            "ege2027.ui.clear_screen", wraps=clear_screen
        ) as clear:
            action = show_screen(
                renderer,
                "Enter...",
                stream=stream,
                color_mode="always",
                width=80,
                current_mode=SCREEN_MODE_MENU,
            )

        self.assertEqual(action, ("ENTER", None))
        self.assertEqual(widths, [80, 120])
        self.assertTrue(should_clear_screen(SCREEN_MODE_CONTENT, SCREEN_MODE_CONTENT, resize=True))
        clear.assert_called_once()
        self.assertEqual(stream.buffer, "CARD-120\n")
        self.assertEqual(stream.scrollback, "")




class SingleScreenTests(unittest.TestCase):
    def test_content_to_menu_single_frame(self):
        stream = TerminalBuffer()
        with patch("ege2027.ui.should_render_rich", return_value=True), patch(
            "ege2027.ui.enable_vt_mode", return_value=True
        ):
            self.assertTrue(write_rich_screen(
                "CARD", stream, color_mode="always",
                current_mode=SCREEN_MODE_MENU,
                next_mode=SCREEN_MODE_CONTENT,
            ))
            with patch("ege2027.ui.clear_screen", wraps=clear_screen) as clear:
                self.assertTrue(write_rich_screen(
                    "MENU", stream, color_mode="always",
                    current_mode=SCREEN_MODE_CONTENT,
                    next_mode=SCREEN_MODE_MENU,
                ))
        clear.assert_called_once()
        self.assertEqual(stream.buffer, "MENU\n")
        self.assertEqual(stream.scrollback, "")

    def test_resize_single_frame(self):
        stream = TerminalBuffer()
        with patch("ege2027.ui.should_render_rich", return_value=True), patch(
            "ege2027.ui.enable_vt_mode", return_value=True
        ):
            self.assertTrue(write_rich_screen(
                "CARD-80", stream, color_mode="always",
                current_mode=SCREEN_MODE_MENU,
                next_mode=SCREEN_MODE_CONTENT,
            ))
            with patch("ege2027.ui.clear_screen", wraps=clear_screen) as clear:
                self.assertTrue(write_rich_screen(
                    "CARD-120", stream, color_mode="always",
                    current_mode=SCREEN_MODE_CONTENT,
                    next_mode=SCREEN_MODE_CONTENT,
                    resize=True,
                ))
        clear.assert_called_once()
        self.assertEqual(stream.buffer, "CARD-120\n")
        self.assertEqual(stream.scrollback, "")

    def test_menu_to_content_keeps_menu_then_card(self):
        stream = TerminalBuffer()
        with patch("ege2027.ui.should_render_rich", return_value=True), patch(
            "ege2027.ui.enable_vt_mode", return_value=True
        ):
            self.assertTrue(write_rich_screen(
                "MENU", stream, color_mode="always"
            ))
            with patch("ege2027.ui.clear_screen", wraps=clear_screen) as clear:
                self.assertTrue(write_rich_screen(
                    "CARD", stream, color_mode="always",
                    current_mode=SCREEN_MODE_MENU,
                    next_mode=SCREEN_MODE_CONTENT,
                ))
        clear.assert_not_called()
        self.assertEqual(stream.buffer, "MENU\nCARD\n")

    def test_no_escapes_in_plain(self):
        stream = TerminalBuffer()
        with patch("ege2027.ui.should_render_rich", return_value=False):
            action = show_screen(
                lambda width: "PLAIN OUTPUT",
                "Enter...",
                stream=stream,
                color_mode="always",
                plain=True,
                width=80,
                wait=False,
            )
        self.assertEqual(action, ("ENTER", None))
        self.assertEqual(stream.buffer, "PLAIN OUTPUT\n")
        self.assertNotIn("\x1b", "".join(stream.writes))


class SolutionCardAdaptiveTests(unittest.TestCase):
    @staticmethod
    def _solution():
        return Solution(
            14, "base_conversion", "convert", "solved", 2029,
            parameters={"exam": "approved2027"},
            steps=["Преобразуем число", "Проверяем результат"],
            formulas=["N = a0 + a1*b + a2*b**2"],
            code="def solve():\n    return 2029\n",
            code_verified=True,
            checks=["Результат сверён"],
            confidence=95,
        )

    def _assert_card_fits(self, width):
        rendered = render_rich(self._solution(), width=width)
        lines = _visible_lines(rendered)
        self.assertTrue(lines)
        self.assertTrue(all(len(line) <= width for line in lines))
        self.assertTrue(all(len(line) == width for line in lines))
        self.assertTrue(lines[0].startswith("┌") and lines[0].endswith("┐"))
        self.assertTrue(lines[-1].startswith("└") and lines[-1].endswith("┘"))

    def test_solution_card_fits_width_64(self):
        self._assert_card_fits(64)

    def test_solution_card_fits_width_80(self):
        self._assert_card_fits(80)

    def test_solution_card_fits_width_100(self):
        self._assert_card_fits(100)

    def test_solution_card_fits_width_120(self):
        self._assert_card_fits(120)

    def test_solution_card_fits_width_200(self):
        self._assert_card_fits(200)

    def test_solution_card_reprint_on_resize(self):
        stream = TerminalBuffer()
        widths = []

        def renderer(width):
            widths.append(width)
            return render_rich(self._solution(), width=width)

        with patch("ege2027.ui.should_render_rich", return_value=True), patch(
            "ege2027.ui.enable_vt_mode", return_value=True
        ), patch(
            "ege2027.ui.wait_for_action_or_resize",
            side_effect=[("RESIZE", 120), ("ENTER", None)],
        ):
            action = show_screen(
                renderer, "\nEnter...", stream=stream,
                color_mode="always", width=80,
            )

        self.assertEqual(action, ("ENTER", None))
        self.assertEqual(widths, [80, 120])
        self.assertEqual(stream.buffer.count("ОТВЕТ"), 1)
        self.assertEqual(stream.scrollback, "")
        self.assertTrue(stream.buffer.startswith("┌"))

    def test_catalog_reprint_on_resize(self):
        stream = TerminalBuffer()
        widths = []

        def renderer(width):
            widths.append(width)
            return render_catalog_rich("approved2027", width=width)

        with patch("ege2027.ui.should_render_rich", return_value=True), patch(
            "ege2027.ui.enable_vt_mode", return_value=True
        ), patch(
            "ege2027.ui.wait_for_action_or_resize",
            side_effect=[("RESIZE", 140), ("ENTER", None)],
        ):
            action = show_screen(
                renderer, "\nEnter...", stream=stream,
                color_mode="always", width=80,
            )

        self.assertEqual(action, ("ENTER", None))
        self.assertEqual(widths, [80, 140])
        self.assertEqual(stream.buffer.count("Каталог ЕГЭ-2027"), 1)
        self.assertEqual(stream.scrollback, "")
        self.assertTrue(stream.buffer.startswith("┌"))

    def test_plain_solution_card_no_escape(self):
        stream = io.StringIO()
        with patch("ege2027.ui.should_render_rich", return_value=False), patch(
            "builtins.input", return_value=""
        ):
            action = show_screen(
                lambda width: render_rich(self._solution(), width=width),
                "Enter...", stream=stream, color_mode="auto", width=80,
            )
        self.assertEqual(action, ("ENTER", None))
        self.assertNotIn("\x1b[2J", stream.getvalue())
        self.assertNotIn("\x1b", stream.getvalue())




if __name__ == "__main__":
    unittest.main()
