"""Базовые тесты TUI редактора задания №1."""
import unittest

from ege2027.tui_editor import TUIState, create_state, render_matrix_lines, render_screen_lines
from ege2027.engine import run_tui


class Task1TUIStateTests(unittest.TestCase):
    def test_default_state_is_seven_by_seven(self):
        state = create_state()
        self.assertEqual(state.size, 7)
        self.assertEqual(state.focus_area, "matrix")
        self.assertEqual(state.matrix[0][0], "-")
        self.assertIsNone(state.matrix[0][1])
        self.assertEqual(len(state.degrees), 7)

    def test_custom_size_is_square_and_diagonal_is_locked(self):
        state = create_state(5)
        self.assertEqual(len(state.matrix), 5)
        self.assertTrue(all(len(row) == 5 for row in state.matrix))
        self.assertTrue(all(state.matrix[i][i] == "-" for i in range(5)))

    def test_invalid_size_is_rejected(self):
        for size in (0, 1, 13):
            with self.subTest(size=size):
                with self.assertRaises(ValueError):
                    create_state(size)

    def test_matrix_rows_have_fixed_width(self):
        state = create_state(7)
        lines = render_matrix_lines(state)
        widths = {len(line) for line in lines}
        self.assertEqual(len(widths), 1)
        self.assertEqual(len(lines), 3 + 2 * state.size)

    def test_matrix_width_does_not_change_with_cell_values(self):
        state = create_state(7)
        initial = render_matrix_lines(state)
        state.matrix[0][1] = "999"
        state.matrix[1][0] = "999"
        self.assertEqual([len(line) for line in initial], [len(line) for line in render_matrix_lines(state)])

    def test_screen_contains_matrix_degrees_question_and_navigation(self):
        state = create_state()
        rendered = "\n".join(render_screen_lines(state))
        for marker in ("ЗАДАНИЕ №1", "СТЕПЕНИ ВЕРШИН", "ВОПРОС", "Ctrl+T", "F9"):
            with self.subTest(marker=marker):
                self.assertIn(marker, rendered)

    def test_state_rejects_non_square_matrix(self):
        with self.assertRaises(ValueError):
            TUIState(matrix=[["-", None], [None]], degrees=[None, None])

    def test_state_rejects_degree_count_mismatch(self):
        with self.assertRaises(ValueError):
            TUIState(matrix=[["-", None], [None, "-"]], degrees=[None])

    def test_engine_entry_point_delegates_to_editor(self):
        from unittest.mock import patch
        with patch("ege2027.tui_editor.run_tui", return_value=7) as mocked:
            self.assertEqual(run_tui(1, 7, None, None), 7)
            mocked.assert_called_once_with(task_number=1, size=7, load_file=None, save_file=None)

    def test_ctrl_t_cycles_matrix_degrees_question_and_back(self):
        from ege2027.tui_editor import handle_navigation
        state = create_state()
        self.assertTrue(handle_navigation(state, "\x14"))
        self.assertEqual(state.focus_area, "degrees")
        self.assertTrue(handle_navigation(state, "\t"))
        self.assertEqual(state.focus_area, "question")
        self.assertTrue(handle_navigation(state, 20))
        self.assertEqual(state.focus_area, "matrix")

    def test_matrix_arrow_navigation_is_clamped(self):
        from ege2027.tui_editor import handle_navigation
        state = create_state(4)
        self.assertFalse(handle_navigation(state, "UP"))
        self.assertTrue(handle_navigation(state, "RIGHT"))
        self.assertEqual(state.cursor_pos, (0, 1))
        handle_navigation(state, "DOWN")
        handle_navigation(state, "DOWN")
        handle_navigation(state, "DOWN")
        handle_navigation(state, "DOWN")
        self.assertEqual(state.cursor_pos, (3, 1))
        handle_navigation(state, "LEFT")
        self.assertEqual(state.cursor_pos, (3, 0))

    def test_degree_navigation_uses_single_index(self):
        from ege2027.tui_editor import handle_navigation, switch_focus
        state = create_state(5)
        switch_focus(state)
        self.assertEqual(state.focus_area, "degrees")
        handle_navigation(state, "DOWN")
        handle_navigation(state, "RIGHT")
        self.assertEqual(state.cursor_pos, (2, 0))
        handle_navigation(state, "UP")
        self.assertEqual(state.cursor_pos, (1, 0))

    def test_question_navigation_moves_caret(self):
        from ege2027.tui_editor import handle_navigation, switch_focus
        state = create_state()
        state.question = "найдите A-B"
        switch_focus(state)
        switch_focus(state)
        state.cursor_pos = (0, len(state.question))
        handle_navigation(state, "LEFT")
        self.assertEqual(state.cursor_pos, (0, len(state.question) - 1))
        handle_navigation(state, "RIGHT")
        self.assertEqual(state.cursor_pos, (0, len(state.question)))

    def test_unknown_key_does_not_change_cursor_or_focus(self):
        from ege2027.tui_editor import handle_navigation
        state = create_state()
        before = (state.focus_area, state.cursor_pos)
        self.assertFalse(handle_navigation(state, "x"))
        self.assertEqual((state.focus_area, state.cursor_pos), before)

    def test_navigation_reports_active_area(self):
        from ege2027.tui_editor import handle_navigation
        state = create_state()
        handle_navigation(state, "\t")
        self.assertIn("degrees", state.message)


if __name__ == "__main__":
    unittest.main()
