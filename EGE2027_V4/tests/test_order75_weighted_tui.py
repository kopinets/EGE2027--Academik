"""Order #75 regressions: weighted graph mode, mode hints and menu sizing."""
from __future__ import annotations

import itertools
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import EGE2027
from ege2027 import tui_editor
from ege2027.tui_editor import TUIState, create_state, solve_current_state
from ege2027.weighted_graph import verify_weighted_mapping


class FakeScreen:
    def __init__(self, keys=(), height=80, width=190):
        self.keys = list(keys)
        self.height = height
        self.width = width
        self.calls = []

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
        pass

    def get_wch(self):
        if not self.keys:
            raise RuntimeError("No more mocked keys")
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


class Order75Task1Tests(unittest.TestCase):
    def _run(self, state, keys):
        screen = FakeScreen(keys)
        with patch("ege2027.tui_editor.curses", FakeCurses(screen)):
            code = tui_editor.run_tui(1, state.size, initial_state=state)
        return code, screen

    @staticmethod
    def _enter_value(keys, value):
        keys.append(13)
        keys.extend(value)
        keys.append(13)

    def test_weighted_roundtrip(self):
        # The eight weights are copied from KIM 25208834. One valid mapping is
        # A=1, D=2, B=3, C=4, E=5, F=6: E-A=53 km and B-C=8 km, total 61 km.
        state = create_state(6)
        state.cursor_pos = (0, 1)
        with tempfile.TemporaryDirectory() as directory:
            state.autosave_path = str(Path(directory) / "autosave.json")
            keys = ["\r"]  # Ctrl+M: matching -> weighted.
            self._enter_value(keys, "39")
            keys.extend([FakeCurses.KEY_RIGHT] * 3)
            self._enter_value(keys, "53")
            keys.append(FakeCurses.KEY_RIGHT)
            self._enter_value(keys, "30")
            keys.append(FakeCurses.KEY_DOWN)
            keys.extend([FakeCurses.KEY_LEFT] * 3)
            self._enter_value(keys, "21")
            keys.extend([FakeCurses.KEY_DOWN, FakeCurses.KEY_RIGHT])
            self._enter_value(keys, "8")
            keys.append(FakeCurses.KEY_RIGHT)
            self._enter_value(keys, "3")
            keys.append(FakeCurses.KEY_DOWN)
            self._enter_value(keys, "13")
            keys.append(FakeCurses.KEY_RIGHT)
            self._enter_value(keys, "5")

            topology_edges = "A-D, A-E, A-F, D-B, B-C, B-E, C-E, C-F"
            keys.extend(["\x14", 13])
            keys.extend(topology_edges)
            keys.extend([13, "\x14", 13])
            keys.extend("Какова сумма протяжённостей дорог из E в A и из B в C, запишите целое число")
            keys.extend([13, FakeCurses.KEY_F9, "q"])
            self._run(state, keys)

        result = state.result
        self.assertIsNotNone(result)
        self.assertEqual(str(result.status), "solved")
        self.assertEqual(result.answer, "61")
        self.assertEqual(result.parameters["valid_mapping_count"], 2)
        self.assertTrue(result.code_verified)
        self.assertEqual(state.mode, "weighted")

        # Independent brute force over all 6! bijections. The graph has an
        # automorphism, so there are two mappings; both produce the same sum.
        source_edges = [
            ("A", "D"), ("A", "E"), ("A", "F"), ("D", "B"),
            ("B", "C"), ("B", "E"), ("C", "E"), ("C", "F"),
        ]
        source_labels = []
        for left, right in source_edges:
            for label in (left, right):
                if label not in source_labels:
                    source_labels.append(label)
        source_adj = {frozenset(edge) for edge in source_edges}
        table_edges = {
            (0, 1): 39, (0, 4): 53, (0, 5): 30, (1, 2): 21,
            (2, 3): 8, (2, 4): 3, (3, 4): 13, (3, 5): 5,
        }
        table_adj = {frozenset(edge) for edge in table_edges}

        def table_weight(left, right):
            return table_edges.get(tuple(sorted((left, right))))

        valid_mappings = []
        candidate_sums = set()
        for permutation in itertools.permutations(range(6)):
            mapping = dict(zip(source_labels, permutation))
            preserves_graph = all(
                (frozenset((mapping[left], mapping[right])) in table_adj)
                == (frozenset((left, right)) in source_adj)
                for left, right in itertools.combinations(source_labels, 2)
            )
            if not preserves_graph:
                continue
            valid_mappings.append(mapping)
            candidate_sums.add(
                table_weight(mapping["E"], mapping["A"])
                + table_weight(mapping["B"], mapping["C"])
            )
        self.assertEqual(len(valid_mappings), 2)
        self.assertEqual(candidate_sums, {61})

        first_mapping = valid_mappings[0]
        source_index = {label: index for index, label in enumerate(source_labels)}
        topology = [[0] * 6 for _ in range(6)]
        for left, right in source_edges:
            i, j = source_index[left], source_index[right]
            topology[i][j] = topology[j][i] = 1
        from decimal import Decimal
        distances = [[None] * 6 for _ in range(6)]
        for (i, j), weight in table_edges.items():
            distances[i][j] = distances[j][i] = Decimal(weight)
        mapping_indices = [first_mapping[label] for label in source_labels]
        self.assertTrue(verify_weighted_mapping(
            source_labels, topology, tuple(str(i + 1) for i in range(6)),
            distances, (("E", "A"), ("B", "C")), mapping_indices,
            Decimal("61"),
        ))

    def test_mode_autodetect(self):
        weighted = TUIState(question="Найдите сумму протяжённостей дорог E-A и B-C")
        matching = TUIState(question="Какие номера соответствуют вершинам E и F?")
        self.assertEqual(weighted.mode, "weighted")
        self.assertEqual(matching.mode, "matching")

    def test_star_in_weighted(self):
        weighted = create_state(3)
        weighted.mode = "weighted"
        weighted.cursor_pos = (0, 1)
        self.assertTrue(tui_editor.begin_edit(weighted))
        self.assertFalse(tui_editor.apply_edit_character(weighted, "*"))
        self.assertIn("весовая матрица", weighted.error.casefold())

    def test_number_in_matching(self):
        matching = create_state(3)
        matching.diagnostic_mode = True
        matching.matrix[0][1] = matching.matrix[1][0] = "39"
        matching.question = "Какие номера соответствуют вершинам A и B?"
        self.assertIsNone(solve_current_state(matching))
        self.assertIn("переключите режим Ctrl+M", matching.error)

    def test_f9_matching_with_weights_does_not_raise(self):
        state = create_state(3)
        state.diagnostic_mode = True
        state.matrix[0][1] = state.matrix[1][0] = "39"
        state.question = "Какие номера соответствуют вершинам A и B?"
        with tempfile.TemporaryDirectory() as directory:
            state.autosave_path = str(Path(directory) / "autosave.json")
            self._run(state, [FakeCurses.KEY_F9, "q"])
        self.assertIn("переключите режим Ctrl+M", state.error)

    def test_weighted_solver_exception_becomes_hint(self):
        state = create_state(3)
        state.mode = "weighted"
        state.topology_edges = "A-B, B-C"
        state.question = "Найти сумму дорог A-B и B-C"
        state.matrix[0][1] = state.matrix[1][0] = "5"
        state.matrix[1][2] = state.matrix[2][1] = "7"
        with patch(
            "ege2027.weighted_graph.solve_weighted_graph_from_text",
            side_effect=ValueError("private implementation detail"),
        ):
            self.assertIsNone(solve_current_state(state))
        self.assertIn("Данные не подходят для режима weighted", state.error)
        self.assertIn("Переключите Ctrl+M или исправьте ячейки", state.error)
        self.assertNotIn("private implementation detail", state.error)

    def test_weighted_ambiguity_shows_candidate_sums(self):
        state = create_state(4)
        state.mode = "weighted"
        state.topology_edges = "A-B, B-C, C-D, D-A"
        state.question = "Найти сумму дорог A-B и C-D"
        edges = {(0, 1): "1", (1, 2): "2", (2, 3): "3", (0, 3): "4"}
        for (left, right), weight in edges.items():
            state.matrix[left][right] = state.matrix[right][left] = weight
        with tempfile.TemporaryDirectory() as directory:
            state.autosave_path = str(Path(directory) / "autosave.json")
            result = solve_current_state(state)
        self.assertIsNotNone(result)
        self.assertEqual(str(result.status), "ambiguous")
        self.assertGreaterEqual(len(result.parameters["candidate_sums"]), 2)
        self.assertIn("возможные суммы", state.error.casefold())

    def test_menu_asks_size_and_defaults_invalid_or_blank_to_seven(self):
        for raw, expected_size in (("6", 6), ("", 7), ("abc", 7)):
            with self.subTest(raw=raw):
                prompts = []
                values = iter(("1", "y", raw))

                def fake_input(prompt=""):
                    prompts.append(prompt)
                    return next(values)

                initial_state = TUIState()
                with (
                    patch("builtins.input", side_effect=fake_input),
                    patch.object(EGE2027, "read_multiline", return_value="Условие графа и матрицы"),
                    patch.object(EGE2027, "solve_text", return_value=SimpleNamespace(status="needs_input")),
                    patch.object(EGE2027, "run_tui", return_value=0) as run_tui,
                    patch("ege2027.tui_editor.create_state", return_value=initial_state) as create_state_mock,
                    patch("ege2027.tui_editor.load_task1_fixture_state", return_value=initial_state) as load_fixture_mock,
                    patch("ege2027.tui_editor.detect_task1_mode", return_value="matching"),
                ):
                    EGE2027._solve_interactively()
                self.assertIn("Размер матрицы (2-12, Enter=7): ", prompts)
                run_tui.assert_called_once()
                args, kwargs = run_tui.call_args
                self.assertEqual(args[:2], (1, expected_size))
                self.assertIs(kwargs["initial_state"], initial_state)
                self.assertTrue(kwargs["size_explicit"])
                self.assertTrue(initial_state.diagnostic_mode)
                if expected_size == 6:
                    create_state_mock.assert_called_once_with(6)
                else:
                    load_fixture_mock.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
