"""Синтетические тесты робота на таблице с внутренними стенами."""
from __future__ import annotations

import unittest

from ege2027.robot_grid import (
    RobotPathResult,
    robot_grid_dp,
    solve_task18_robot_grid,
    verify_robot_paths_bruteforce,
)


class RobotGridTests(unittest.TestCase):
    def test_min_max_and_path_count(self) -> None:
        weights = ((1, 2, 3), (4, 5, 6), (7, 8, 9))
        result = robot_grid_dp(weights)
        self.assertEqual(result, RobotPathResult(21, 29, 6))
        self.assertTrue(verify_robot_paths_bruteforce(weights, set(), set(), result))

    def test_blocked_internal_edge(self) -> None:
        weights = ((1, 1), (1, 1))
        wall = {((0, 0), (0, 1))}
        result = robot_grid_dp(weights, blocked_edges=wall)
        self.assertEqual(result.path_count, 1)
        self.assertEqual((result.minimum, result.maximum), (3, 3))

    def test_blocked_cells_can_make_path_impossible(self) -> None:
        weights = ((1, 1), (1, 1))
        result = robot_grid_dp(weights, blocked_cells={(0, 1), (1, 0)})
        self.assertEqual(result, RobotPathResult(None, None, 0))

    def test_solver_generated_code_and_invalid_wall(self) -> None:
        weights = ((1, 2), (3, 4))
        result = solve_task18_robot_grid(weights)
        self.assertEqual(result.parameters["path_count"], 2)
        namespace: dict[str, object] = {}
        exec(result.code, namespace)
        self.assertEqual(namespace["dp_min"][-1][-1], 7)
        with self.assertRaises(ValueError):
            robot_grid_dp(weights, blocked_edges={((0, 0), (1, 1))})


if __name__ == "__main__":
    unittest.main()
