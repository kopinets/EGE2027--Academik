"""Order 62: start-at-coin-43 robot with blocked walls and terminal corners."""
from __future__ import annotations

import unittest
from pathlib import Path

from ege2027.engine import solve_text
from ege2027.robot_grid import (
    robot_grid_dp_to_terminal_corners,
    solve_task18_robot_grid_to_terminal_corners,
)
from ege2027.robot_grid_ods import read_robot_grid_ods

CONDITION = (
    "Робот может перемещаться вправо или вниз, не проходя сквозь внутренние стены. "
    "Конечными являются клетки, у которых справа и снизу стена или край поля. "
    "Робот начинает из клетки с монетой достоинством 43. Определите максимальную "
    "и минимальную денежные суммы среди всех возможных итоговых сумм. "
    "В ответе укажите сначала максимум, затем минимум."
)


class Task18TerminalCornersTests(unittest.TestCase):
    def test_no_walls_single_bottom_right_terminal(self):
        weights = [[43, 2], [5, 7]]
        result = robot_grid_dp_to_terminal_corners(weights, set(), (0, 0))
        self.assertEqual(result.minimum, 52)
        self.assertEqual(result.maximum, 55)
        self.assertEqual(result.path_count, 2)
        self.assertEqual(
            result.terminal_cells,
            (((1, 1), 52, 55, 2),),
        )

        solved = solve_task18_robot_grid_to_terminal_corners(
            weights, set(), (0, 0), wall_mode="no_walls",
        )
        self.assertEqual(solved.status, "solved", solved.warnings)
        self.assertEqual(solved.answer, "55 52")
        self.assertTrue(solved.code_verified)
        self.assertEqual(solved.parameters["wall_mode"], "no_walls")

    def test_internal_walls_create_multiple_terminal_corners(self):
        weights = [[1, 1, 1], [1, 1, 1], [1, 1, 1]]
        edges = {
            ((0, 1), (0, 2)),
            ((0, 1), (1, 1)),
        }
        result = robot_grid_dp_to_terminal_corners(weights, edges, (0, 0))
        self.assertEqual(result.minimum, 2)
        self.assertEqual(result.maximum, 5)
        self.assertEqual(result.path_count, 4)
        self.assertEqual(
            result.terminal_cells,
            (
                ((0, 1), 2, 2, 1),
                ((2, 2), 5, 5, 3),
            ),
        )

    def test_invalid_non_adjacent_wall_is_rejected(self):
        with self.assertRaises(ValueError):
            robot_grid_dp_to_terminal_corners(
                [[1, 2], [3, 4]],
                {((0, 0), (1, 1))},
                (0, 0),
            )

    def test_real_in2610201_ods_answer_and_wall_metadata(self):
        project_root = Path(__file__).resolve().parents[1]
        data_file = project_root / "data" / "Faily_IN11" / "18.ods"
        self.assertTrue(data_file.is_file(), data_file)
        grid = read_robot_grid_ods(data_file, "Лист1", allow_no_starts=True)
        self.assertEqual(len(grid.blocked_edges), 90)
        self.assertEqual(len(grid.blocked_edge_thicknesses_pt), 90)
        self.assertTrue(
            all(width is not None for _, width in grid.blocked_edge_thicknesses_pt),
            grid.blocked_edge_thicknesses_pt,
        )
        self.assertEqual(
            {round(width, 6) for _, width in grid.blocked_edge_thicknesses_pt if width is not None},
            {4.0},
        )
        print("\\nORDER62_TASK18_ALL_WALL_THICKNESSES_PT_BEGIN")
        for edge, width in grid.blocked_edge_thicknesses_pt:
            start, end = edge
            print(
                f"({start[0] + 1},{start[1] + 1})-"
                f"({end[0] + 1},{end[1] + 1}): {width:.6f} pt"
            )
        print(
            "UNIQUE_WALL_THICKNESSES_PT:",
            sorted({round(width, 6) for _, width in grid.blocked_edge_thicknesses_pt if width is not None}),
        )
        print("ORDER62_TASK18_ALL_WALL_THICKNESSES_PT_END")
        result = solve_text(
            CONDITION,
            task=18,
            exam="approved2027",
            data_file=str(data_file),
            sheet="Лист1",
        )
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, "2463 764", result.parameters)
        self.assertEqual(result.parameters["terminal_cell_count"], 5)
        self.assertEqual(result.parameters["total_paths_to_terminals"], 270092)
        self.assertEqual(result.parameters["maximum"], 2463)
        self.assertEqual(result.parameters["minimum"], 764)
        self.assertEqual(
            [item["cell_1_based"] for item in result.parameters["terminal_cells"]],
            [[9, 14], [13, 19], [18, 13], [20, 2], [20, 20]],
        )
        self.assertTrue(result.code_verified)
        self.assertEqual(result.parameters["start_1_based"], [1, 2])
        self.assertEqual(result.parameters["start_coin"], 43)
        self.assertEqual(result.parameters["blocked_edges_count"], 90)
        self.assertEqual(result.parameters["wall_mode"], "walls")
        self.assertGreater(result.parameters["terminal_cell_count"], 0)


def test_real_task18_cli_output(capsys):
    project_root = Path(__file__).resolve().parents[1]
    data_file = project_root / "data" / "Faily_IN11" / "18.ods"
    import subprocess
    import sys

    completed = subprocess.run(
        [
            sys.executable, str(project_root / "EGE2027.py"), "solve",
            "--task", "18", "--exam", "approved2027",
            "--text", CONDITION, "--file", str(data_file),
            "--sheet", "Лист1", "--plain",
        ],
        cwd=project_root,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=45,
    )
    assert completed.returncode == 0, (completed.stdout or "") + (completed.stderr or "")
    assert "ОТВЕТ: 2463 764" in completed.stdout
    with capsys.disabled():
        print("\nORDER62_TASK18_CLI_OUTPUT_BEGIN")
        print(completed.stdout.rstrip())
        print("ORDER62_TASK18_CLI_OUTPUT_END")


if __name__ == "__main__":
    unittest.main()
