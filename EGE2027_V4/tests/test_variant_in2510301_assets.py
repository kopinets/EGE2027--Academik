from __future__ import annotations

import unittest
from pathlib import Path

from ege2027.engine import solve_text
from ege2027.ioformats import read_odt_paragraphs, read_workbook


DATA = Path(__file__).resolve().parents[1] / "data" / "variant_IN2510301"


class Variant301AssetAuditTests(unittest.TestCase):
    def test_task3_old_variant_file_is_not_theatre_dataset(self) -> None:
        path = DATA / "Копия - 3-1.ods"
        self.assertTrue(path.is_file(), f"Missing fixture: {path}")
        workbook = read_workbook(path)
        self.assertEqual(
            set(workbook),
            {"Движение_товаров", "Товар", "Магазин"},
        )
        result = solve_text(
            "В файле приведён фрагмент базы данных «Театр» из трёх связанных таблиц: "
            "«Продажа билетов», «Цены» и «Спектакли». Определите общую сумму за детские "
            "билеты на драмы М.А. Булгакова по тарифу утреннего или вечернего спектакля "
            "летнего сезона.",
            task=3,
            exam="approved2027",
            data_file=str(path),
        )
        self.assertEqual(result.status, "needs_input", result.warnings)
        self.assertIsNone(result.answer)
        self.assertTrue(
            any("не удалось однозначно определить три таблицы" in warning.lower()
                for warning in result.warnings),
            result.warnings,
        )

    def test_task10_old_variant_file_is_not_turgenev_text(self) -> None:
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
        self.assertEqual(result.status, "needs_input", result.warnings)
        self.assertIsNone(result.answer)
        self.assertTrue(
            any("автор" in warning.lower() or "произвед" in warning.lower()
                for warning in result.warnings),
            result.warnings,
        )


if __name__ == "__main__":
    unittest.main()
