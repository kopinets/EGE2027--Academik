import unittest
from unittest.mock import patch

from ege2027.core import verify_code
from ege2027.task3_pipeline import solve_task3_from_text


class Task3WorkbookE2ETests(unittest.TestCase):
    def test_two_sheet_workbook_join_codegen_and_independent_check(self):
        sheets = {
            "Orders": [["id", "name"], [1, "A"], [2, "B"]],
            "Amounts": [["order_id", "amount"], [1, 10], [1, 5], [2, 20]],
        }
        condition = "JOIN: Orders.id = Amounts.order_id\nАгрегат: sum Amounts.amount"
        with patch("ege2027.task3_pipeline.read_workbook", return_value=sheets):
            result = solve_task3_from_text(condition, "orders.xlsx")
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, "35")
        self.assertTrue(result.code_verified)
        self.assertTrue(any("двойным перебором" in item for item in result.checks))
        self.assertEqual(result.parameters["source_file"], "orders.xlsx")
        ok, message = verify_code(result.code, "35")
        self.assertTrue(ok, message)

    def test_workbook_requires_exactly_two_sheets(self):
        with patch("ege2027.task3_pipeline.read_workbook", return_value={
            "Only": [["id", "value"], [1, 10]]
        }):
            result = solve_task3_from_text("JOIN: A.id = B.id\nАгрегат: sum B.value", "one.xlsx")
        self.assertEqual(result.status, "needs_input")
        self.assertIn("ровно два листа", result.warnings[0])

    def test_missing_sheet_relation_is_not_guessed(self):
        sheets = {
            "Left": [["id"], [1]],
            "Right": [["key", "amount"], [1, 10]],
        }
        with patch("ege2027.task3_pipeline.read_workbook", return_value=sheets):
            result = solve_task3_from_text("JOIN: A.id = B.id\nАгрегат: sum B.amount", "tables.ods")
        self.assertEqual(result.status, "needs_input")
        self.assertIn("имена таблиц", result.warnings[0].casefold())


if __name__ == "__main__":
    unittest.main()
