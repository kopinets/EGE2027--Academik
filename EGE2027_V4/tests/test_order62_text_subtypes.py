from __future__ import annotations

import unittest

from ege2027.engine import solve_text


class Order62TextSubtypeTests(unittest.TestCase):
    def test_task1_missing_7x7_matrix_is_needs_input(self):
        result = solve_text("Задание №1. Определите соответствие вершин E и F по матрице 7×7 из Части 1.", 1)
        self.assertEqual(result.status, "needs_input")
        self.assertIsNone(result.answer)

    def test_task2_missing_three_truth_table_rows_is_needs_input(self):
        text = (
            "Задание №2. F = x ∨ (y → z) ∧ ¬(w ≡ x). "
            "Определите порядок w,x,y,z по фрагменту таблицы из трёх строк."
        )
        result = solve_text(text, 2)
        self.assertEqual(result.status, "needs_input")
        self.assertIsNone(result.answer)

    def test_task4_minimum_fano_additional_code_lengths(self):
        text = (
            "Задание №4. По условию Фано известны коды: "
            "Белый=0, Зелёный=11101, Синий=110, Чёрный=10. "
            "Найдите минимальную сумму длин кодов Жёлтый, Фиолетовый и Красный."
        )
        result = solve_text(text, 4)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 15)
        self.assertEqual(result.parameters["additional_count"], 3)

    def test_task5_new_conditional_ternary_transform(self):
        text = (
            "Задание №5. Натуральное N записывают в троичной системе. "
            "Для чётного N слева приписывают 1. Для нечётного N слева приписывают 10, "
            "а справа приписывают 1. Полученную запись переводят в десятичную систему. "
            "Найдите максимальное N, при котором R минимально и строго больше 337."
        )
        result = solve_text(text, 5)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 96)
        self.assertEqual(result.parameters["result_R"], 339)
        self.assertTrue(result.parameters["verified"])

    def test_task6_turtle_area_not_perimeter(self):
        text = (
            "Задание №6. Черепаха выполняет программу: Повтори 11 "
            "[Вперёд 97 Направо 45]. Найдите целую часть площади фигуры."
        )
        result = solve_text(text, 6)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 45430)
        self.assertEqual(result.parameters["unique_edges"], 8)

    def test_task7_maximum_number_of_image_files_in_packet(self):
        text = (
            "Задание №7. Сколько растровых изображений можно поместить в пакет файлов, "
            "если каждое изображение имеет размер 720×647 пикселей и палитру 45332 цвета, "
            "скорость передачи равна 2838131 бит/с, а время передачи не более 5 минут?"
        )
        result = solve_text(text, 7)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 114)
        self.assertEqual(result.parameters["bits_per_pixel"], 16)

    def test_task8_four_digit_hex_count(self):
        text = (
            "Задание №8. Сколько существует четырёхзначных чисел в шестнадцатеричной "
            "системе, содержащих не более одной цифры B, причём нечётная шестнадцатеричная "
            "цифра не может стоять рядом с B?"
        )
        result = solve_text(text, 8)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 52466)
        self.assertTrue(result.parameters["odd_digit_adjacent_to_B_forbidden"])

    def test_task11_maximum_serial_length(self):
        text = (
            "Задание №11. Серийный номер составляется из 10 десятичных цифр, "
            "52 латинских букв и 8238 специальных символов, всего 8300 символов. "
            "Хранится 3452 номера, для них выделено не более 131 Кбайт памяти. "
            "Найдите максимальную длину серийного номера."
        )
        result = solve_text(text, 11)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 21)
        self.assertEqual(result.parameters["alphabet_size"], 8300)

    def test_task12_turing_machine_without_part_one_table_is_needs_input(self):
        text = (
            "Задание №12. По программе машины Тьюринга из Части 1 получен результат 1028. "
            "Найдите минимальное исходное число в десятичной системе."
        )
        result = solve_text(text, 12, exam="perspective")
        self.assertEqual(result.status, "needs_input")
        self.assertIsNone(result.answer)
        self.assertTrue(result.missing)

    def test_task13_largest_ipv4_mask_for_broadcast(self):
        text = (
            "Задание №13. Узел имеет IP-адрес 67.136.13.128, "
            "широковещательный адрес сети — 67.136.13.255. "
            "Найдите наибольшую маску подсети и сумму её октетов."
        )
        result = solve_text(text, 13)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 893)
        self.assertEqual(result.parameters["prefix"], 25)
        self.assertEqual(result.parameters["mask"], "255.255.255.128")

    def test_task14_sum_base25_digits_with_value_at_most_nine(self):
        text = (
            "Задание №14. Число 3·625^183 + 4·125^170 + 3·25^146 + "
            "2·5^167 + 125 записали в 25-ричной системе. "
            "Найдите сумму цифр записи, значения которых не превосходят 9."
        )
        result = solve_text(text, 14)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 15)
        self.assertIn("не превышающие 9", result.warnings[0])

    def test_task15_maximum_tautology_parameter(self):
        text = (
            "Задание №15. Найдите максимальное целое A, при котором для всех "
            "натуральных x и y выражение (3x+2y>A) ∨ (y<x) ∨ (x<9648) "
            "тождественно истинно."
        )
        result = solve_text(text, 15)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 48239)

    def test_task16_step_two_recurrence_ratio(self):
        text = (
            "Задание №16. F(n)=n при n<30; F(n)=4·F(n−2) при n≥30. "
            "Вычислите (F(874231)−17·F(874225))/F(874221)."
        )
        result = solve_text(text, 16)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 752)

    def _single_heap_condition(self):
        return (
            "Игра с одной кучей. В куче лежит S камней, S>18. "
            "За ход можно убрать 5 камней (S−5) или разделить количество на 3 "
            "с округлением вниз (⌊S/3⌋). Игра завершается, когда S≤18."
        )

    def test_task19_vanya_first_move_after_any_petya_move(self):
        text = (
            "Задание №19. " + self._single_heap_condition()
            + " После любого первого хода Пети Ваня должен выиграть своим первым ходом. "
              "Найдите максимальное S."
        )
        result = solve_text(text, 19)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 61)
        self.assertEqual(result.parameters["candidate_values"], [57, 58, 59, 60, 61])
        self.assertFalse(any(value <= 18 for value in (56 - 5, 56 // 3)))
        self.assertFalse(result.parameters["candidate_values"][-1] >= 62)

    def test_task20_petya_second_own_move_not_first(self):
        text = (
            "Задание №20. " + self._single_heap_condition()
            + " Петя не выигрывает первым ходом, но может гарантировать победу "
              "своим вторым собственным ходом независимо от игры Вани. "
              "Найдите минимальное и максимальное S."
        )
        result = solve_text(text, 20)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, [62, 185])
        self.assertEqual(
            result.parameters["candidate_values"],
            [62, 63, 64, 65, 66, 171, 172, 173, 174, 175, 176, 177, 178, 179, 180, 181, 182, 183, 184, 185],
        )

    def test_task21_vanya_first_or_second_own_move_not_guaranteed_first(self):
        text = (
            "Задание №21. " + self._single_heap_condition()
            + " Ваня должен гарантировать победу не позднее своего второго собственного хода "
              "при любой игре Пети, но не может гарантировать победу первым своим ходом. "
              "Найдите минимальное S."
        )
        result = solve_text(text, 21)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 67)
        self.assertEqual(result.parameters["candidate_values"], [67, 68, 69, 70, 71, 186, 187, 188, 189, 190])

    def test_task23_count_programs_plus_one_and_plus_last_digit(self):
        text = (
            "Задание №23. Исполнитель преобразует число командами +1 и "
            "+последняя цифра числа. Вторая команда запрещена, если последняя цифра равна 0. "
            "Сколько программ переводят число 12 в число 26?"
        )
        result = solve_text(text, 23)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, 59)

    def test_task25_first_five_composites_by_distinct_prime_divisor_sum(self):
        text = (
            "Задание №25. Найдите первые пять составных чисел n<13 943 274 065 "
            "по убыванию, содержащих цифру 6, для которых M — сумма различных "
            "простых делителей числа — больше 7 000 000. Выведите n и M."
        )
        result = solve_text(text, 25)
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(
            result.answer.splitlines(),
            [
                "13943274062 20091522",
                "13943274061 10275155",
                "13943274046 536279786",
                "13943274036 8359421",
                "13943274026 11958277",
            ],
        )
        self.assertTrue(result.checks)

if __name__ == "__main__":
    unittest.main()
