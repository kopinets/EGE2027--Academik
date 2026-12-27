"""Order #74 regression tests: Windows curses keys, CLI routes and autosave sizing."""
from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import EGE2027
from ege2027 import tui_editor
from ege2027.tui_editor import TUIStateTuring, create_state


class FakeScreen:
    def __init__(self, keys=(), height=60, width=140):
        self.keys = list(keys)
        self.height = height
        self.width = width
        self.calls = []
        self.refreshes = 0

    def keypad(self, enabled):
        pass

    def timeout(self, milliseconds):
        pass

    def getmaxyx(self):
        return self.height, self.width

    def erase(self):
        pass

    def addnstr(self, row, column, value, width, attr=0):
        self.calls.append((row, column, str(value), width, attr))

    def refresh(self):
        self.refreshes += 1

    def get_wch(self):
        return self.keys.pop(0)


class FakeCurses:
    error = RuntimeError
    KEY_UP = 259
    KEY_DOWN = 258
    KEY_LEFT = 260
    KEY_RIGHT = 261
    KEY_BACKSPACE = 263
    KEY_ENTER = 343
    KEY_ESC = 27
    KEY_F9 = 271
    A_BOLD = 1
    A_NORMAL = 0
    A_DIM = 2
    A_REVERSE = 4

    def __init__(self, screen):
        self.screen = screen

    def wrapper(self, callback):
        return callback(self.screen)

    def curs_set(self, value):
        pass

    def has_colors(self):
        return False

    def start_color(self):
        pass

    def init_pair(self, *args):
        pass

    def color_pair(self, value):
        return value


class Order74Task1KeyTests(unittest.TestCase):
    def _run(self, state, keys, **kwargs):
        screen = FakeScreen(keys)
        fake_curses = FakeCurses(screen)
        with patch("ege2027.tui_editor.curses", fake_curses):
            result = tui_editor.run_tui(
                1, state.size, initial_state=state, **kwargs
            )
        return result, screen

    def test_enter_opens_edit_mode_for_all_windows_codes_and_locks_diagonal(self):
        for enter_code in (FakeCurses.KEY_ENTER, 10, 13):
            with self.subTest(enter_code=enter_code), tempfile.TemporaryDirectory() as directory:
                state = create_state(3)
                state.cursor_pos = (0, 1)
                state.autosave_path = str(Path(directory) / "autosave.json")
                self._run(state, [enter_code, "5", 13, "q"])
                self.assertEqual(state.matrix[0][1], "5")
                self.assertEqual(state.matrix[1][0], "5")
                self.assertFalse(state.edit_mode)

        with tempfile.TemporaryDirectory() as directory:
            diagonal = create_state(3)
            diagonal.cursor_pos = (0, 0)
            diagonal.autosave_path = str(Path(directory) / "autosave.json")
            self._run(diagonal, [13, "q"])
            self.assertFalse(diagonal.edit_mode)
            self.assertIn("Диагональ нельзя редактировать", diagonal.error)

    def test_crlf_commit_and_escape_cancel_task1_edit(self):
        with tempfile.TemporaryDirectory() as directory:
            state = create_state(3)
            state.cursor_pos = (0, 1)
            state.autosave_path = str(Path(directory) / "autosave.json")
            self._run(state, [13, "5", 13, 13, "9", 27, "q"])
            self.assertEqual(state.matrix[0][1], "5")
            self.assertEqual(state.matrix[1][0], "5")
            self.assertFalse(state.edit_mode)
            self.assertIn("отмен", state.message.casefold())

    def test_backspace_codes_and_matrix_symbols_and_question_letters(self):
        state = create_state(3)
        state.cursor_pos = (0, 1)
        state.edit_mode = True
        state.edit_buffer = "12"
        screen = FakeScreen()
        with patch("ege2027.tui_editor.curses", FakeCurses(screen)):
            self.assertTrue(tui_editor.process_edit_key(state, 8))
        self.assertEqual(state.edit_buffer, "1")
        with patch("ege2027.tui_editor.curses", FakeCurses(screen)):
            self.assertTrue(tui_editor.process_edit_key(state, 127))
        self.assertEqual(state.edit_buffer, "")
        state.edit_buffer = "12"
        with patch("ege2027.tui_editor.curses", FakeCurses(screen)):
            self.assertTrue(tui_editor.process_edit_key(state, FakeCurses.KEY_BACKSPACE))
        self.assertEqual(state.edit_buffer, "1")

        state.edit_mode = False
        state.edit_buffer = ""
        self.assertTrue(tui_editor.begin_edit(state))
        for character in ".5":
            self.assertTrue(tui_editor.apply_edit_character(state, character))
        self.assertTrue(tui_editor.commit_edit(state))
        self.assertEqual(state.matrix[0][1], "0.5")
        self.assertEqual(state.matrix[1][0], "0.5")

        state.cursor_pos = (1, 2)
        self.assertTrue(tui_editor.begin_edit(state))
        self.assertTrue(tui_editor.apply_edit_character(state, "*"))
        self.assertTrue(tui_editor.commit_edit(state))
        self.assertEqual(state.matrix[1][2], "-")

        state.focus_area = "question"
        state.cursor_pos = (0, 0)
        self.assertTrue(tui_editor.begin_edit(state))
        for character in "Найдите A-B":
            self.assertTrue(tui_editor.apply_edit_character(state, character))
        self.assertTrue(tui_editor.commit_edit(state))
        self.assertEqual(state.question, "Найдите A-B")


class Order74TuringKeyTests(unittest.TestCase):
    def test_turing_editor_normalizes_enter_escape_and_backspace(self):
        for enter_code in (FakeCurses.KEY_ENTER, 10, 13):
            state = TUIStateTuring()
            state.begin_edit()
            state.edit_buffer = "1,L,q1"
            state.handle_key(enter_code)
            self.assertEqual(state.transitions[("q0", "λ")], ("1", "L", "q1"))
            self.assertFalse(state.edit_mode)

        state = TUIStateTuring()
        state.begin_edit()
        state.edit_buffer = "partial"
        state.handle_key(FakeCurses.KEY_ESC)
        self.assertFalse(state.edit_mode)
        self.assertEqual(state.edit_buffer, "")

        state.begin_edit()
        state.edit_buffer = "12"
        state.handle_key(FakeCurses.KEY_BACKSPACE)
        self.assertEqual(state.edit_buffer, "1")
        self.assertEqual(tui_editor._turing_key_name(FakeCurses.KEY_LEFT), "LEFT")


class Order74CliTests(unittest.TestCase):
    def test_tui_cli_routes_tasks_1_and_12_and_rejects_task_2(self):
        with patch.object(sys, "argv", ["EGE2027.py", "tui", "--task", "12", "--size", "13"]):
            with patch("ege2027.tui_editor.run_tui_turing") as turing:
                self.assertEqual(EGE2027.main(), 0)
                turing.assert_called_once_with(load_file=None, save_file=None)

        with patch.object(sys, "argv", ["EGE2027.py", "tui", "--task", "1", "--size", "7"]):
            with patch("ege2027.tui_editor.run_tui", return_value=0) as graph_tui:
                self.assertEqual(EGE2027.main(), 0)
                graph_tui.assert_called_once_with(
                    task_number=1, size=7, load_file=None, save_file=None,
                    size_explicit=True,
                )

        stderr = io.StringIO()
        with redirect_stderr(stderr), patch.object(
            sys, "argv", ["EGE2027.py", "tui", "--task", "2"]
        ):
            with self.assertRaises(SystemExit) as raised:
                EGE2027.main()
        self.assertEqual(raised.exception.code, 2)
        self.assertIn("invalid choice", stderr.getvalue())

    def test_tui_help_shows_both_direct_launch_examples(self):
        stdout = io.StringIO()
        with redirect_stdout(stdout), patch.object(
            sys, "argv", ["EGE2027.py", "tui", "--help"]
        ):
            with self.assertRaises(SystemExit) as raised:
                EGE2027.main()
        self.assertEqual(raised.exception.code, 0)
        help_text = stdout.getvalue()
        self.assertIn("tui --task 1 --size 7", help_text)
        self.assertIn("tui --task 12", help_text)


class Order74AutosaveTests(unittest.TestCase):
    def test_explicit_size_overrides_different_autosave_and_implicit_size_restores_it(self):
        with tempfile.TemporaryDirectory() as directory:
            autosave_path = Path(directory) / ".tui_autosave.json"
            saved = create_state(3)
            saved.question = "autosave-three"
            tui_editor.save_autosave_json(saved, autosave_path)

            explicit = create_state(7)
            explicit.autosave_path = str(autosave_path)
            _, explicit_screen = Order74Task1KeyTests()._run(
                explicit, ["q"], size_explicit=True
            )
            self.assertEqual(explicit.size, 7)
            self.assertIn(
                "автосейв переопределён параметром --size 7",
                explicit.message.casefold(),
            )
            self.assertTrue(any("П7" in call[2] for call in explicit_screen.calls))

            implicit = create_state(7)
            implicit.autosave_path = str(autosave_path)
            _, implicit_screen = Order74Task1KeyTests()._run(
                implicit, ["y", "q"], size_explicit=False
            )
            self.assertFalse(any("П7" in call[2] for call in implicit_screen.calls))
            self.assertTrue(any("Автосохранение восстановлено" in call[2] for call in implicit_screen.calls))


if __name__ == "__main__":
    unittest.main()
