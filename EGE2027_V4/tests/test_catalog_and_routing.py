import unittest
from ege2027.catalog import CATALOG
from ege2027.engine import solve_text


class CatalogTests(unittest.TestCase):
    def test_all_27_positions_are_listed(self):
        self.assertEqual(sorted(CATALOG), list(range(1, 28)))

    def test_statuses_are_explicit(self):
        self.assertEqual(
            set(CATALOG[n][1] for n in CATALOG),
            {"supported", "partial", "file_partial", "helper_only", "not_ready"},
        )

    def test_supported_approved2027_subset_includes_verified_tasks_16_and_18(self):
        supported = {number for number, (_, status) in CATALOG.items() if status == "supported"}
        self.assertEqual(supported, {1, 2, 3, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 18, 23, 24, 26})

    def test_manual_number_mismatch_is_reported(self):
        text = "Значение арифметического выражения 3*27**10 записали в 27-ричной системе. Сколько цифр больше 9?"
        result = solve_text(text, 11, exam="approved2027")
        self.assertEqual(result.status, "needs_input")
        self.assertEqual(result.operation, "task_number_mismatch")


if __name__ == "__main__":
    unittest.main()
