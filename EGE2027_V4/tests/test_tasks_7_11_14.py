import unittest
from ege2027.engine import solve_text, demo_task7, demo_task11
from ege2027.solvers_714 import solve_task7_audio, solve_task7_image_saving
from ege2027.core import safe_integer_expression

class Task7Tests(unittest.TestCase):
    def test_fipi_2027_audio(self):
        r=demo_task7()
        self.assertEqual(r.answer,18375)
        self.assertEqual(r.status,"solved")

    def test_128khz_audio_variant(self):
        r=solve_task7_audio(128000,16,208,2,"Кбайт","ceil")
        self.assertEqual(r.answer,104000)

    def test_mono_22050_8bit_48sec(self):
        r=solve_task7_audio(22050,8,48,1,"Кбайт","ceil")
        self.assertEqual(r.answer,1034)

    def test_audio_text_parser(self):
        text="Стерео, частота дискретизации 32 000 Гц, глубина 16 бит, длительность 2 минуты 27 секунд. Найдите минимальный объём в Кбайт."
        self.assertEqual(solve_text(text,7, exam="approved2027").answer,18375)

    def test_image_saving_variant(self):
        r=solve_task7_image_saving(1024,768,30,800,600,28,100,"Кбайт","floor")
        self.assertEqual(r.answer,123937)

    def test_image_saving_text_parser(self):
        text="Каждая фотография — изображение 1024×768 пикселей, палитра из 2**30 цветов. Повторно сохраняют 800×600 пикселей и глубиной цвета 28 бит. Сколько Кбайт экономится при передаче 100 фотографий? Укажите целую часть."
        self.assertEqual(solve_text(text,7, exam="approved2027").answer,123937)

class Task11Tests(unittest.TestCase):
    def test_fipi_2027_max_alphabet(self):
        r=demo_task11()
        self.assertEqual(r.answer,8)
        self.assertEqual(r.parameters["bits"],3)

    def test_parse_fipi_2027(self):
        text=("Серийный номер состоит из 157 символов. Для хранения 12 450 серийных номеров "
              "отведено не более 955 Кбайт. Определите максимально возможную мощность алфавита.")
        self.assertEqual(solve_text(text,11, exam="approved2027").answer,8)

    def test_direct_storage_199(self):
        text=("Идентификатор содержит 289 символов и десятичные цифры и символы из "
              "1015-символьного специального алфавита. Для хранения 524 288 идентификаторов "
              "нужно определить объём памяти в Мбайт.")
        self.assertEqual(solve_text(text,11, exam="approved2027").answer,199)

    def test_min_alphabet_8193(self):
        text=("Серийный номер состоит из 208 символов. Для хранения 1 918 947 серийных номеров "
              "отведено не менее 634 710 Кбайт памяти. Определите минимально возможную мощность алфавита.")
        r=solve_text(text,11, exam="approved2027")
        self.assertEqual(r.answer,8193)

    def test_generated_code_matches_answer(self):
        r=demo_task11()
        self.assertIn("print(answer)",r.code)
        self.assertNotRegex(r.code,r"(?m)^\s*\d+\s*\|")
        self.assertIn("Вывод учебного кода", " ".join(r.checks))

class Task14Tests(unittest.TestCase):
    def test_fipi_variant_1_unknown_digit(self):
        text=("Операнды арифметического выражения записаны в системе счисления с основанием 22. "
              "27x98876_{22} + 26x51_{22} + 711x5_{22}. В записи чисел переменной x обозначена неизвестная цифра. "
              "Определите наименьшее x, при котором значение выражения делится на 21, и вычислите частное.")
        self.assertEqual(solve_text(text,14, exam="approved2027").answer,276296118)

    def test_fipi_variant_2_count_zeroes(self):
        text=("Значение арифметического выражения 3*3125**8 + 2*625**7 - 4*625**6 + "
              "3*125**5 - 2*25**4 - 2025 записали в системе счисления с основанием 25. "
              "Сколько значащих нулей содержится в этой записи?")
        self.assertEqual(solve_text(text,14, exam="approved2027").answer,10)

    def test_fipi_variant_3_search_x(self):
        text=("Значение арифметического выражения 7**170 + 7**100 - x, где x — целое положительное число, "
              "не превышающее 2030, записали в 7-ричной системе счисления. Определите наибольшее x, "
              "при котором в записи содержится ровно 71 нуль.")
        self.assertEqual(solve_text(text,14, exam="approved2027").answer,2029)

    def test_user_base27_even_greater_than_9(self):
        text=("Значение арифметического выражения 2*2187**567+729**566-2*243**565+81**564-2*27**563-6561 "
              "записали в системе счисления с основанием 27. Определите количество цифр с чётным числовым значением, превышающим 9.")
        self.assertEqual(solve_text(text,14, exam="approved2027").answer,940)

    def test_user_base27_greater_than_12(self):
        text=("Значение арифметического выражения 3 * 27**10 + 2 * 9**15 - 5 * 3**20 "
              "записали в 27-ричной системе счисления. Сколько цифр имеют значение больше 12?")
        self.assertEqual(solve_text(text,14, exam="approved2027").answer,3)

    def test_user_base16_greater_than_9(self):
        text=("Значение арифметического выражения 4 * 256**2024 + 3 * 64**2023 - 2 * 16**2022 + 7 "
              "записали в системе счисления с основанием 16. Сколько цифр имеют значение больше 9?")
        self.assertEqual(solve_text(text,14, exam="approved2027").answer,1013)

    def test_unknown_base_example(self):
        text="Операнды записаны в системе счисления с основанием b: 530_b + 5204_b + 119_b. Найдите наименьшее основание b, при котором сумма кратна 43."
        self.assertEqual(solve_text(text,14, exam="approved2027").answer,15)

    def test_malformed_lost_exponents_is_not_guessed(self):
        text="Значение арифметического выражения 3⋅2710+2⋅915−5⋅320 записали в системе счисления с основанием 25. Сколько нулей?"
        r=solve_text(text,14, exam="approved2027")
        self.assertEqual(r.status,"needs_input")

    def test_safe_evaluator_rejects_calls(self):
        with self.assertRaises(ValueError):
            safe_integer_expression("__import__('os').system('whoami')")

    def test_code_has_no_prefix_line_numbers(self):
        text="Значение арифметического выражения 3*27**10 + 2*9**15 - 5*3**20 записали в 27-ричной системе счисления. Сколько цифр больше 12?"
        r=solve_text(text,14, exam="approved2027")
        self.assertNotRegex(r.code,r"(?m)^\s*\d+\s*\|")
        self.assertTrue(any("Вывод учебного кода" in c for c in r.checks))
        compile(r.code,"<copied-solution>","exec")

if __name__=="__main__":unittest.main()
