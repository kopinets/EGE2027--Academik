"""Синтетические тесты исполнителя Черепаха."""
from __future__ import annotations

import unittest

from ege2027.turtle_geometry import (
    count_lattice_points_inside,
    execute_turtle,
    point_in_polygon,
    solve_task6_turtle,
    verify_turtle_count,
)


class TurtleGeometryTests(unittest.TestCase):
    def test_rectangle_interior_lattice_points(self) -> None:
        commands = (("F", 4), ("R", 90), ("F", 3), ("R", 90),
                    ("F", 4), ("R", 90), ("F", 3), ("R", 90))
        result = execute_turtle(commands)
        self.assertEqual(result.position, (0, 0))
        self.assertEqual(count_lattice_points_inside(result.vertices[:-1]), 6)
        self.assertTrue(verify_turtle_count(commands, 6))

    def test_boundary_is_not_inside(self) -> None:
        polygon = ((0, 0), (4, 0), (4, 3), (0, 3))
        from fractions import Fraction
        self.assertTrue(point_in_polygon((Fraction(2), Fraction(1)), polygon))
        self.assertFalse(point_in_polygon((Fraction(2), Fraction(0)), polygon))

    def test_solver_codegen(self) -> None:
        commands = (("F", 2), ("R", 90), ("F", 2), ("R", 90),
                    ("F", 2), ("R", 90), ("F", 2), ("R", 90))
        result = solve_task6_turtle(commands)
        self.assertEqual(result.answer, 1)
        namespace: dict[str, object] = {}
        exec(result.code, namespace)
        self.assertEqual(namespace["answer"], 1)

    def test_invalid_command_rejected(self) -> None:
        with self.assertRaises(ValueError):
            execute_turtle((("JUMP", 3),))


if __name__ == "__main__":
    unittest.main()
