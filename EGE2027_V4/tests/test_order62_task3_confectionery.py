"""Order 62: real and synthetic tests for retail task 3."""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

from ege2027.task3_confectionery import solve_confectionery_variant
from ege2027.task3_pipeline import solve_task3_from_text
from ege2027.task3_relational import relation_from_rows

CONDITION = (
    "В файле приведён фрагмент базы данных «Кондитерские изделия» о поставках "
    "конфет и печенья в магазины районов города. Используя информацию из базы, "
    "определите общую выручку, полученную от продажи всех видов шоколадного зайца "
    "и овсяного печенья в магазинах Прибрежного района за период с 9 по 15 августа."
)


def _real_cli(project_root: Path) -> subprocess.CompletedProcess[str]:
    data_file = project_root / "data" / "Faily_IN11" / "3.ods"
    command = [
        sys.executable, str(project_root / "EGE2027.py"), "solve",
        "--task", "3", "--exam", "approved2027",
        "--text", CONDITION, "--file", str(data_file), "--plain",
    ]
    return subprocess.run(
        command, cwd=project_root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=45,
    )


class Order62Task3Tests(unittest.TestCase):
    def _tables(self):
        movement = relation_from_rows(
            "Move",
            ["Артикул", "Дата", "Тип операции", "Количество упаковок, шт", "ID магазина"],
            [
                [2, "08.08.2023", "Продажа", 3, "M1"],
                [2, "09.08.2023", "Продажа", 2, "M1"],
                [46, "15.08.2023", "Продажа", 3, "M2"],
                [47, "16.08.2023", "Продажа", 100, "M1"],
                [48, "09.08.2023", "Поступление", 10, "M2"],
                [3, "09.08.2023", "Продажа", 5, "M2"],
                [2, "09.08.2023", "Продажа", 7, "M3"],
            ],
        )
        products = relation_from_rows(
            "Goods",
            ["Цена за упаковку", "Наименование товара", "Артикул"],
            [
                [100, "Заяц шоколадный малый", 2],
                [300, "Заяц шоколадный большой", 3],
                [200, "Печенье овсяное", 46],
                [50, "Печенье овсяное с изюмом", 47],
                [40, "Печенье овсяное классическое", 48],
            ],
        )
        stores = relation_from_rows(
            "Shops",
            ["Район", "Адрес", "ID магазина"],
            [
                ["Прибрежный", "A", "M1"],
                ["Прибрежный", "B", "M2"],
                ["Центральный", "C", "M3"],
            ],
        )
        return {"move": movement, "goods": products, "shops": stores}

    def test_auto_keys_filters_and_inclusive_date_bounds(self):
        result = solve_confectionery_variant(self._tables())
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, "2300")
        self.assertTrue(result.code_verified)
        self.assertEqual(result.parameters["matched_rows"], 3)
        self.assertIn("Move.ID магазина = Shops.ID магазина", result.parameters["joins"])
        self.assertIn("Move.Артикул = Goods.Артикул", result.parameters["joins"])

    def test_ambiguous_schema_returns_needs_input(self):
        tables = self._tables()
        tables["second_move"] = tables["move"]
        result = solve_confectionery_variant(tables)
        self.assertEqual(result.status, "needs_input")
        self.assertIsNone(result.answer)

    def test_real_in2610201_ods_answer_cli_and_legacy_mismatch(self):
        project_root = Path(__file__).resolve().parents[1]
        data_file = project_root / "data" / "Faily_IN11" / "3.ods"
        self.assertTrue(data_file.is_file(), data_file)
        result = solve_task3_from_text(CONDITION, str(data_file))
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, "1115318")
        self.assertTrue(result.code_verified)
        self.assertEqual(result.parameters["filters"]["district"], "Прибрежный")
        self.assertEqual(result.parameters["matched_articles"], [2, 3, 46, 47, 48])

        old_file = project_root / "data" / "variant_IN2510301" / "Копия - 3-1.ods"
        self.assertTrue(old_file.is_file(), old_file)
        old_result = solve_task3_from_text(CONDITION, str(old_file))
        self.assertEqual(old_result.status, "needs_input", old_result.warnings)
        self.assertIsNone(old_result.answer)
        self.assertTrue(
            any("не найдено ни одной продажи" in warning.lower()
                for warning in old_result.warnings),
            old_result.warnings,
        )

        completed = _real_cli(project_root)
        self.assertEqual(completed.returncode, 0, completed.stdout + completed.stderr)
        self.assertIn("1115318", completed.stdout)


def test_real_cli_stdout_is_visible_in_ci(capsys):
    project_root = Path(__file__).resolve().parents[1]
    completed = _real_cli(project_root)
    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert "1115318" in completed.stdout
    with capsys.disabled():
        print("\nORDER62_TASK3_CLI_OUTPUT_BEGIN")
        print(completed.stdout.rstrip())
        print("ORDER62_TASK3_CLI_OUTPUT_END")


if __name__ == "__main__":
    unittest.main()
