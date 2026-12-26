from __future__ import annotations

import time
import unittest
from pathlib import Path

from ege2027.engine import detect_task, solve_text
from ege2027.task26_ecommerce import (
    solve_task26_ecommerce_text,
    verify_task26_ecommerce_bruteforce,
)

CONDITION = (
    "Задание №26. Интернет-магазин. Для каждого месяца 2024 года рассчитайте "
    "чистую выручку: сумма платежей S за вычетом комиссии банка "
    "(C=0 — оплата картой, комиссия 1.6%; C=1 — QR-оплата, комиссия 0.7%). "
    "Зарплата равна максимуму R процентов от чистой выручки и минимальной суммы K. "
    "Найдите месяц с максимальной зарплатой, последнего клиента, оплатившего картой "
    "(C=0) в этом месяце, и максимальную сумму зарплат за три последовательных месяца. "
    "Выведите ID клиента и целую часть трёхмесячной суммы."
)


class Task26EcommerceTests(unittest.TestCase):
    def test_seven_transaction_example(self):
        sample = (
            "3 7 10000\n"
            "100 1 01.01.2024 09:00:00 100000 0\n"
            "101 2 02.01.2024 12:00:00 200000 1\n"
            "102 3 03.02.2024 10:00:00 400000 0\n"
            "103 4 04.02.2024 12:00:00 200000 0\n"
            "104 5 05.03.2024 14:00:00 1000000 1\n"
            "105 6 06.03.2024 16:00:00 1000000 0\n"
            "106 7 07.03.2024 18:00:00 500000 0\n"
        )
        result = solve_task26_ecommerce_text(sample)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, "7 101782")
        self.assertEqual(result.parameters["max_salary_month"], 3)
        self.assertEqual(result.parameters["last_card_transaction_id"], 106)
        self.assertEqual(result.parameters["maximum_three_month_window_start"], 1)
        self.assertTrue(verify_task26_ecommerce_bruteforce(sample, "7 101782"))

    def test_malformed_header_count_returns_needs_input_via_engine(self):
        sample = "3 2 10000\n1 11 01.01.2024 09:00:00 10000 0\n"
        result = solve_task26_ecommerce_text(sample)
        self.assertEqual(result.status, "needs_input")
        self.assertIsNone(result.answer)

    def test_condition_is_detected_and_routed(self):
        from ege2027.engine import classify_task_ir
        ir = classify_task_ir(CONDITION, exam="approved2027")
        self.assertEqual(ir.task_number, 26)
        self.assertEqual(ir.subtype, "internet_shop_monthly_salary")
        self.assertEqual(detect_task(CONDITION, exam="approved2027"), 26)

    def test_original_two_month_qr_wording_is_not_misclassified_as_custom(self):
        official_wording = (
            "Задание №26. Интернет-магазин. Для расчёта чистой выручки вычтите "
            "комиссию: карта C=0 — 1.6%, QR C=1 — 0.7%. Зарплата равна максимуму "
            "процента от чистой выручки и минимальной суммы K. Найдите последнюю "
            "QR-транзакцию месяца с максимальной зарплатой и максимум за два соседних месяца."
        )
        from ege2027.engine import classify_task_ir
        ir = classify_task_ir(official_wording, exam="approved2027")
        self.assertNotEqual(ir.subtype, "internet_shop_monthly_salary")

    def test_empty_journal_returns_needs_input(self):
        result = solve_task26_ecommerce_text("")
        self.assertEqual(result.status, "needs_input")
        self.assertIsNone(result.answer)
        self.assertTrue(result.warnings)

    def test_all_qr_in_maximum_month_returns_needs_input(self):
        sample = (
            "3 1 10000\n"
            "100 20 01.01.2024 09:00:00 1000000 1\n"
        )
        result = solve_task26_ecommerce_text(sample)
        self.assertEqual(result.status, "needs_input")
        self.assertIsNone(result.answer)
        self.assertIn("нет ни одной оплаты картой", result.warnings[0])

    def test_all_card_month_is_supported(self):
        sample = (
            "3 1 10000\n"
            "100 42 01.01.2024 09:00:00 1000000 0\n"
        )
        result = solve_task26_ecommerce_text(sample)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, "42 49520")
        self.assertTrue(verify_task26_ecommerce_bruteforce(sample, "42 49520"))

    def test_equal_timestamp_uses_greater_client_id(self):
        sample = (
            "3 3 10000\n"
            "2000 100 01.01.2024 12:00:00 1000000 0\n"
            "1000 200 01.01.2024 12:00:00 1000000 0\n"
            "3000 300 01.02.2024 12:00:00 1000 1\n"
        )
        result = solve_task26_ecommerce_text(sample)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, "200 79040")
        self.assertEqual(result.parameters["last_card_client_id"], 200)
        self.assertTrue(verify_task26_ecommerce_bruteforce(sample, "200 79040"))

    def test_real_file_answer_and_runtime(self):
        root = Path(__file__).resolve().parents[1]
        data_file = root / "data" / "Faily_IN11" / "26.txt"
        self.assertTrue(data_file.is_file(), data_file)
        started = time.perf_counter()
        result = solve_text(CONDITION, task=26, data_file=str(data_file), exam="approved2027")
        elapsed = time.perf_counter() - started
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, "863596 7729359")
        self.assertEqual(result.parameters["max_salary_month"], 12)
        self.assertEqual(result.parameters["last_card_transaction_id"], 592672)
        self.assertEqual(result.parameters["maximum_three_month_window_start"], 1)
        self.assertLess(elapsed, 10.0)


if __name__ == "__main__":
    unittest.main()
