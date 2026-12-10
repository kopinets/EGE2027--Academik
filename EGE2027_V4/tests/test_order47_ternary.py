"""Regression tests for the ternary transformation subtype."""
import unittest

from ege2027.engine import classify_task_ir, solve_text
from ege2027.model import SolutionStatus
from ege2027.exam_map import get_task_spec
from ege2027.solvers_v3 import ternary_transform


TASK5_TEXT = (
    "На вход алгоритма подаётся натуральное число N. Алгоритм строит по нему "
    "новое число R следующим образом. Строится троичная запись числа N. "
    "Если число N делится на 3, то к этой записи справа дописываются две "
    "последние троичные цифры полученной записи. Если число N на 3 не делится, "
    "то вычисляется сумма цифр полученной троичной записи, эта сумма умножается "
    "на 3, переводится в троичную систему счисления и дописывается в конец числа. "
    "Укажите число R, ближайшее к 826, которое может быть получено с помощью "
    "описанного алгоритма."
)


class TernaryTransformTests(unittest.TestCase):
    def test_examples_from_task_condition(self):
        self.assertEqual(ternary_transform(8), 228)
        self.assertEqual(ternary_transform(9), 81)

    def test_variant_task_is_classified_and_solved(self):
        ir = classify_task_ir(TASK5_TEXT, task_hint=5, exam="approved2027")
        self.assertEqual(ir.subtype, "ternary_transform", ir.to_dict())
        result = solve_text(TASK5_TEXT, task=5, exam="approved2027")
        self.assertEqual(result.status, SolutionStatus.SOLVED, result.warnings)
        self.assertEqual(result.answer, 840)
        self.assertEqual(result.parameters["source_number"], 93)
        self.assertTrue(result.code_verified)

    def test_exam_map_names_the_ternary_subtype(self):
        self.assertEqual(get_task_spec(5, "approved2027").solver_family, "ternary_transform")


if __name__ == "__main__":
    unittest.main()
