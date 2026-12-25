"""Regression tests for three-table theatre workbook processing."""
import unittest
from unittest.mock import patch

from ege2027.model import SolutionStatus
from ege2027.task3_file_loader import relations_from_workbook
from ege2027.task3_pipeline import solve_task3_from_text, solve_theater_variant


WORKBOOK = {
    "Продажа билетов": [
        [
            "ID операции", "Дата покупки", "Время покупки", "Код спектакля",
            "ID тарифа", "Дата спектакля",
            "Количество купленных билетов для взрослых (без льгот)",
            "Количество купленных льготных билетов для взрослых",
            "Количество купленных детских билетов",
        ],
        [1, "2025-06-01", "09:00", 501, 1, "2025-06-10", 0, 0, 2],
        [2, "2025-06-02", "10:00", 502, 2, "2025-06-11", 0, 0, 3],
        [3, "2025-06-03", "11:00", 503, 3, "2025-06-12", 0, 0, 5],
    ],
    "Цены": [
        [
            "ID тарифа", "Название тарифа",
            "Стоимость билета для взрослого (без льгот) руб.",
            "Стоимость льготного билета для взрослого руб.",
            "Стоимость детского билета руб.",
        ],
        [1, "Утренний летний сезон", 700, 500, 200],
        [2, "Вечерний летний сезон", 800, 600, 250],
        [3, "Утренний зимний сезон", 650, 450, 100],
    ],
    "Спектакли": [
        ["Код спектакля", "Название", "Автор", "Режиссёр", "Жанр"],
        [501, "Пьеса А", "М.А. Булгаков", "Режиссёр 1", "Драма"],
        [502, "Пьеса Б", "Михаил Афанасьевич Булгаков", "Режиссёр 2", "Драматический"],
        [503, "Пьеса В", "М.А. Булгаков", "Режиссёр 3", "Драма"],
    ],
}


class ThreeTableTheatreJoinTests(unittest.TestCase):
    def test_workbook_loader_keeps_three_relations(self):
        tables = relations_from_workbook(WORKBOOK)
        self.assertEqual(len(tables), 3)
        self.assertEqual(set(tables), {"продажа билетов", "цены", "спектакли"})

    def test_two_key_joins_and_theatre_filters(self):
        tables = relations_from_workbook(WORKBOOK)
        result = solve_theater_variant(tables)
        self.assertEqual(result.status, SolutionStatus.SOLVED, result.warnings)
        self.assertEqual(result.answer, "1150")
        self.assertEqual(len(result.parameters["joins"]), 2)
        self.assertEqual(result.parameters["matching_rows"], 2)
        self.assertTrue(result.code_verified)

    def test_task3_file_route_selects_three_table_handler(self):
        text = (
            "Задание выполняется по базе данных «Театр», состоящей из трёх "
            "связанных таблиц. Определите сумму выручки за детские билеты "
            "на все драмы М.А. Булгакова по утреннему или вечернему тарифу "
            "летнего сезона."
        )
        with patch("ege2027.task3_pipeline.read_workbook", return_value=WORKBOOK):
            result = solve_task3_from_text(text, "theatre.ods")
        self.assertEqual(result.status, SolutionStatus.SOLVED, result.warnings)
        self.assertEqual(result.parameters["source_tables"]["prices"], "Цены")

    def test_official_in2510301_answer_11400_on_three_table_fixture(self):
        workbook = {
            "Продажа билетов": [
                [
                    "ID операции", "Дата покупки", "Время покупки", "Код спектакля",
                    "ID тарифа", "Дата спектакля",
                    "Количество купленных билетов для взрослых (без льгот)",
                    "Количество купленных льготных билетов для взрослых",
                    "Количество купленных детских билетов",
                ],
                [1, "2025-06-01", "09:00", 501, 1, "2025-06-10", 0, 0, 20],
            ],
            "Цены": [
                [
                    "ID тарифа", "Название тарифа",
                    "Стоимость билета для взрослого (без льгот) руб.",
                    "Стоимость льготного билета для взрослого руб.",
                    "Стоимость детского билета руб.",
                ],
                [1, "Утренний летний сезон", 700, 500, 570],
            ],
            "Спектакли": [
                ["Код спектакля", "Название", "Автор", "Режиссёр", "Жанр"],
                [501, "Пьеса А", "М.А. Булгаков", "Режиссёр 1", "Драма"],
            ],
        }
        result = solve_theater_variant(relations_from_workbook(workbook))
        self.assertEqual(result.status, SolutionStatus.SOLVED, result.warnings)
        self.assertEqual(result.answer, "11400")
        self.assertTrue(result.code_verified)


if __name__ == "__main__":
    unittest.main()
