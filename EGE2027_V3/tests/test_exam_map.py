"""Регрессии двойной карты ЕГЭ и контракта ответа №27."""
import unittest

from ege2027.exam_map import (
    TASKS_2027,
    TASKS_LEGACY_2026,
    detect_exam_from_markers,
    get_task_spec,
    resolve_exam,
)


class ExamMapTests(unittest.TestCase):
    def test_both_maps_cover_all_27_task_numbers(self):
        for name, mapping in (("2027", TASKS_2027), ("legacy2026", TASKS_LEGACY_2026)):
            with self.subTest(exam=name):
                self.assertEqual(sorted(mapping), list(range(1, 28)))
                self.assertTrue(all(spec.number == number for number, spec in mapping.items()))

    def test_2027_and_legacy_overrides_are_explicit(self):
        expected_2027 = {
            10: "ipv4_network_address",
            12: "turing_machine",
            13: "number_executor_count",
            23: "weighted_dag_shortest_path",
        }
        expected_legacy = {
            10: "odt_word_count",
            12: "string_editor",
            13: "ipv4_network_address",
            23: "number_executor_count",
        }
        for number, family in expected_2027.items():
            with self.subTest(exam="2027", task=number):
                self.assertEqual(get_task_spec(number, "2027").solver_family, family)
        for number, family in expected_legacy.items():
            with self.subTest(exam="legacy2026", task=number):
                self.assertEqual(get_task_spec(number, "legacy2026").solver_family, family)

    def test_auto_detects_unique_turing_and_dag_markers(self):
        self.assertEqual(detect_exam_from_markers("Выполните машину Тьюринга по таблице переходов"), "2027")
        self.assertEqual(detect_exam_from_markers("Найдите кратчайший путь в ориентированном ациклическом графе"), "2027")
        self.assertEqual(detect_exam_from_markers("Файл .odt: подсчитайте отдельное слово в главе II"), "legacy2026")

    def test_ip_and_executor_markers_need_number_or_explicit_exam(self):
        self.assertEqual(detect_exam_from_markers("IP-адрес и маска сети"), "ambiguous")
        self.assertEqual(detect_exam_from_markers("Исполнитель: Прибавь 1; Поменяй местами цифры"), "ambiguous")
        self.assertIsNotNone(resolve_exam("IP-адрес и маска сети", "auto")[1])
        self.assertEqual(resolve_exam("IP-адрес и маска сети", "2027")[0], "2027")

    def test_explicit_task_number_disambiguates_map(self):
        self.assertEqual(detect_exam_from_markers("Задание №10. IP-адрес и маска сети"), "2027")
        self.assertEqual(detect_exam_from_markers("Задание №13. IP-адрес и маска сети"), "legacy2026")
        self.assertEqual(detect_exam_from_markers("Задание №13. Исполнитель: Прибавь 1 и Поменяй местами"), "2027")
        self.assertEqual(detect_exam_from_markers("Задание №23. Исполнитель: Прибавь 1 и Поменяй местами"), "legacy2026")

    def test_cross_map_conflicts_are_reported(self):
        selected, error, _ = resolve_exam("Файл .odt: отдельное слово в главе II", "2027")
        self.assertIsNone(selected)
        self.assertIsNotNone(error)
        selected, error, _ = resolve_exam("Машина Тьюринга, таблица переходов", "legacy2026")
        self.assertIsNone(selected)
        self.assertIsNotNone(error)

    def test_task_27_2027_answer_contract_is_single_line_two_numbers(self):
        contract = get_task_spec(27, "2027").answer_contract
        self.assertIn("ОДНА строка", contract)
        self.assertIn("двух чисел", contract)

    def test_task_27_legacy_contract_remains_two_lines(self):
        contract = get_task_spec(27, "legacy2026").answer_contract
        self.assertIn("ДВЕ строки", contract)


if __name__ == "__main__":
    unittest.main()
