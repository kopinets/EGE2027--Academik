"""Regression tests for semantic extraction on variant wording."""
import unittest
from unittest.mock import patch

from ege2027.model import Solution, SolutionStatus
from ege2027.semantics import enforce_semantic_result
from ege2027.solvers_v3 import parse_task8, parse_task10_document, parse_task13


class Task8NaturalConditionTests(unittest.TestCase):
    def test_variant_filters_are_extracted_without_substitution(self):
        text = (
            "Все 4-буквенные слова, составленные из букв О, Д, С, А, Ц, Л, Ф, Щ, "
            "записаны в алфавитном порядке и пронумерованы. "
            "Определите первое слово с нечётным номером, которое не начинается "
            "и не заканчивается буквой А, при этом содержит не менее трёх букв Л."
        )
        result = parse_task8(text)
        self.assertEqual(result.status, SolutionStatus.SOLVED)
        self.assertEqual(result.parameters["forbidden_first"], ["А"])
        self.assertEqual(result.parameters["forbidden_last"], ["А"])
        self.assertEqual(result.parameters["required_count"], {"Л": 3})
        self.assertEqual(result.parameters["parity"], "odd")
        self.assertNotIn("О", result.parameters["required_any"])
        self.assertEqual(result.answer, 659)
        self.assertEqual(result.parameters["word"], "ДЛЛЛ")

    def test_multiple_forbidden_first_letters_are_preserved(self):
        text = (
            "Все пятибуквенные слова, составленные из букв А, К, Ц, Е, Н, Т, "
            "записаны в алфавитном порядке и пронумерованы. "
            "Определите первое слово с чётным номером, которое не начинается "
            "с букв А, Е или К и при этом содержит в своей записи не менее одной буквы Т."
        )
        result = parse_task8(text)
        self.assertEqual(result.status, SolutionStatus.SOLVED)
        self.assertEqual(result.parameters["forbidden_first"], ["А", "Е", "К"])
        self.assertEqual(result.parameters["parity"], "even")
        self.assertEqual(result.parameters["required_count"], {"Т": 1})


class Task10DocumentSemanticsTests(unittest.TestCase):
    CONDITION = (
        "С помощью текстового редактора определите, сколько раз встречается "
        "отдельное слово «Да» или «да» в тексте глав IX и XIV романа И.С. Тургенева. "
        "Слова, соединённые дефисом, учитывать не следует."
    )

    def test_requested_word_chapters_and_hyphen_rule_are_forwarded(self):
        paragraphs = [
            "И.С. Тургенев", "Отцы и дети",
            "ГЛАВА IX", "Да", "да-да", "слово да.",
            "ГЛАВА X", "не запрошенная глава",
            "ГЛАВА XIV", "ДА", "пред-да", "да",
        ]
        with patch("ege2027.solvers_v3.read_odt_paragraphs", return_value=paragraphs):
            result = parse_task10_document(self.CONDITION, "book.odt")
        self.assertEqual(result.status, SolutionStatus.SOLVED)
        self.assertEqual(result.parameters["target_words"], ["да"])
        self.assertEqual(result.parameters["chapters"], [9, 14])
        self.assertTrue(result.parameters["exclude_hyphenated"])

    def test_other_book_with_same_chapter_numbers_is_rejected(self):
        paragraphs = [
            "Л.Н. Толстой", "Война и мир",
            "ГЛАВА IX", "Да", "ГЛАВА XIV", "да",
        ]
        with patch("ege2027.solvers_v3.read_odt_paragraphs", return_value=paragraphs):
            result = parse_task10_document(self.CONDITION, "wrong_book.odt")
        self.assertEqual(result.status, SolutionStatus.NEEDS_INPUT)
        self.assertTrue(any("идентификаторы" in warning.lower() for warning in result.warnings))

    def test_missing_requested_chapter_is_needs_input(self):
        paragraphs = ["И.С. Тургенев", "Отцы и дети", "ГЛАВА IX", "Да", "ГЛАВА X", "other"]
        with patch("ege2027.solvers_v3.read_odt_paragraphs", return_value=paragraphs):
            result = parse_task10_document(self.CONDITION, "book.odt")
        self.assertEqual(result.status, SolutionStatus.NEEDS_INPUT)
        self.assertTrue(any("главы 14" in warning.lower() for warning in result.warnings))


class Task13AddressTypeTests(unittest.TestCase):
    ADDRESS = "17.234.25.1"
    MASK = "255.255.224.0"

    def test_broadcast_request_does_not_return_network_operation(self):
        text = (
            f"Сеть задана IP-адресом узла {self.ADDRESS} и сетевой маской {self.MASK}. "
            "Определите широковещательный адрес данной сети."
        )
        result = parse_task13(text)
        self.assertEqual(result.status, SolutionStatus.SOLVED)
        self.assertEqual(result.operation, "broadcast_address_octet_sum")
        self.assertEqual(result.parameters["query_type"], "broadcast")
        self.assertEqual(result.answer, 537)
        self.assertEqual(result.parameters["result_address"], "17.234.31.255")
        self.assertTrue(result.code_verified)

    def test_network_request_still_uses_network_operation(self):
        text = (
            f"Сеть задана IP-адресом узла {self.ADDRESS} и сетевой маской {self.MASK}. "
            "Определите адрес сети."
        )
        result = parse_task13(text)
        self.assertEqual(result.status, SolutionStatus.SOLVED)
        self.assertEqual(result.operation, "network_address_octet_sum")
        self.assertEqual(result.parameters["query_type"], "network")


class GenericSemanticPostconditionTests(unittest.TestCase):
    def test_solved_output_with_mutated_semantic_field_is_rejected(self):
        solution = Solution(
            13, "ip_mask", "network_address_octet_sum", "solved", 251,
            parameters={"query_type": "network", "result_address": "17.234.0.0"},
            code="print(251)",
            confidence=99,
            code_verified=True,
        )
        checked = enforce_semantic_result(solution, {"query_type": "broadcast"})
        self.assertEqual(checked.status, SolutionStatus.SEMANTIC_MISMATCH)
        self.assertIsNone(checked.answer)
        self.assertEqual(checked.code, "")
        self.assertEqual(checked.confidence, 0)
        self.assertFalse(checked.provenance["semantic_contract"]["verified"])

    def test_matching_solver_output_records_verified_contract(self):
        solution = Solution(
            13, "ip_mask", "broadcast_address_octet_sum", "solved", 537,
            parameters={"query_type": "broadcast", "result_address": "17.234.31.255"},
            code="print(537)",
            confidence=96,
            code_verified=True,
        )
        checked = enforce_semantic_result(solution, {"query_type": "broadcast"})
        self.assertEqual(checked.status, SolutionStatus.SOLVED)
        self.assertEqual(checked.answer, 537)
        self.assertTrue(checked.provenance["semantic_contract"]["verified"])


class SolverOutputMutationTests(unittest.TestCase):
    def test_task8_rejects_solver_output_with_wrong_letter_constraint(self):
        import ege2027.solvers_v3 as module
        original = module.solve_task8_words

        def corrupt(*args, **kwargs):
            result = original(*args, **kwargs)
            result.parameters["required_count"] = {"О": 1}
            return result

        condition = (
            "Все 4-буквенные слова, составленные из букв О, Д, С, А, Ц, Л, Ф, Щ, "
            "записаны в алфавитном порядке и пронумерованы. "
            "Определите первое слово с нечётным номером, которое не начинается "
            "и не заканчивается буквой А, при этом содержит не менее трёх букв Л."
        )
        with patch("ege2027.solvers_v3.solve_task8_words", side_effect=corrupt):
            result = parse_task8(condition)
        self.assertEqual(result.status, SolutionStatus.SEMANTIC_MISMATCH)
        self.assertIsNone(result.answer)
        self.assertEqual(result.code, "")

    def test_task13_rejects_solver_output_with_wrong_address_type(self):
        import ege2027.solvers_v3 as module
        original = module.solve_task13_ip_mask

        def corrupt(address, mask, query_type="network"):
            result = original(address, mask, query_type)
            result.parameters["query_type"] = "network"
            return result

        condition = (
            "Сеть задана IP-адресом узла 17.234.25.1 и сетевой маской "
            "255.255.224.0. Определите широковещательный адрес данной сети."
        )
        with patch("ege2027.solvers_v3.solve_task13_ip_mask", side_effect=corrupt):
            result = parse_task13(condition)
        self.assertEqual(result.status, SolutionStatus.SEMANTIC_MISMATCH)
        self.assertIsNone(result.answer)
        self.assertEqual(result.code, "")

    def test_task10_rejects_solver_output_with_wrong_requested_chapters(self):
        from ege2027 import solvers_v3 as module
        original = module.solve_task10_document

        def corrupt(*args, **kwargs):
            result = original(*args, **kwargs)
            result.parameters["chapters"] = [2]
            return result

        paragraphs = [
            "И.С. Тургенев", "Отцы и дети",
            "ГЛАВА IX", "Да", "ГЛАВА XIV", "да",
        ]
        condition = Task10DocumentSemanticsTests.CONDITION
        with patch("ege2027.solvers_v3.read_odt_paragraphs", return_value=paragraphs):
            with patch("ege2027.solvers_v3.solve_task10_document", side_effect=corrupt):
                result = parse_task10_document(condition, "book.odt")
        self.assertEqual(result.status, SolutionStatus.SEMANTIC_MISMATCH)
        self.assertIsNone(result.answer)
        self.assertEqual(result.code, "")


class Task10ExactDocumentIdentityTests(unittest.TestCase):
    CONDITION = (
        "С помощью текстового редактора определите, сколько раз встречается "
        "отдельное слово «Да» в главах IX и XIV романа И.С. Тургенева "
        "«Отцы и дети». Слова, соединённые дефисом, учитывать не следует."
    )

    def test_same_author_but_different_novel_is_rejected(self):
        paragraphs = [
            "И.С. Тургенев", "Дым",
            "ГЛАВА IX", "Да",
            "ГЛАВА XIV", "да",
        ]
        with patch("ege2027.solvers_v3.read_odt_paragraphs", return_value=paragraphs):
            result = parse_task10_document(self.CONDITION, "wrong_novel.odt")
        self.assertEqual(result.status, SolutionStatus.NEEDS_INPUT)
        self.assertTrue(any("название" in warning.lower() for warning in result.warnings))

    def test_all_requested_identity_markers_must_be_present(self):
        paragraphs = [
            "И.С. Тургенев", "Отцы и дети",
            "ГЛАВА IX", "Да",
            "ГЛАВА XIV", "да",
        ]
        with patch("ege2027.solvers_v3.read_odt_paragraphs", return_value=paragraphs):
            result = parse_task10_document(self.CONDITION, "fathers_and_sons.odt")
        self.assertEqual(result.status, SolutionStatus.SOLVED, result.warnings)
        self.assertEqual(result.parameters["expected_title"], "Отцы и дети")
        self.assertEqual(result.parameters["expected_author"], "турген")
        self.assertEqual(result.parameters["identity_markers_found"], ["title", "author"])

    def test_requested_novel_with_title_counts_ten_occurrences(self):
        condition = (
            "Определите, сколько раз встречается отдельное слово «Да» или «да» "
            "в главах IX и XIV романа И.С. Тургенева «Отцы и дети». "
            "Слова, соединённые дефисом, учитывать не следует."
        )
        paragraphs = [
            "И.С. Тургенев", "Отцы и дети",
            "ГЛАВА IX", "Да да да да да да-да пред-да",
            "ГЛАВА X", "эта глава не учитывается",
            "ГЛАВА XIV", "да да да да да",
        ]
        with patch("ege2027.solvers_v3.read_odt_paragraphs", return_value=paragraphs):
            result = parse_task10_document(condition, "fathers_and_sons.odt")
        self.assertEqual(result.status, SolutionStatus.SOLVED, result.warnings)
        self.assertEqual(result.answer, 10)
        self.assertEqual(result.parameters["expected_title"], "Отцы и дети")
        self.assertEqual(result.parameters["expected_author"], "турген")
        self.assertEqual(result.parameters["occurrences_by_chapter"], {"9": 5, "14": 5})


if __name__ == "__main__":
    unittest.main()
