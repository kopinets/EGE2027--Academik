from __future__ import annotations

import unittest

from ege2027.engine import solve_text
from ege2027.order62_text_solvers import (
    solve_task4_minimum_extra_fano,
    verify_task5_threshold,
    verify_task6_turtle_area,
    verify_task7_file_package,
    verify_task8_hex_count,
    verify_task11_max_serial_length,
    verify_task13_mask_from_broadcast,
    verify_task14_sum_digits_le_9,
    verify_task15_tautology_maximum,
    verify_task16_step_two_ratio,
    verify_task19_21_single_heap,
    verify_task23_add_last_digit_programs,
    solve_task25_prime_divisor_sum,
    verify_task25_divisor_results,
)

TURTLE_AREA_TEXT = "Черепаха: Повтори 11 [Вперёд 97 Направо 45]. Найдите площадь фигуры."


class Order62TextBoundaryTests(unittest.TestCase):
    def test_task4_kraft_boundary_is_exact(self):
        fixed = {"Белый": "0", "Зелёный": "11101", "Синий": "110", "Чёрный": "10"}
        result = solve_task4_minimum_extra_fano(fixed, 3)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 15)
        remaining_kraft = 1 - sum(2 ** (-len(code)) for code in fixed.values())
        self.assertAlmostEqual(remaining_kraft, 3 / 32)
        self.assertEqual(sum(2 ** -5 for _ in range(3)), remaining_kraft)

    def test_order62_verifiers_accept_boundary_and_reject_adjacent_wrong_answers(self):
        cases = [
            ("task5", verify_task5_threshold(337, 96, 339), not verify_task5_threshold(337, 96, 338)),
            ("task6", verify_task6_turtle_area(TURTLE_AREA_TEXT, 45430), not verify_task6_turtle_area(TURTLE_AREA_TEXT, 45431)),
            ("task7", verify_task7_file_package(720, 647, 45332, 2838131, 300, 114), not verify_task7_file_package(720, 647, 45332, 2838131, 300, 115)),
            ("task8", verify_task8_hex_count(52466), not verify_task8_hex_count(52467)),
            ("task11", verify_task11_max_serial_length(8300, 3452, 131, 21), not verify_task11_max_serial_length(8300, 3452, 131, 22)),
            ("task13", verify_task13_mask_from_broadcast("67.136.13.128", "67.136.13.255", 25, 893), not verify_task13_mask_from_broadcast("67.136.13.128", "67.136.13.255", 26, 893)),
            ("task14", verify_task14_sum_digits_le_9(15), not verify_task14_sum_digits_le_9(16)),
            ("task15", verify_task15_tautology_maximum(48239), not verify_task15_tautology_maximum(48240)),
            ("task16", verify_task16_step_two_ratio(752), not verify_task16_step_two_ratio(753)),
            ("task19", verify_task19_21_single_heap(19, 61), not verify_task19_21_single_heap(19, 56) and not verify_task19_21_single_heap(19, 62)),
            ("task20", verify_task19_21_single_heap(20, [62, 185]), not verify_task19_21_single_heap(20, [67, 190])),
            ("task21", verify_task19_21_single_heap(21, 67), not verify_task19_21_single_heap(21, 62)),
            ("task23", verify_task23_add_last_digit_programs(12, 26, 59), not verify_task23_add_last_digit_programs(12, 26, 58)),
        ]
        for name, accepts, rejects in cases:
            with self.subTest(task=name):
                self.assertTrue(accepts)
                self.assertTrue(rejects)

    def test_task25_small_range_matches_independent_trial_division(self):
        expected = [(996, 88), (986, 48), (976, 63), (969, 39), (968, 13)]
        result = solve_task25_prime_divisor_sum(1000, 5, 5)
        self.assertEqual(result.status, "solved", result.warnings)
        rows = [tuple(map(int, line.split())) for line in result.answer.splitlines()]
        self.assertEqual(rows, expected)
        independent = []
        for number in range(999, 1, -1):
            if "6" not in str(number):
                continue
            remaining = number
            factors = []
            divisor = 2
            while divisor * divisor <= remaining:
                if remaining % divisor == 0:
                    factors.append(divisor)
                    while remaining % divisor == 0:
                        remaining //= divisor
                divisor += 1
            if remaining > 1:
                factors.append(remaining)
            if factors and sum(factors) > 5:
                independent.append((number, sum(factors)))
                if len(independent) == 5:
                    break
        self.assertEqual(independent, expected)
        self.assertTrue(verify_task25_divisor_results(1000, 5, expected))

    def test_incomplete_conditions_never_return_solved_for_order62_subtypes(self):
        tasks = (4, 5, 6, 7, 8, 11, 13, 14, 15, 16, 19, 20, 21, 23, 25)
        for task in tasks:
            with self.subTest(task=task):
                result = solve_text(f"Задание №{task}. Условие неполное; исходных данных нет.", task)
                self.assertIn(result.status, {"needs_input", "unsupported"})


if __name__ == "__main__":
    unittest.main()
