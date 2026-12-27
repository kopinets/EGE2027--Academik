"""Тесты классификации двух подтипов задания №12."""
import unittest

from ege2027.engine import classify_task_ir, solve_text


TURING_CONDITION = (
    "Задание №12. Исполнитель МТ — машина Тьюринга с головкой. "
    "На ленте есть ячейки, состояния q0 и q1, пустой символ λ. "
    "В таблице переходов указан переход λ,L,q1. Найдите минимальное число."
)

STRING_EDITOR_CONDITION = (
    "Задание №12. Строковый редактор выполняет правила ЗАМЕНИТЬ и ПРИПИСАТЬ. "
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
        self.assertEqual(str(result.status).lower(), "needs_input")
        self.assertTrue(any("Какой подтип: МТ или редактор?" in item for item in result.missing))


if __name__ == "__main__":
    unittest.main()