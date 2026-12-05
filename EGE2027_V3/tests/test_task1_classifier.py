import unittest

from ege2027.task1_classifier import classify_task1_subtype


class Task1ClassifierTests(unittest.TestCase):
    def test_weighted_matrix_returns_without_fallthrough(self):
        result = classify_task1_subtype("список рёбер; матрица расстояний; запрошенные рёбра")
        self.assertEqual(result[0], "weighted_graph_mapping")
        self.assertEqual(result[3], 92)
        self.assertEqual(result[1]["input_mode"], "structured_text")

    def test_image_only_requests_structured_data(self):
        result = classify_task1_subtype("на рисунке показаны две схемы графов")
        self.assertEqual(result[0], "weighted_graph_mapping")
        self.assertEqual(result[3], 55)
        self.assertIn("текстовые рёбра", result[4][0])

    def test_two_graph_sections_are_edge_list_mapping(self):
        text = "граф 1: a-b; граф 2: x-y"
        result = classify_task1_subtype(text)
        self.assertEqual(result[0], "graph_edge_list_isomorphism")
        self.assertEqual(result[1]["input_mode"], "text")

    def test_csv_columns_select_csv_input(self):
        result = classify_task1_subtype("graph,from,to\ng1,a,b\ng2,x,y")
        self.assertEqual(result[0], "graph_edge_list_isomorphism")
        self.assertEqual(result[1]["input_mode"], "csv")

    def test_plain_graph_reference_requests_more_data(self):
        result = classify_task1_subtype("сопоставьте графы по рисунку")
        self.assertEqual(result[0], "weighted_graph_mapping")
        self.assertTrue(result[4])

    def test_unrelated_text_is_not_claimed_as_task1(self):
        self.assertIsNone(classify_task1_subtype("найдите значение выражения"))[0])


if __name__ == "__main__":
    unittest.main()
