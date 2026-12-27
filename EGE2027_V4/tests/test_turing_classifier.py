"""Тесты классификации двух подтипов задания №12."""
import unittest

from ege2027.engine import classify_task_ir, solve_text
from ege2027.model import SolutionStatus


TURING_CONDITION = (
    "Задание №12. Исполнитель МТ — машина Тьюринга с головкой. "
    "На ленте с ячейками состояния q0–q3; пустой символ — λ. "
    "Таблица переходов: q0/λ = λ,L,q1; q0/0 = 1,L,q1; q0/1 = 0,L,q1; "
    "q1/λ = λ,R,q2; q1/0 = λ,R,q3; q1/1 —; q2/λ = 0,S,q3; "
    "q3/λ = 1,S,q3. Старт q0. Найдите минимальное натуральное число."
)

STRING_EDITOR_CONDITION = (
    "Задание №12. Строковый редактор выполняет правила ЗАМЕНИТЬ, ПРИПИСАТЬ и НАЙТИ. "
    "Пока нашлось правило, выполнить замену в исходной строке."
)

MIXED_CONDITION = TURING_CONDITION + " Дополнительно строковый редактор выполняет ЗАМЕНИТЬ и ПРИПИСАТЬ."


class Task12ClassifierTests(unittest.TestCase):
    def test_in2610201_turing_condition_is_classified_as_turing_machine(self):
        ir = classify_task_ir(TURING_CONDITION, task_hint=12)
        self.assertEqual(ir.task_number, 12)
        self.assertEqual(ir.subtype, "turing_machine")
        self.assertIn("transition_table", ir.features)

    def test_replace_rules_condition_remains_string_editor(self):
        ir = classify_task_ir(STRING_EDITOR_CONDITION, task_hint=12)
        self.assertEqual(ir.subtype, "string_editor")

    def test_mixed_turing_and_editor_cues_require_user_choice(self):
        ir = classify_task_ir(MIXED_CONDITION, task_hint=12)
        self.assertIsNone(ir.subtype)
        self.assertTrue(any("Какой подтип: МТ или редактор?" in item for item in ir.missing))
        result = solve_text(MIXED_CONDITION, task=12)
        self.assertEqual(result.status, SolutionStatus.NEEDS_INPUT)
        self.assertTrue(any("Какой подтип: МТ или редактор?" in item for item in result.missing))


if __name__ == "__main__":
    unittest.main()