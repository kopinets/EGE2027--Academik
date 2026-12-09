"""Task 1 weighted graph tests; execute in T3 under Python 3.12."""
import unittest

from ege2027.engine import classify_task_ir, solve_text
from ege2027.weighted_graph import (
    solve_weighted_graph_from_text,
    verify_weighted_mapping,
)


BASE = """Задание №1. Список рёбер:
A-B, B-C, C-D
Матрица расстояний:
; 1; 2; 3; 4
1; -; 12; ;
2; 12; -; 7;
3; ; 7; -; 5
4; ; ; 5; -
Запрошенные рёбра: A-B; C-D
"""


class WeightedGraphSolverTests(unittest.TestCase):
    def test_base_mapping_has_unique_sum_and_verified_codegen(self):
        result = solve_weighted_graph_from_text(BASE)
        self.assertEqual(str(result.status), "solved")
        self.assertEqual(result.answer, "17")
        self.assertTrue(result.code_verified)
        self.assertIn("Codegen-exec:", result.checks[0])
        self.assertEqual(set(result.provenance), {
            "topology_edges", "distance_matrix", "requested_edges"
        })

    def test_decimal_boundary_and_numeric_labels(self):
        text = """Топология: 10-20, 20-30
Матрица расстояний:
; A; B; C
A; -; 0,25;
B; 0.25; -; 1,75
C; ; 1.75; -
Запрошенные рёбра: 10-20; 20-30
"""
        result = solve_weighted_graph_from_text(text)
        self.assertEqual(str(result.status), "solved")
        self.assertEqual(result.answer, "2")

    def test_paraphrased_headers_are_supported(self):
        text = """Рёбра графа = X-Y; Y-Z
Таблица расстояний:
Вершина | 7 | 8 | 9
7 | - | 4 | 
8 | 4 | - | 6
9 |  | 6 | -
Искомые рёбра: X-Y; Y-Z
"""
        result = solve_weighted_graph_from_text(text)
        self.assertEqual(str(result.status), "solved")
        self.assertEqual(result.answer, "10")

    def test_ambiguous_mappings_with_different_totals_need_input(self):
        text = """Рёбра: A-B, B-C, C-D, D-A
Матрица расстояний:
; 1; 2; 3; 4
1; -; 1; ; 4
2; 1; -; 2;
3; ; 2; -; 3
4; 4; ; 3; -
Запрошенные рёбра: A-B; C-D
"""
        result = solve_weighted_graph_from_text(text)
        self.assertEqual(str(result.status), "needs_input")
        self.assertIsNone(result.answer)
        self.assertGreaterEqual(len(result.parameters["candidate_sums"]), 2)

    def test_nonsymmetric_matrix_is_rejected(self):
        text = """Рёбра: A-B, B-C
Матрица расстояний:
; 1; 2; 3
1; -; 5;
2; 7; -; 6
3; ; 6; -
Запрошенные рёбра: A-B; B-C
"""
        result = solve_weighted_graph_from_text(text)
        self.assertEqual(str(result.status), "needs_input")
        self.assertTrue(any("несимметрична" in item for item in result.warnings))

    def test_image_only_condition_returns_structured_input_example(self):
        result = solve_weighted_graph_from_text(
            "Задание №1. По рисунку определите сумму расстояний."
        )
        self.assertEqual(str(result.status), "needs_input")
        self.assertTrue(any("OCR" in item for item in result.warnings))
        self.assertTrue(any("Матрица расстояний" in item for item in result.missing))

    def test_independent_verifier_rejects_non_bijective_mapping(self):
        source = ("A", "B")
        topology = ((0, 1), (1, 0))
        labels = ("1", "2")
        distances = ((None, 5), (5, None))
        self.assertFalse(verify_weighted_mapping(
            source, topology, labels, distances, (("A", "B"), ("A", "B")),
            (0, 0), 10
        ))

    def test_engine_routes_weighted_task1_and_retains_task_ir(self):
        ir = classify_task_ir(BASE, task_hint=1, exam="approved2027")
        self.assertEqual(ir.subtype, "weighted_graph_mapping")
        result = solve_text(BASE, task=1, exam="approved2027")
        self.assertEqual(str(result.status), "solved")
        self.assertEqual(result.answer, "17")
        self.assertTrue(result.code_verified)


if __name__ == "__main__":
    unittest.main()
