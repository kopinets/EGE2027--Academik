"""Интерактивный редактор машины Тьюринга: регрессии состояния, клавиш и решателя."""
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

from ege2027.model import SolutionStatus
from ege2027.order63_variant_solvers import solve_order63_task12_minimum_input
from ege2027.tui_editor import TUIStateTuring, run_tui_turing

FIXTURE = (
    Path(__file__).resolve().parent / "fixtures" / "variant_IN2610201" / "task12_turing.json"
)


class FakeScreen:
    def __init__(self, keys=(), height=60, width=120):
        self.keys = list(keys)
        self.height = height
        self.width = width
        self.calls = []
        self.erases = 0
        self.refreshes = 0
    def keypad(self, enabled): pass
    def timeout(self, milliseconds): pass
    def getmaxyx(self): return (self.height, self.width)
    def erase(self): self.erases += 1
    def addnstr(self, row, column, value, width, attr=0):
        self.calls.append((row, column, str(value), width, attr))
    def refresh(self): self.refreshes += 1
    def get_wch(self): return self.keys.pop(0)


class FakeCurses:
    error = RuntimeError
    KEY_UP = 259
    KEY_DOWN = 258
    KEY_LEFT = 260
    KEY_RIGHT = 261
    KEY_F9 = 271
    KEY_ENTER = 343
    KEY_BACKSPACE = 263
    A_BOLD = 1
    A_NORMAL = 0
    A_REVERSE = 2
    COLOR_RED = 1
    COLOR_BLACK = 0
    def __init__(self, screen): self.screen = screen
    def wrapper(self, callback): return callback(self.screen)
    def curs_set(self, value): return None
    def has_colors(self): return False
    def start_color(self): return None
    def init_pair(self, *args): return None
    def color_pair(self, value): return value


class TuringTUIStateTests(unittest.TestCase):
    def setUp(self):
        self.state = TUIStateTuring()
        self.state.load_from_fixture(FIXTURE)

    def _type(self, value):
        for char in value:
            self.state.handle_key(char)
        self.state.handle_key("ENTER")

    def test_fixture_initializes_four_states_and_three_symbols(self):
        self.assertEqual(self.state.states, ["q0", "q1", "q2", "q3"])
        self.assertEqual(self.state.alphabet, ["λ", "0", "1"])
        self.assertEqual(len(self.state.transitions), 12)
        self.assertEqual(self.state.start_state, "q0")
        self.assertEqual(self.state.target_number, 1028)
        self.assertEqual(self.state.transitions[("q0", "λ")], ("λ", "L", "q1"))
        self.assertIsNone(self.state.transitions[("q1", "1")])

    def test_arrow_keys_move_table_cursor(self):
        self.state.handle_key("RIGHT")
        self.state.handle_key("DOWN")
        self.assertEqual(self.state.cursor_pos, (1, 1))
        self.state.handle_key("LEFT")
        self.assertEqual(self.state.cursor_pos, (1, 0))

    def test_ctrl_t_switches_between_table_and_metadata(self):
        self.state.handle_key("\x14")
        self.assertEqual(self.state.focus_area, "meta")
        self.state.handle_key("\x14")
        self.assertEqual(self.state.focus_area, "table")

    def test_valid_transition_is_accepted_and_normalizes_shift(self):
        self.state.cursor_pos = (0, 0)
        self.state.begin_edit()
        self._type("1,l,q1")
        self.assertEqual(self.state.transitions[("q0", "λ")], ("1", "L", "q1"))
        self.assertTrue(self.state.dirty)
        self.assertFalse(self.state.edit_mode)

    def test_invalid_transition_is_rejected_without_mutating_cell(self):
        before = self.state.transitions[("q0", "λ")]
        self.state.cursor_pos = (0, 0)
        self.state.begin_edit()
        self._type("X,Z,q9")
        self.assertEqual(self.state.transitions[("q0", "λ")], before)
        self.assertTrue(self.state.edit_mode)
        self.assertIn("отсутствует в алфавите", self.state.error)

    def test_empty_cell_is_cleared_only_after_confirmation(self):
        prompts = []
        self.state.confirm_cb = lambda prompt: prompts.append(prompt) or True
        self.state.cursor_pos = (0, 0)
        self.state.begin_edit()
        self.state.handle_key("ENTER")
        self.assertIsNone(self.state.transitions[("q0", "λ")])
        self.assertEqual(len(prompts), 1)
        self.assertIn("Переход не определён", prompts[0])

    def test_direction_toggles_with_arrows_in_metadata_focus(self):
        self.state.handle_key("\x14")
        for _ in range(4):
            self.state.handle_key("DOWN")
        self.assertEqual(self.state.cursor_pos, (4, 0))
        self.state.handle_key("RIGHT")
        self.assertEqual(self.state.direction, "forward")
        self.state.handle_key("LEFT")
        self.assertEqual(self.state.direction, "backward")

    def test_f9_on_reference_table_returns_contradiction(self):
        result = self.state.handle_key("F9")
        self.assertEqual(result.status, SolutionStatus.CONTRADICTION)
        self.assertIs(self.state.result, result)
        self.assertEqual(result.parameters["target_decimal"], 1028)
        self.assertEqual(result.parameters["valid_preimage_count"], 0)
        self.assertIn("trace_examples", result.parameters)

    def test_ctrl_s_saves_json_readable_by_the_turing_solver(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "task12_turing.json"
            self.state.save_path = str(path)
            saved = self.state.handle_key("\x13")
            self.assertTrue(saved)
            payload = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(payload["states"], self.state.states)
            self.assertEqual(payload["alphabet"], self.state.alphabet)
            self.assertEqual(payload["transition_table"]["q0"]["λ"], ["λ", "L", "q1"])
            result = solve_order63_task12_minimum_input(payload)
            self.assertEqual(result.status, SolutionStatus.CONTRADICTION)

    def test_render_uses_ten_character_cells_and_does_not_reflow_on_narrow_terminal(self):
        screen = FakeScreen(height=40, width=18)
        lines = self.state.render(screen)
        table_rows = [line for line in lines if line.startswith("|") and any(f"q{index}" in line for index in range(4))]
        self.assertEqual(len(table_rows), 4)
        self.assertTrue(all(len(line) == 45 for line in table_rows))
        rendered_rows = [call for call in screen.calls if 4 <= call[0] <= 7]
        self.assertTrue(rendered_rows)
        self.assertTrue(all(call[1] == 0 and call[3] == 17 for call in rendered_rows))

    def test_run_tui_turing_patches_imported_curses_binding(self):
        screen = FakeScreen(keys=[271, "q"], height=40, width=100)
        fake_curses = FakeCurses(screen)
        with patch("ege2027.tui_editor.curses", fake_curses):
            result = run_tui_turing(load_file=str(FIXTURE))
        self.assertEqual(result.status, SolutionStatus.CONTRADICTION)
        self.assertGreaterEqual(screen.refreshes, 2)


if __name__ == "__main__":
    unittest.main()