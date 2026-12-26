"""Регрессии трёх карт ЕГЭ: approved2027, legacy2026 и perspective."""
import unittest

from ege2027.exam_map import (
    TASKS_2027, TASKS_APPROVED_2027, TASKS_LEGACY_2026, TASKS_PERSPECTIVE,
    detect_exam_from_markers, get_task_spec, resolve_exam,
)


class ExamMapTests(unittest.TestCase):
    def test_all_three_maps_cover_all_27_task_numbers(self):
        for name, mapping in (
            ("approved2027", TASKS_2027),
            ("legacy2026", TASKS_LEGACY_2026),
            ("perspective", TASKS_PERSPECTIVE),
        ):
            with self.subTest(exam=name):
                self.assertEqual(sorted(mapping), list(range(1, 28)))
                self.assertTrue(all(spec.number == number for number, spec in mapping.items()))

    def test_approved2027_explicit_lookup_is_stable(self):
        self.assertIs(TASKS_APPROVED_2027, TASKS_2027)
        for number in range(1, 28):
            with self.subTest(task=number, exam="approved2027"):
                self.assertEqual(
                    get_task_spec(number, "approved2027"),
                    TASKS_APPROVED_2027[number],
                )

    def test_approved_and_legacy_share_content_map_through_task26(self):
        for number in range(1, 27):
            with self.subTest(task=number):
                self.assertEqual(
                    get_task_spec(number, "approved2027").solver_family,
                    get_task_spec(number, "legacy2026").solver_family,
                )

    def test_approved_numbering_for_moved_families(self):
        expected = {10: "odt_word_count", 12: "string_editor", 13: "ipv4_network_address",
                    23: "number_executor_count", 26: "integer_sorting"}
        for number, family in expected.items():
            with self.subTest(task=number):
                self.assertEqual(get_task_spec(number, "approved2027").solver_family, family)

    def test_perspective_preserves_existing_advanced_families(self):
        expected = {10: "ipv4_network_address", 12: "turing_machine",
                    13: "number_executor_count", 23: "weighted_dag_shortest_path",
                    26: "server_backup_log"}
        for number, family in expected.items():
            with self.subTest(task=number):
                self.assertEqual(get_task_spec(number, "perspective").solver_family, family)

    def test_markers_distinguish_approved_and_perspective(self):
        self.assertEqual(detect_exam_from_markers("Выполните машину Тьюринга по таблице переходов"), "perspective")
        self.assertEqual(detect_exam_from_markers("Найдите кратчайший путь в ориентированном ациклическом графе"), "perspective")
        self.assertEqual(detect_exam_from_markers("Задание №10. IP-адрес и маска сети"), "perspective")
        self.assertEqual(detect_exam_from_markers("Задание №13. IP-адрес и маска сети"), "2027")
        self.assertEqual(detect_exam_from_markers("Задание №13. Исполнитель: Прибавь 1 и Поменяй местами"), "perspective")
        self.assertEqual(detect_exam_from_markers("Задание №23. Исполнитель: Прибавь 1 и Поменяй местами"), "2027")
        self.assertEqual(detect_exam_from_markers("Задание №26. Журнал запросов сервера и резервные копии"), "perspective")
        selected, error, _ = resolve_exam("Задание №26. Журнал запросов сервера и резервные копии", "legacy2026")
        self.assertIsNone(selected)
        self.assertIsNotNone(error)

    def test_document_search_and_string_editor_are_not_labeled_legacy(self):
        self.assertEqual(detect_exam_from_markers("Задание №10. В ODT найти отдельное слово в главе II"), "2027")
        self.assertEqual(detect_exam_from_markers("Задание №12. Редактор: ПОКА нашлось(00) ЗАМЕНИТЬ(00, 1)"), "2027")
        self.assertEqual(resolve_exam("Файл .odt: подсчитать слово в главе II", "approved2027")[0], "2027")

    def test_cross_map_conflicts_are_only_between_approved_and_perspective(self):
        selected, error, _ = resolve_exam("Задание №10. IP-адрес и маска сети", "approved2027")
        self.assertIsNone(selected)
        self.assertIsNotNone(error)
        selected, error, _ = resolve_exam("Машина Тьюринга, таблица переходов", "legacy2026")
        self.assertIsNone(selected)
        self.assertIsNotNone(error)
        selected, error, _ = resolve_exam("Задание №10. ODT: найти слово в главе II", "perspective")
        self.assertIsNone(selected)
        self.assertIsNotNone(error)

    def test_ambiguous_ip_and_executor_markers_remain_ambiguous_on_explicit_maps(self):
        self.assertEqual(detect_exam_from_markers("IP-адрес и маска сети"), "ambiguous")
        self.assertEqual(detect_exam_from_markers("Исполнитель: Прибавь 1; Поменяй местами цифры"), "ambiguous")
        selected, error, marker = resolve_exam("IP-адрес и маска сети", "approved2027")
        self.assertEqual(selected, "2027")
        self.assertIsNone(error)
        self.assertEqual(marker, "ambiguous")
        selected, error, marker = resolve_exam("IP-адрес и маска сети", "perspective")
        self.assertEqual(selected, "perspective")
        self.assertIsNone(error)
        self.assertEqual(marker, "ambiguous")

    def test_task27_contracts_are_map_specific(self):
        approved = get_task_spec(27, "approved2027").answer_contract
        legacy = get_task_spec(27, "legacy2026").answer_contract
        perspective = get_task_spec(27, "perspective").answer_contract
        self.assertIn("ОДНА строка", approved)
        self.assertIn("двух чисел", approved)
        self.assertIn("ДВЕ строки", legacy)
        self.assertIn("ОДНА строка", perspective)


if __name__ == "__main__":
    unittest.main()
