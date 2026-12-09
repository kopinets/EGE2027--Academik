"""E2E tests for task №1: extraction, solving, and generated-code execution."""
from __future__ import annotations

import unittest

from ege2027.engine import classify_task_ir, solve_text
from ege2027.core import verify_code


class Task1GraphPipelineTests(unittest.TestCase):
    def _assert_graph_pair_solved(self, text: str) -> None:
        ir = classify_task_ir(text, exam="approved2027")
        self.assertEqual(ir.task_number, 1, ir.to_dict())
        self.assertEqual(ir.subtype, "graph_edge_list_isomorphism", ir.to_dict())
        result = solve_text(text, exam="approved2027")
        self.assertEqual(result.status, "solved", (result.warnings, result.missing))
        self.assertEqual(result.task, 1)
        self.assertEqual(result.parameters["input_mode"], "text" if "graph," not in text.lower() else "csv")
        self.assertTrue(result.code)
        mapping = tuple(result.parameters["mapping_indices"])
        ok, message = verify_code(result.code, str(mapping))
        self.assertTrue(ok, message)

    def test_base_text_edge_lists(self) -> None:
        text = (
            "Задание №1. Сопоставьте графы.\n"
            "Граф 1:\nA-B\nB-C\n"
            "Граф 2:\nX-Y\nY-Z\n"
        )
        self._assert_graph_pair_solved(text)

    def test_csv_table_edge_extraction(self) -> None:
        text = (
            "Задание №1. Определите изоморфизм по таблице рёбер.\n"
            "graph,from,to\n"
            "G1,A,B\nG1,B,C\nG2,X,Y\nG2,Y,Z\n"
        )
        self._assert_graph_pair_solved(text)

    def test_paraphrased_scheme_a_b_input(self) -> None:
        text = (
            "Сопоставьте две схемы графов по перечисленным соединениям.\n"
            "Схема A:\nP Q\nQ R\n"
            "Схема B:\nU V\nV W\n"
        )
        self._assert_graph_pair_solved(text)

    def test_weighted_table_requests_weighted_structured_input(self) -> None:
        text = "Задание №1\n graph,from,to,weight\nG1,A,B,7\nG2,X,Y,7\n"
        result = solve_text(text, 1, exam="approved2027")
        self.assertEqual(result.status, "needs_input")
        self.assertTrue(any("вес" in item.lower() for item in result.missing))

    def test_non_structured_graph_description_requests_edge_lists(self) -> None:
        text = "Задание №1. На рисунке показаны две схемы графов. Сопоставьте вершины."
        result = solve_text(text, 1, exam="approved2027")
        self.assertEqual(result.status, "needs_input")
        self.assertTrue(any("спис" in item.lower() and "рёбер" in item.lower()
                            for item in result.missing))


if __name__ == "__main__":
    unittest.main()
