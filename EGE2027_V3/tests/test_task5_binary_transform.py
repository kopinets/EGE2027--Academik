"""Синтетические проверки параметризуемого исполнителя задания №5."""
from __future__ import annotations

import unittest

from ege2027.binary_transform import (
    BinaryRule,
    apply_binary_rules,
    find_binary_preimages,
    solve_task5_binary_transform,
    verify_binary_transform,
)


class BinaryTransformTests(unittest.TestCase):
    def setUp(self) -> None:
        self.rules = (BinaryRule(2, 0, "1"), BinaryRule(2, 1, "0"))

    def test_direct_transform_and_independent_verifier(self) -> None:
        self.assertEqual(apply_binary_rules(6, self.rules), 13)
        self.assertTrue(verify_binary_transform(6, self.rules, 1, 13))
        self.assertFalse(verify_binary_transform(6, self.rules, 1, 12))

    def test_reverse_search_is_bounded_and_exact(self) -> None:
        self.assertEqual(find_binary_preimages(13, self.rules, 1, 0, 20), [6])
        self.assertEqual(find_binary_preimages(14, self.rules, 1, 0, 20), [7])

    def test_solver_codegen_executes_same_answer(self) -> None:
        result = solve_task5_binary_transform(6, self.rules, 2)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 27)
        namespace: dict[str, object] = {}
        exec(result.code, namespace)
        self.assertEqual(namespace["current"], 27)

    def test_invalid_rules_and_negative_input_rejected(self) -> None:
        with self.assertRaises(ValueError):
            BinaryRule(0, 0, "1")
        with self.assertRaises(ValueError):
            BinaryRule(2, 0, "2")
        with self.assertRaises(ValueError):
            apply_binary_rules(-1, self.rules)


if __name__ == "__main__":
    unittest.main()
