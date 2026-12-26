"""Order 20 E2 regression gate; execution remains pending-T3."""
import unittest
from decimal import Decimal

from ege2027.context import ExtractionContext
from ege2027.geometry import interior_lattice_points
from ege2027.graph_algorithms import dag_shortest_path


class E2Order20GateTests(unittest.TestCase):
    def test_context_retains_exact_source_span(self):
        source = "Вес ребра AB равен 12"
        start = source.index("12")
        context = ExtractionContext(source, "condition.txt")
        context.add_text("weight", 12, start, start + 2)
        context.validate_complete()
        self.assertEqual(context.provenance["weight"].excerpt, "12")

    def test_geometry_pick_theorem_rectangle(self):
        self.assertEqual(interior_lattice_points(
            ((0, 0), (4, 0), (4, 3), (0, 3))), 6)

    def test_dag_path_uses_exact_decimal_sum(self):
        distance, path = dag_shortest_path(
            ("A", "B", "C"),
            (("A", "B", "0.1"), ("B", "C", "0.2")),
            "A", "C")
        self.assertEqual(distance, Decimal("0.3"))
        self.assertEqual(path, ("A", "B", "C"))


if __name__ == "__main__":
    unittest.main()
