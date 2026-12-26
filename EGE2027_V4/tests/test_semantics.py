"""Tests for fail-closed semantic slot validation."""
import unittest

from ege2027.model import SolutionStatus
from ege2027.semantics import semantic_mismatch_solution, semantic_mismatches


class SemanticContractTests(unittest.TestCase):
    def test_matching_extracted_slots_have_no_mismatch(self):
        expected = {"forbidden_first": ["А"], "parity": "odd"}
        extracted = {"forbidden_first": ["А"], "parity": "odd"}
        self.assertEqual(semantic_mismatches(expected, extracted), [])

    def test_missing_slot_is_detected(self):
        issues = semantic_mismatches({"target_word": ["да"]}, {})
        self.assertEqual(len(issues), 1)
        self.assertIn("не извлечено", issues[0])

    def test_changed_slot_is_detected(self):
        issues = semantic_mismatches(
            {"parity": "odd", "target_word": ["да"]},
            {"parity": "even", "target_word": ["и"]},
        )
        self.assertEqual(len(issues), 2)

    def test_mismatch_status_is_not_solved(self):
        result = semantic_mismatch_solution(
            8,
            "word_combinatorics",
            "first_word_index",
            expected={"parity": "odd"},
            extracted={"parity": "even"},
        )
        self.assertEqual(result.status, SolutionStatus.SEMANTIC_MISMATCH)
        self.assertIsNone(result.answer)
        self.assertEqual(result.confidence, 0)


if __name__ == "__main__":
    unittest.main()
