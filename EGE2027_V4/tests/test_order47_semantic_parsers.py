"""Regression tests for semantic extraction on variant wording."""
import unittest
from unittest.mock import patch

from ege2027.model import SolutionStatus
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
        self.assertTrue(any("маркер" in warning.lower() for warning in result.warnings))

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


if __name__ == "__main__":
    unittest.main()
