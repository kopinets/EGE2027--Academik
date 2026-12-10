from __future__ import annotations

import unittest
from pathlib import Path

from ege2027.core import verify_code
from ege2027.engine import solve_text


DATA = Path(__file__).resolve().parents[1] / "data" / "variant_IN2510301"


class Variant301AvailableAssetsTests(unittest.TestCase):
    def test_task3_theatre_three_table_ods(self) -> None:
        path = DATA / "Копия - 3-1.ods"
        self.assertTrue(path.is_file(), f"Missing fixture: {path}")
        result = solve_text(
            "В базе данных Театр из трёх связанных таблиц найдите сумму за детские "
            "билеты на драмы М.А. Булгакова, проданные по тарифу утреннего или "
            "вечернего спектакля летнего сезона.",
            task=3,
            exam="approved2027",
            data_file=str(path),
        )
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, "11400")
        self.assertTrue(result.code_verified)

    def test_task10_fathers_and_children_odt(self) -> None:
        path = DATA / "Копия - 10.odt"
        self.assertTrue(path.is_file(), f"Missing fixture: {path}")
        result = solve_text(
            "С помощью текстового редактора определите, сколько раз встречается "
            "отдельное слово «да» в тексте глав IX и XIV романа И.С. Тургенева "
            "«Отцы и дети». Слова, соединённые дефисом, учитывать не следует.",
            task=10,
            exam="approved2027",
            data_file=str(path),
        )
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 10)
        ok, detail = verify_code(result.code, str(result.answer))
        self.assertTrue(ok, detail)


if __name__ == "__main__":
    unittest.main()
