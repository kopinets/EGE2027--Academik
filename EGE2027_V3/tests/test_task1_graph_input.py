"""Синтетические тесты текстового извлечения списков рёбер."""
from __future__ import annotations

import unittest

from ege2027.graph_input import (
    parse_edge_list_csv,
    parse_edge_list_text,
    solve_task1_from_edge_lists,
)


class GraphInputTests(unittest.TestCase):
    def test_text_formats_and_stable_labels(self) -> None:
        graph = parse_edge_list_text("A B\nB-C\nC,D\n")
        self.assertEqual(graph.labels, ("A", "B", "C", "D"))
        self.assertEqual(graph.adjacency[0][1], 1)
        self.assertEqual(graph.adjacency[1][2], 1)
        self.assertEqual(graph.adjacency[2][3], 1)

    def test_csv_with_header(self) -> None:
        graph = parse_edge_list_csv("from,to\nA,B\nB,C\n")
        self.assertEqual(graph.labels, ("A", "B", "C"))
        self.assertEqual(graph.adjacency[0][2], 0)

    def test_edge_order_does_not_change_isomorphism_answer(self) -> None:
        result = solve_task1_from_edge_lists(
            "A B\nB C\nC D",
            "W X\nX Y\nY Z",
        )
        self.assertEqual(result.status, "solved")
        self.assertEqual(len(result.parameters["mapping_indices"]), 4)

    def test_malformed_edge_and_loop_rejected(self) -> None:
        with self.assertRaises(ValueError):
            parse_edge_list_text("A B C")
        with self.assertRaises(ValueError):
            parse_edge_list_text("A A")


if __name__ == "__main__":
    unittest.main()
