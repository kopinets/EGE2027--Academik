"""Расширенная приёмка решателя дорожного графа задания №1."""
import unittest

from ege2027.solvers_v3 import (
    parse_task1_question,
    solve_task1_graph,
    verify_task1_uniqueness,
)


SOLVED_MATRIX = (
    ("-", "-", "1", "2", "-", "3"),
    ("-", "-", "4", "-", "5", "-"),
    ("1", "4", "-", "6", "-", "-"),
    ("2", "-", "6", "-", "-", "-"),
    ("-", "5", "-", "-", "-", "-"),
    ("3", "-", "-", "-", "-", "-"),
)
SOLVED_DEGREES = (3, 2, 3, 2, 1, 1)
SOLVED_QUESTION = "Найдите сумму дорог A-B и A-E"
SOLVED_MAPPING = (0, 3, 2, 1, 5, 4)

AMBIGUOUS_MATRIX = (
    ("-", "1", "2"),
    ("1", "-", "3"),
    ("2", "3", "-"),
)

CONTRADICTION_MATRIX = (
    ("-", "1", "-"),
    ("1", "-", "2"),
    ("-", "2", "-"),
)


class Task1GraphExtendedTests(unittest.TestCase):
    def test_solved_unique_weighted_mapping(self):
        result = solve_task1_graph(SOLVED_MATRIX, SOLVED_DEGREES, SOLVED_QUESTION)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, "5")
        self.assertEqual(
            result.parameters["mapping"],
            {"A": "П1", "B": "П4", "C": "П3", "D": "П2", "E": "П6", "F": "П5"},
        )
        self.assertEqual(result.parameters["valid_mapping_count"], 1)

    def test_ambiguous_reports_distinguishable_candidates(self):
        result = solve_task1_graph(
            AMBIGUOUS_MATRIX, (2, 2, 2), "Найдите дорогу A-B"
        )
        self.assertEqual(result.status, "ambiguous")
        self.assertGreaterEqual(
            len(result.parameters["candidate_mappings"]), 2
        )
        self.assertTrue(result.parameters["indistinguishable_pairs"])

    def test_contradiction_reports_degree_mismatch(self):
        result = solve_task1_graph(
            CONTRADICTION_MATRIX, (0, 0, 2), "Найдите дорогу A-B"
        )
        self.assertEqual(result.status, "contradiction")
        self.assertTrue(result.warnings)

    def test_question_parser_supports_all_five_required_phrasings(self):
        for verb in ("найти", "найдите", "определите", "вычислите", "укажите"):
            with self.subTest(verb=verb):
                self.assertEqual(
                    parse_task1_question(f"{verb} A-B", 2),
                    (("A", "B"),),
                )

    def test_independent_bruteforce_verifier_accepts_only_unique_solution(self):
        self.assertTrue(
            verify_task1_uniqueness(
                SOLVED_MATRIX,
                SOLVED_DEGREES,
                SOLVED_QUESTION,
                SOLVED_MAPPING,
                "5",
            )
        )
        self.assertFalse(
            verify_task1_uniqueness(
                AMBIGUOUS_MATRIX,
                (2, 2, 2),
                "Найдите дорогу A-B",
                (0, 1, 2),
                "1",
            )
        )

    def test_parser_rejects_missing_verb_and_self_loop(self):
        with self.assertRaises(ValueError):
            parse_task1_question("A-B", 2)
        with self.assertRaises(ValueError):
            parse_task1_question("Найдите дорогу A-A", 2)


if __name__ == "__main__":
    unittest.main()
