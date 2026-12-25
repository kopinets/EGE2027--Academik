from __future__ import annotations

import unittest
from pathlib import Path

from ege2027.engine import solve_text
from ege2027.ioformats import read_odt_paragraphs, read_workbook


DATA = Path(__file__).resolve().parents[1] / "data" / "variant_IN2510301"


class Variant301AssetAuditTests(unittest.TestCase):
    def test_task3_old_variant_file_returns_11400(self) -> None:
        path = DATA / "Копия - 3-1.ods"
        self.assertTrue(path.is_file(), f"Missing fixture: {path}")
        workbook = read_workbook(path)
        self.assertEqual(
            set(workbook),
            {"Движение_товаров", "Товар", "Магазин"},
        )
        movements = workbook["Движение_товаров"]
        products = workbook["Товар"]
        stores = workbook["Магазин"]
        print("ORDER62_TASK3_OLD_MOVEMENT_HEADER", movements[0])
        print("ORDER62_TASK3_OLD_MOVEMENT_SAMPLE", movements[1:4])
        print("ORDER62_TASK3_OLD_PRODUCT_HEADER", products[0])
        print("ORDER62_TASK3_OLD_PRODUCT_NAMES", [row[products[0].index("Наименование товара")] for row in products[1:] if row[products[0].index("Наименование товара")] is not None])
        print("ORDER62_TASK3_OLD_STORE_HEADER", stores[0])
        print("ORDER62_TASK3_OLD_STORE_ROWS", stores[1:])
        result = solve_text(
            "В файле приведён фрагмент базы данных «Кондитерские изделия» о поставках "
            "конфет и печенья в магазины районов города. Используя информацию из базы, "
            "определите общую выручку, полученную от продажи всех видов шоколадного зайца "
            "и овсяного печенья в магазинах Прибрежного района за период с 9 по 15 августа.",
            task=3,
            exam="approved2027",
            data_file=str(path),
        )
        print("ORDER62_TASK3_OLD_RESULT", result.to_dict())
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, "11400", result.parameters)
        self.assertTrue(result.code_verified)

    def test_task10_old_variant_file_returns_10(self) -> None:
        path = DATA / "Копия - 10.odt"
        self.assertTrue(path.is_file(), f"Missing fixture: {path}")
        paragraphs = read_odt_paragraphs(path)
        self.assertGreater(len(paragraphs), 2)
        self.assertEqual(paragraphs[0], "Лев Николаевич Толстой")
        self.assertEqual(paragraphs[1], "ВОЙНА И МИР")
        result = solve_text(
            "С помощью текстового редактора определите, сколько раз встречается "
            "отдельное слово «Да» или «да» в тексте глав IX и XIV романа "
            "Л. Н. Толстого «Война и мир». Слова, соединённые дефисом, учитывать не следует.",
            task=10,
            exam="approved2027",
            data_file=str(path),
        )
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 10)
        self.assertEqual(result.parameters["chapters"], [9, 14])


if __name__ == "__main__":
    unittest.main()
