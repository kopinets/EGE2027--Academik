"""Regression tests for the arbitrary-angle Turtle perimeter subtype."""
import unittest

from ege2027.engine import classify_task_ir, solve_text
from ege2027.exam_map import get_task_spec
from ege2027.model import SolutionStatus


TASK6_TEXT = (
    "Исполнитель Черепаха находится в начале координат, голова направлена "
    "вдоль положительного направления оси ординат, хвост опущен. "
    "Команды: Поднять хвост, Опустить хвост, Вперёд n, Назад n, "
    "Направо m, Налево m. Запись Повтори k [Команда1 Команда2 ...] "
    "означает повторение блока k раз. "
    "Черепахе был дан для исполнения следующий алгоритм:\\n"
    "Повтори 2 [Повтори 2 [Вперёд 180 Направо 120] Направо 120]\\n"
    "Направо 150 Вперёд 15 Направо 90 Вперёд 360 Направо 90 Вперёд 15\\n"
    "Направо 30 Вперёд 74\\n"
    "Определите периметр фигуры, полученной в результате выполнения алгоритма."
)


class TurtlePerimeterTests(unittest.TestCase):
    def test_variant_program_is_classified_and_solved(self):
        ir = classify_task_ir(TASK6_TEXT, task_hint=6, exam="approved2027")
        self.assertEqual(ir.subtype, "turtle_perimeter", ir.to_dict())
        result = solve_text(TASK6_TEXT, task=6, exam="approved2027")
        self.assertEqual(result.status, SolutionStatus.SOLVED, result.warnings)
        self.assertEqual(result.answer, 1110)
        self.assertEqual(result.parameters["segment_count"], 8)
        self.assertTrue(result.code_verified)

    def test_exam_map_names_the_perimeter_subtype(self):
        self.assertEqual(get_task_spec(6, "approved2027").solver_family, "turtle_perimeter")


if __name__ == "__main__":
    unittest.main()
