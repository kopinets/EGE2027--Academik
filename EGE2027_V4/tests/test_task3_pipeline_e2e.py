"""E2E tests for task №3 relational text extraction and generated code."""
from __future__ import annotations

import unittest

from ege2027.core import verify_code
from ege2027.engine import classify_task_ir, solve_text


class Task3RelationalPipelineTests(unittest.TestCase):
    def _solve(self, text: str, expected: str) -> None:
        ir = classify_task_ir(text, exam="approved2027")
        self.assertEqual(ir.task_number, 3, ir.to_dict())
        self.assertEqual(ir.subtype, "relational_join_aggregate", ir.to_dict())
        result = solve_text(text, exam="approved2027")
        self.assertEqual(result.status, "solved", (result.warnings, result.missing))
        self.assertEqual(result.answer, expected)
        self.assertTrue(result.checks)
        self.assertTrue(result.code_verified)
        ok, message = verify_code(result.code, expected)
        self.assertTrue(ok, message)

    def test_base_tables_join_and_sum(self) -> None:
        text = """Задание №3. Соедините таблицы и найдите агрегат.
Таблица A:
id,name
1,Alpha
2,Beta

Таблица B:
id,amount
1,10
1,5
2,20

Условие соединения: A.id = B.id
Операция: sum B.amount
"""
        self._solve(text, "35")

    def test_paraphrase_with_filter_and_minimum(self) -> None:
        text = """Для задачи №3 выполните объединение отношений.
Таблица Teams:
code,title
A,Red
B,Blue

Таблица Events:
team,cost,status
A,9,paid
A,4,paid
B,3,pending

Ключи соединения: Teams.code = Events.team
Агрегат: минимум Events.cost
Фильтр: Events.status = paid
"""
        self._solve(text, "4")

    def test_grouped_maximum(self) -> None:
        text = """Задача №3. Выполните JOIN двух таблиц.
Таблица A:
id
1
2

Таблица B:
id,kind,amount
1,retail,10
1,retail,15
2,wholesale,7

JOIN: A.id = B.id
Операция: max B.amount
Группировка: B.kind
"""
        self._solve(text, "{'retail': 15, 'wholesale': 7}")

    def test_missing_join_key_returns_needs_input(self) -> None:
        text = """Задание №3. Объедините две таблицы.
Таблица A:
id
1

Таблица B:
id,amount
1,10

Операция: sum B.amount
"""
        result = solve_text(text, exam="approved2027")
        self.assertEqual(result.status, "needs_input")
        self.assertTrue(any("ключ" in item.lower() for item in result.missing))

    def test_empty_join_result_returns_needs_input(self) -> None:
        text = """Задание №3. Соедините таблицы по ключам.
Таблица A:
id
5

Таблица B:
id,amount
1,10

JOIN: A.id = B.id
Агрегат: sum B.amount
"""
        result = solve_text(text, exam="approved2027")
        self.assertEqual(result.status, "needs_input")
        self.assertTrue(result.missing)


if __name__ == "__main__":
    unittest.main()
