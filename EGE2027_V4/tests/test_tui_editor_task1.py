"""Базовые тесты TUI редактора задания №1."""
import unittest

from ege2027.tui_editor import TUIState, create_state, render_matrix_lines, render_screen_lines
from ege2027.engine import run_tui


TASK1_SAMPLE_MATRIX = [
    ["-", "68", "9", "32", "-", "-"],
    ["68", "-", "-", "-", "-", "-"],
    ["9", "-", "-", "47", "4", "-"],
    ["32", "-", "47", "-", "-", "-"],
    ["-", "-", "4", "-", "-", "32"],
    ["-", "-", "-", "-", "32", "-"],
]
TASK1_SAMPLE_DEGREES = ["3", "1", "3", "2", "2", "1"]
TASK1_SAMPLE_QUESTION = "Найдите сумму длин дорог A-B и D-F"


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

    def test_edit_matrix_value_updates_both_directions(self):
        from ege2027.tui_editor import begin_edit, apply_edit_character, commit_edit
        state = create_state(4)
        state.cursor_pos = (0, 1)
        self.assertTrue(begin_edit(state))
        apply_edit_character(state, "1")
        apply_edit_character(state, "3")
        self.assertTrue(commit_edit(state))
        self.assertEqual(state.matrix[0][1], "13")
        self.assertEqual(state.matrix[1][0], "13")

    def test_editing_reverse_cell_updates_original_direction(self):
        from ege2027.tui_editor import begin_edit, apply_edit_character, commit_edit
        state = create_state(4)
        state.cursor_pos = (1, 0)
        begin_edit(state)
        apply_edit_character(state, "8")
        commit_edit(state)
        self.assertEqual(state.matrix[0][1], "8")
        self.assertEqual(state.matrix[1][0], "8")

    def test_dash_is_a_symmetric_no_road_marker(self):
        from ege2027.tui_editor import begin_edit, apply_edit_character, commit_edit
        state = create_state(3)
        state.matrix[0][1] = "12"
        state.matrix[1][0] = "12"
        state.cursor_pos = (0, 1)
        begin_edit(state)
        apply_edit_character(state, "BACKSPACE")
        apply_edit_character(state, "BACKSPACE")
        apply_edit_character(state, "-")
        self.assertTrue(commit_edit(state))
        self.assertEqual(state.matrix[0][1], "-")
        self.assertEqual(state.matrix[1][0], "-")

    def test_diagonal_cannot_enter_edit_mode(self):
        from ege2027.tui_editor import begin_edit
        state = create_state()
        self.assertFalse(begin_edit(state))
        self.assertFalse(state.edit_mode)
        self.assertIn("Диагональ", state.error)

    def test_letters_are_rejected_in_matrix_and_degree_fields(self):
        from ege2027.tui_editor import begin_edit, apply_edit_character, switch_focus
        state = create_state()
        state.cursor_pos = (0, 1)
        begin_edit(state)
        self.assertFalse(apply_edit_character(state, "A"))
        self.assertIn("Только цифры", state.error)
        state.edit_mode = False
        switch_focus(state)
        begin_edit(state)
        self.assertFalse(apply_edit_character(state, "x"))
        self.assertIn("только цифры", state.error)

    def test_values_above_999_are_rejected(self):
        from ege2027.tui_editor import begin_edit, apply_edit_character
        state = create_state(3)
        state.cursor_pos = (0, 1)
        begin_edit(state)
        for digit in "999":
            self.assertTrue(apply_edit_character(state, digit))
        self.assertFalse(apply_edit_character(state, "1"))
        self.assertIn("Слишком большое", state.error)

    def test_negative_length_is_rejected(self):
        from ege2027.tui_editor import begin_edit, apply_edit_character
        state = create_state(3)
        state.cursor_pos = (0, 1)
        begin_edit(state)
        apply_edit_character(state, "-")
        self.assertFalse(apply_edit_character(state, "1"))
        self.assertIn("отрицательной", state.error)

    def test_zero_weight_is_allowed_with_warning(self):
        from ege2027.tui_editor import begin_edit, apply_edit_character, commit_edit
        state = create_state(3)
        state.cursor_pos = (0, 1)
        begin_edit(state)
        apply_edit_character(state, "0")
        self.assertTrue(commit_edit(state))
        self.assertEqual(state.matrix[0][1], "0")
        self.assertIn("0 допустима", state.message)

    def test_degree_value_cannot_exceed_graph_size(self):
        from ege2027.tui_editor import begin_edit, apply_edit_character, commit_edit, switch_focus
        state = create_state(3)
        switch_focus(state)
        begin_edit(state)
        apply_edit_character(state, "3")
        self.assertFalse(commit_edit(state))
        self.assertIn("не может превышать", state.error)
        self.assertTrue(state.edit_mode)

    def test_question_accepts_russian_unicode(self):
        from ege2027.tui_editor import begin_edit, apply_edit_character, commit_edit, switch_focus
        state = create_state()
        switch_focus(state)
        switch_focus(state)
        begin_edit(state)
        for char in "Найдите сумму дорог A-B и C-D":
            self.assertTrue(apply_edit_character(state, char))
        self.assertTrue(commit_edit(state))
        self.assertEqual(state.question, "Найдите сумму дорог A-B и C-D")

    def test_cancel_edit_keeps_original_value(self):
        from ege2027.tui_editor import begin_edit, apply_edit_character, process_edit_key
        state = create_state(3)
        state.cursor_pos = (0, 1)
        begin_edit(state)
        apply_edit_character(state, "9")
        process_edit_key(state, "\x1b")
        self.assertFalse(state.edit_mode)
        self.assertIsNone(state.matrix[0][1])

    def test_validation_reports_empty_fields(self):
        from ege2027.tui_editor import validate_state
        errors = validate_state(create_state(3))
        self.assertTrue(any("Не заполнена ячейка" in item for item in errors))
        self.assertTrue(any("Не заполнена степень" in item for item in errors))
        self.assertTrue(any("Вопрос не заполнен" in item for item in errors))

    def test_validation_rejects_odd_degree_sum(self):
        from ege2027.tui_editor import validate_state
        state = create_state(3)
        state.matrix = [["-", "1", "1"], ["1", "-", "1"], ["1", "1", "-"]]
        state.degrees = ["1", "1", "1"]
        state.question = "Найдите длину дороги A-B"
        errors = validate_state(state)
        self.assertTrue(any("чётной" in item for item in errors))

    def test_validation_accepts_even_degree_sum_when_inputs_complete(self):
        from ege2027.tui_editor import validate_state
        state = create_state(3)
        state.matrix = [["-", "1", "-"], ["1", "-", "2"], ["-", "2", "-"]]
        state.degrees = ["1", "2", "1"]
        state.question = "Найдите длину дороги A-B"
        self.assertEqual(validate_state(state), [])

    def test_solver_finds_unique_degree_constrained_mapping(self):
        from ege2027.solvers_v4_tasks import solve_task1_graph, verify_task1_uniqueness
        result = solve_task1_graph(TASK1_SAMPLE_MATRIX, TASK1_SAMPLE_DEGREES, TASK1_SAMPLE_QUESTION)
        self.assertEqual(str(result.status), "solved")
        self.assertEqual(result.answer, "100")
        self.assertEqual(tuple(result.parameters["mapping_indices"]), (0, 1, 2, 4, 3, 5))
        self.assertTrue(verify_task1_uniqueness(
            TASK1_SAMPLE_MATRIX, TASK1_SAMPLE_DEGREES, TASK1_SAMPLE_QUESTION,
            result.parameters["mapping_indices"], result.answer,
        ))

    def test_solver_reports_ambiguous_mappings(self):
        from ege2027.solvers_v4_tasks import solve_task1_graph
        result = solve_task1_graph(
            TASK1_SAMPLE_MATRIX, TASK1_SAMPLE_DEGREES, "Найдите длину дороги A-B"
        )
        self.assertEqual(str(result.status), "ambiguous")
        self.assertIsNone(result.answer)
        self.assertGreaterEqual(len(result.parameters["candidate_mappings"]), 2)
        self.assertTrue(result.parameters["indistinguishable_pairs"])

    def test_solver_reports_degree_contradiction(self):
        from ege2027.solvers_v4_tasks import solve_task1_graph
        result = solve_task1_graph(TASK1_SAMPLE_MATRIX, ["0"] * 6, TASK1_SAMPLE_QUESTION)
        self.assertEqual(str(result.status), "contradiction")
        self.assertTrue(result.warnings)

    def test_solver_rejects_asymmetric_distance_matrix(self):
        from ege2027.solvers_v4_tasks import solve_task1_graph
        matrix = [row[:] for row in TASK1_SAMPLE_MATRIX]
        matrix[0][1] = "67"
        result = solve_task1_graph(matrix, TASK1_SAMPLE_DEGREES, TASK1_SAMPLE_QUESTION)
        self.assertEqual(str(result.status), "needs_input")
        self.assertTrue(any("несимметрична" in item for item in result.warnings))

    def test_question_parser_supports_five_action_phrasings(self):
        from ege2027.solvers_v4_tasks import parse_task1_question
        phrases = ("Найти", "Найдите", "Определите", "Вычислите", "Укажите")
        for phrase in phrases:
            with self.subTest(phrase=phrase):
                self.assertEqual(
                    parse_task1_question(f"{phrase} длину дороги A-B", 6),
                    (("A", "B"),),
                )

    def test_question_parser_rejects_missing_action_or_missing_edge(self):
        from ege2027.solvers_v4_tasks import parse_task1_question
        with self.assertRaises(ValueError):
            parse_task1_question("Сумма длин дорог A-B и D-F", 6)
        with self.assertRaises(ValueError):
            parse_task1_question("Найдите длину дороги", 6)

    def test_independent_verifier_rejects_non_unique_mapping(self):
        from ege2027.solvers_v4_tasks import verify_task1_uniqueness
        self.assertFalse(verify_task1_uniqueness(
            TASK1_SAMPLE_MATRIX, TASK1_SAMPLE_DEGREES,
            "Найдите длину дороги A-B", (0, 1, 2, 3, 4, 5), "68",
        ))

    def test_tui_runs_solver_directly_and_displays_unique_answer(self):
        from ege2027.tui_editor import solve_current_state
        state = create_state(6)
        state.matrix = [row[:] for row in TASK1_SAMPLE_MATRIX]
        state.degrees = TASK1_SAMPLE_DEGREES[:]
        state.question = TASK1_SAMPLE_QUESTION
        result = solve_current_state(state)
        self.assertEqual(str(result.status), "solved")
        self.assertIn("SOLVED", state.message)
        self.assertIn("100", state.message)

    def test_tui_displays_ambiguous_and_contradiction_details(self):
        from ege2027.tui_editor import solve_current_state
        ambiguous = create_state(6)
        ambiguous.matrix = [row[:] for row in TASK1_SAMPLE_MATRIX]
        ambiguous.degrees = TASK1_SAMPLE_DEGREES[:]
        ambiguous.question = "Найдите длину дороги A-B"
        result = solve_current_state(ambiguous)
        self.assertEqual(str(result.status), "ambiguous")
        self.assertIn("AMBIGUOUS", ambiguous.error)
        self.assertIn("П", ambiguous.error)

        contradiction = create_state(6)
        contradiction.matrix = [row[:] for row in TASK1_SAMPLE_MATRIX]
        contradiction.degrees = ["0"] * 6
        contradiction.question = TASK1_SAMPLE_QUESTION
        result = solve_current_state(contradiction)
        self.assertEqual(str(result.status), "contradiction")
        self.assertIn("CONTRADICTION", contradiction.error)

    def test_tui_validation_blocks_solver_on_incomplete_data(self):
        from ege2027.tui_editor import solve_current_state
        state = create_state()
        result = solve_current_state(state)
        self.assertIsNone(result)
        self.assertIn("Не заполнена ячейка", state.error)


if __name__ == "__main__":
    unittest.main()
