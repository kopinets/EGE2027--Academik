import unittest
from ege2027.engine import solve_text, render_solution, demo_task7, demo_task11, demo_task14, demo_task14_zeros, demo_task14_search_x
from ege2027.solvers_714 import solve_task7_image, solve_task7_image_saving
from ege2027.core import verify_code


class Task7ExpandedTests(unittest.TestCase):
    def test_fipi_audio_answer_and_code(self):
        r = demo_task7()
        self.assertEqual(r.answer, 18375)
        self.assertTrue(verify_code(r.code, r.answer)[0])

    def test_mono_audio_ru_synonyms(self):
        text = "Запись монофоническая, частота дискретизации 22 050 Гц, глубина 8 разрядов, длительность 48 секунд. Найдите минимальное количество Кбайт."
        r = solve_text(text, 7, exam="approved2027")
        self.assertEqual(r.answer, 1034)

    def test_image_color_count_and_megabytes(self):
        r = solve_task7_image(1920, 1080, color_count=256, unit="Мбайт", rounding="ceil")
        self.assertEqual(r.answer, 2)
        self.assertTrue(verify_code(r.code, r.answer)[0])
        self.assertIn("answer = (total_bits + 8388608 - 1) // 8388608", r.code)

    def test_image_saving_code_respects_unit(self):
        r = solve_task7_image_saving(1024, 768, 30, 800, 600, 28, 100, "Мбайт", "floor")
        self.assertEqual(r.answer, 121)
        self.assertTrue(verify_code(r.code, r.answer)[0])
        self.assertIn("saved_bits // 8388608", r.code)

    def test_web_variant_50_snapshots_traffic_saving(self):
        text = (
            "Каждый снимок — растровое изображение 1600×768 пикселей и палитра из 2^30 цветов. "
            "После повторной оцифровки размер 640×240 пикселей, глубина цвета 24 бит. "
            "Определите экономию трафика при передаче 50 снимков. Укажите целую часть в Кбайт."
        )
        r = solve_text(text, 7, exam="approved2027")
        self.assertEqual(r.status, "solved")
        self.assertEqual(r.parameters["images"], 50)
        self.assertEqual(r.answer, 202500)
        self.assertTrue(verify_code(r.code, r.answer)[0])

    def test_tex_braces_palette_and_snapshot_count(self):
        text = (
            "Каждый снимок — растровое изображение 1600×768 пикселей с палитрой 2^{30} цветов. "
            "После повторной оцифровки используется размер 640×240 пикселей и глубина 24 бита. "
            "Сколько Кбайт экономится при передаче 50 снимков? Укажите целую часть."
        )
        r = solve_text(text, 7, exam="approved2027")
        self.assertEqual(r.status, "solved")
        self.assertEqual(r.answer, 202500)
        self.assertEqual(r.parameters["images"], 50)
        self.assertTrue(verify_code(r.code, r.answer)[0])

    def test_image_transfer_time(self):
        text = (
            "По каналу связи со скоростью 1 024 000 бит/с передаётся файл с растровым изображением "
            "размером 480×480 пикселей, палитра из 2^{16} цветов. "
            "Сколько секунд потребуется для передачи? Найдите наименьшее целое число секунд."
        )
        r = solve_text(text, 7, exam="approved2027")
        self.assertEqual(r.status, "solved")
        self.assertEqual(r.answer, 4)
        self.assertEqual(r.parameters["file_bits"], 3686400)
        self.assertTrue(verify_code(r.code, r.answer)[0])


class Task11ExpandedTests(unittest.TestCase):
    def test_original_user_wording_alphabet(self):
        text = ("Идентификатор содержит 289 символов и только десятичные цифры и символы "
                "из 1015-символьного специального алфавита. Для хранения 524 288 идентификаторов "
                "нужно определить общий объём памяти в Мбайт.")
        r = solve_text(text, 11, exam="approved2027")
        self.assertEqual(r.answer, 199)

    def test_strict_less_than_differs_from_at_most(self):
        at_most = "Серийный номер состоит из 8 символов. Для хранения 1 серийного номера отведено не более 2 байт. Найдите максимальную мощность алфавита."
        strictly_less = "Серийный номер состоит из 8 символов. Для хранения 1 серийного номера отведено менее 2 байт. Найдите максимальную мощность алфавита."
        self.assertEqual(solve_text(at_most, 11, exam="approved2027").answer, 4)
        self.assertEqual(solve_text(strictly_less, 11, exam="approved2027").answer, 2)

    def test_strict_greater_lower_bound(self):
        text = "Серийный номер состоит из 8 символов. Для хранения 1 серийного номера требуется более 2 байт. Найдите минимальную мощность алфавита."
        self.assertEqual(solve_text(text, 11, exam="approved2027").answer, 5)

    def test_missing_min_or_max_requests_clarification(self):
        text = "Серийный номер состоит из 157 символов. Для хранения 12450 номеров отведено не более 955 Кбайт. Определите мощность алфавита."
        r = solve_text(text, 11, exam="approved2027")
        self.assertEqual(r.status, "needs_input")
        self.assertIn("минимальная или максимальная", " ".join(r.missing))

    def test_all_task11_demo_code(self):
        for r in (demo_task11(), solve_text(
            "Серийный номер состоит из 208 символов. Для хранения 1 918 947 серийных номеров "
            "отведено не менее 634 710 Кбайт памяти. Определите минимально возможную мощность алфавита.", 11, exam="approved2027")):
            self.assertEqual(r.status, "solved")
            self.assertTrue(verify_code(r.code, r.answer)[0])
            self.assertNotRegex(r.code, r"(?m)^\s*\d+\s*\|")

    def test_direct_storage_code_uses_compact_bit_length(self):
        r = solve_text(
            "В алфавите 10 цифр и 1015 дополнительных символов. Каждый идентификатор содержит "
            "289 символов. Хранится 524288 идентификаторов. Определите объём памяти в Мбайт.", 11, exam="approved2027")
        self.assertEqual(r.answer, 199)
        self.assertIn("bits = (alphabet - 1).bit_length()", r.code)
        self.assertTrue(verify_code(r.code, r.answer)[0])


class Task14ExpandedTests(unittest.TestCase):
    def test_superscript_expression(self):
        text = "Значение арифметического выражения 3·27¹⁰ + 2·9¹⁵ − 5·3²⁰ записали в 27-ричной системе счисления. Сколько цифр больше 12?"
        r = solve_text(text, 14, exam="approved2027")
        self.assertEqual(r.answer, 3)
        self.assertTrue(verify_code(r.code, r.answer)[0])

    def test_all_official_demo14_variants(self):
        for r, expected in ((demo_task14(exam="approved2027"), 276296118), (demo_task14_zeros(exam="approved2027"), 10), (demo_task14_search_x(exam="approved2027"), 2029)):
            self.assertEqual(r.status, "solved")
            self.assertEqual(r.answer, expected)
            self.assertTrue(verify_code(r.code, r.answer)[0])

    def test_user_two_examples(self):
        a = "Значение арифметического выражения 2*2187**567+729**566-2*243**565+81**564-2*27**563-6561 записали в системе счисления с основанием 27. Определите количество цифр с чётным числовым значением, превышающим 9."
        b = "Значение арифметического выражения 4 * 256**2024 + 3 * 64**2023 - 2 * 16**2022 + 7 записали в системе счисления с основанием 16. Определите, сколько цифр больше 9."
        for text, expected in ((a, 940), (b, 1013)):
            r = solve_text(text, 14, exam="approved2027")
            self.assertEqual(r.answer, expected)
            self.assertTrue(verify_code(r.code, expected)[0])

    def test_console_render_has_copyable_unprefixed_code(self):
        r = solve_text("Значение арифметического выражения 3*27**10 + 2*9**15 - 5*3**20 записали в 27-ричной системе. Сколько цифр больше 12?", 14, exam="approved2027")
        rendered = render_solution(r)
        self.assertIn("НАЧАЛО КОДА", rendered)
        self.assertNotIn("```", rendered)
        self.assertNotRegex(r.code, r"(?m)^\s*\d+\s*\|")
        self.assertIn("number, digit = divmod(number, base)", r.code)
        self.assertNotIn("if number == 0:", r.code)
        compile(r.code, "<copied-code>", "exec")


if __name__ == "__main__":
    unittest.main()
