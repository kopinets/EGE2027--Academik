"""Целевые тесты вычислительного ядра задачи №1."""
import io
import unittest
from contextlib import redirect_stdout

from ege2027.solvers_v4_tasks import (
    find_graph_isomorphism,
    solve_task1_graph_mapping,
    verify_isomorphism,
)


class GraphMappingTests(unittest.TestCase):
    def test_isomorphic_path_with_reordered_vertices(self):
        path = ((0, 1, 0), (1, 0, 1), (0, 1, 0))
        relabelled = ((0, 0, 1), (0, 0, 1), (1, 1, 0))
        mapping = find_graph_isomorphism(path, relabelled)
        self.assertIsNotNone(mapping)
        self.assertTrue(verify_isomorphism(path, relabelled, mapping))

    def test_non_isomorphic_graphs_with_same_vertex_count(self):
        path = ((0, 1, 0), (1, 0, 1), (0, 1, 0))
        triangle = ((0, 1, 1), (1, 0, 1), (1, 1, 0))
        self.assertIsNone(find_graph_isomorphism(path, triangle))

    def test_solver_returns_label_mapping_and_executable_code(self):
        graph = ((0, 1), (1, 0))
        result = solve_task1_graph_mapping(graph, graph, ("A", "B"), ("X", "Y"))
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, "A→X; B→Y")
        output = io.StringIO()
        with redirect_stdout(output):
            exec(result.code, {})
        self.assertEqual(output.getvalue().strip(), "(0, 1)")

    def test_invalid_asymmetric_matrix_is_rejected(self):
        with self.assertRaises(ValueError):
            find_graph_isomorphism(((0, 1), (0, 0)), ((0, 1), (1, 0)))


if __name__ == "__main__":
    unittest.main()
