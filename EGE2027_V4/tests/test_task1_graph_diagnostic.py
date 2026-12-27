"""Регрессионные тесты графовой диагностики №1 для IN2610201."""
import unittest

from ege2027.tui_editor import load_task1_fixture_state, render_screen_lines, solve_current_state


class Task1FixtureDiagnosticTests(unittest.TestCase):
    def test_in2610201_fixture_is_loaded_and_reports_diagnostic_degrees(self):
        state = load_task1_fixture_state()
        result = solve_current_state(state)

        self.assertIsNotNone(result)
        self.assertEqual(str(result.status).lower(), "diagnostic")
        self.assertEqual(result.parameters["table_degree_sequence"], [2, 2, 3, 3, 3, 3, 6])
        self.assertEqual(result.parameters["scheme_degree_sequence"], [3, 3, 3, 3, 3, 3, 6])
        self.assertEqual(result.parameters["table_edge_count"], 11)
        self.assertEqual(result.parameters["scheme_edge_count"], 12)
        screen = "\n".join(render_screen_lines(state))
        self.assertIn("СТЕПЕНИ ТАБЛИЦЫ", screen)
        self.assertIn("[2, 2, 3, 3, 3, 3, 6]", screen)
        self.assertIn("[3, 3, 3, 3, 3, 3, 6]", screen)

    def test_adding_edge_2_6_recomputes_full_graph_mapping(self):
        state = load_task1_fixture_state()
        state.matrix[1][5] = "1"
        state.matrix[5][1] = "1"
        result = solve_current_state(state)
        self.assertIn(str(result.status).lower(), {"ambiguous", "solved"})
        degrees = sorted(sum(value == "1" for value in row) for row in state.matrix)
        self.assertEqual(degrees, [3, 3, 3, 3, 3, 3, 6])
        self.assertTrue(result.parameters.get("candidate_pairs") or result.answer is not None)


if __name__ == "__main__":
    unittest.main()