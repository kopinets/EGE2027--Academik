from __future__ import annotations

import unittest
from pathlib import Path

from ege2027.engine import solve_text
from ege2027.ioformats import read_odt_paragraphs, read_workbook


DATA = Path(__file__).resolve().parents[1] / "data" / "variant_IN2510301"


class Variant301AssetAuditTests(unittest.TestCase):
    def test_task3_attached_ods_is_not_the_theatre_database(self) -> None:
        path = DATA / "Копия - 3-1.ods"
        self.assertTrue(path.is_file(), f"Missing fixture: {path}")
        workbook = read_workbook(path)
        # The official IN2510301 task 3 expects a Theatre database. This
        # attached workbook is a different retail inventory dataset.
        self.assertEqual(
            set(workbook),
            {"Движение_товаров", "Товар", "Магазин"},
        )
        result = solve_text(
            "В файле приведён фрагмент базы данных Театр из трёх связанных таблиц. "
            "Определите выручку за детские билеты на драмы М.А. Булгакова, "
            "проданные по тарифу утреннего или вечернего спектакля летнего сезона.",
            task=3,
            exam="approved2027",
            data_file=str(path),
        )
        self.assertEqual(result.status, "needs_input")
        self.assertTrue(
            any("Не удалось однозначно определить три таблицы" in warning for warning in result.warnings),
            ascii(result.warnings),
        )

    def test_task10_attached_odt_is_war_and_peace_not_fathers_and_children(self) -> None:
        path = DATA / "Копия - 10.odt"
        self.assertTrue(path.is_file(), f"Missing fixture: {path}")
        paragraphs = read_odt_paragraphs(path)
        self.assertGreater(len(paragraphs), 2)
        self.assertEqual(paragraphs[0], "Лев Николаевич Толстой")
        self.assertEqual(paragraphs[1], "ВОЙНА И МИР")
        result = solve_text(
            "С помощью текстового редактора определите, сколько раз встречается "
            "отдельное слово «Да» или «да» в тексте глав IX и XIV романа "
            "И.С. Тургенева «Отцы и дети». Слова, соединённые дефисом, учитывать не следует.",
            task=10,
            exam="approved2027",
            data_file=str(path),
        )
        self.assertEqual(result.status, "needs_input")
        self.assertTrue(
            any("не подтверждены все идентификаторы" in warning.lower() for warning in result.warnings),
            ascii(result.warnings),
        )


if __name__ == "__main__":
    unittest.main()
