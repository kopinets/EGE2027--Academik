"""Targeted tests for E2 provenance, exact math, geometry and DAG primitives."""
from decimal import Decimal
from fractions import Fraction
import unittest

from ege2027.context import ExtractionContext, SourceRef
from ege2027.exact_math import (
    ceil_fraction, decimal_from_fraction, floor_fraction, guard_integer,
    parse_decimal, parse_fraction,
)
from ege2027.geometry import (
    boundary_lattice_points, in_fraction_bounds, interior_lattice_points,
    lattice_segment_boundary_points, signed_area_twice,
)
from ege2027.graph_algorithms import count_dag_paths, dag_shortest_path, topological_order


class ProvenanceTests(unittest.TestCase):
    def test_text_provenance_uses_exact_character_span(self):
        text = "Найдите длину AB равную 12 км"
        start = text.index("12")
        context = ExtractionContext(text, "condition.txt")
        context.add_text("distance", 12, start, start + 2)
        context.validate_complete()
        self.assertEqual(context.provenance["distance"].excerpt, "12")
        self.assertEqual(context.provenance_dict()["distance"]["start_offset"], start)

    def test_file_cell_requires_sheet_and_address(self):
        with self.assertRaises(ValueError):
            SourceRef("file_cell", "input.xlsx")
        context = ExtractionContext()
        context.add_cell("weight", 12, "input.xlsx", "Лист1", "C4", "12")
        self.assertEqual(context.provenance["weight"].cell, "C4")


class ExactMathTests(unittest.TestCase):
    def test_decimal_and_fraction_parse_without_float(self):
        self.assertEqual(parse_decimal("1,25"), Decimal("1.25"))
        self.assertEqual(parse_fraction("1.25"), Fraction(5, 4))
        self.assertEqual(parse_fraction("10/6"), Fraction(5, 3))

    def test_fraction_rounding_is_mathematical_for_negative_values(self):
        value = Fraction(-7, 3)
        self.assertEqual(floor_fraction(value), -3)
        self.assertEqual(ceil_fraction(value), -2)

    def test_nonfinite_and_zero_denominator_are_rejected(self):
        with self.assertRaises(ValueError):
            parse_decimal("NaN")
        with self.assertRaises(ValueError):
            parse_fraction("1/0")

    def test_decimal_conversion_requires_explicit_precision(self):
        self.assertEqual(decimal_from_fraction(Fraction(1, 8), precision=30), Decimal("0.125"))
        with self.assertRaises(ValueError):
            guard_integer(1 << 20, max_bits=8)


class GeometryTests(unittest.TestCase):
    def test_pick_theorem_for_rectangle(self):
        polygon = ((0, 0), (4, 0), (4, 3), (0, 3))
        self.assertEqual(abs(signed_area_twice(polygon)), 24)
        self.assertEqual(boundary_lattice_points(polygon), 14)
        self.assertEqual(interior_lattice_points(polygon), 6)

    def test_segment_and_fraction_bounds(self):
        self.assertEqual(lattice_segment_boundary_points((0, 0), (6, 4)), 3)
        self.assertTrue(in_fraction_bounds((Fraction(1, 2), Fraction(2, 3)),
                                           (Fraction(0), Fraction(0), Fraction(1), Fraction(1))))
        self.assertFalse(in_fraction_bounds((Fraction(2), Fraction(0)),
                                            (Fraction(0), Fraction(0), Fraction(1), Fraction(1))))


class GraphAlgorithmTests(unittest.TestCase):
    def test_dag_shortest_path_uses_decimal_and_dp(self):
        nodes = ("A", "B", "C", "D")
        edges = (("A", "B", "0.1"), ("A", "C", "0.2"),
                 ("B", "D", "0.2"), ("C", "D", "0.05"))
        distance, path = dag_shortest_path(nodes, edges, "A", "D")
        self.assertEqual(distance, Decimal("0.25"))
        self.assertEqual(path, ("A", "C", "D"))

    def test_dag_path_count_and_cycle_guard(self):
        nodes = ("A", "B", "C", "D")
        edges = (("A", "B", 1), ("A", "C", 1), ("B", "D", 1), ("C", "D", 1))
        self.assertEqual(count_dag_paths(nodes, edges, "A", "D"), 2)
        self.assertEqual(topological_order(nodes, edges)[0], "A")
        with self.assertRaises(ValueError):
            topological_order(("A", "B"), (("A", "B", 1), ("B", "A", 1)))


if __name__ == "__main__":
    unittest.main()
