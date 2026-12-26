"""Regression tests for packet image transfer and minimum serial length."""
import unittest

from ege2027.model import SolutionStatus
from ege2027.solvers_714 import parse_task7, parse_task11


class Task7PacketTransferTests(unittest.TestCase):
    def test_variant_packet_transfer_parses_palette_and_packet_size(self):
        text = (
            "Прибор автоматической фиксации нарушений правил дорожного движения "
            "делает цветные фотографии размером 1195 на 1024 пикселей, используя "
            "палитру из 1568 цветов. Снимки сохраняются в памяти камеры, "
            "группируются в пакеты по 367 шт., затем передаются в центр обработки "
            "информации со скоростью передачи данных 17 094 834 бит/с. "
            "Сколько минут требуется для передачи одного полного пакета фотографий? "
            "В ответе запишите только целую часть полученного числа."
        )
        result = parse_task7(text)
        self.assertEqual(result.status, SolutionStatus.SOLVED, result.warnings)
        self.assertEqual(result.operation, "packet_image_transfer_minutes")
        self.assertEqual(result.parameters["width"], 1195)
        self.assertEqual(result.parameters["height"], 1024)
        self.assertEqual(result.parameters["color_count"], 1568)
        self.assertEqual(result.parameters["depth_bits"], 11)
        self.assertEqual(result.parameters["images_per_packet"], 367)
        self.assertEqual(result.parameters["speed_bps"], 17094834)
        self.assertEqual(result.answer, 4)
        self.assertTrue(result.code_verified)

    def test_palette_depth_is_derived_for_non_power_of_two_color_count(self):
        result = parse_task7(
            "Изображение 20 на 20 пикселей использует палитру из 1568 цветов."
        )
        self.assertEqual(result.status, SolutionStatus.SOLVED)
        self.assertEqual(result.parameters["depth_bits"], 11)


class Task11SerialLengthTests(unittest.TestCase):
    def test_variant_serial_length_extracts_all_alphabet_components(self):
        text = (
            "На предприятии каждой изготовленной детали присваивают серийный номер, "
            "содержащий десятичные цифры, латинские буквы (строчные) и символы "
            "из 14170-символьного специального алфавита. В базе данных для хранения "
            "каждого серийного номера отведено одинаковое и минимально возможное "
            "число байт. При этом используется посимвольное кодирование серийных "
            "номеров, все символы кодируются одинаковым и минимально возможным "
            "числом бит. Известно, что 156 314 серийных номеров занимают более "
            "16 Мбайт памяти. Определите минимально возможную длину серийного номера."
        )
        result = parse_task11(text)
        self.assertEqual(result.status, SolutionStatus.SOLVED, result.warnings)
        self.assertEqual(result.operation, "minimum_serial_length")
        self.assertEqual(result.parameters["alphabet_components"], {
            "decimal_digits": 10,
            "latin_letters": 26,
            "special_symbols": 14170,
        })
        self.assertEqual(result.parameters["alphabet_size"], 14206)
        self.assertEqual(result.parameters["records"], 156314)
        self.assertEqual(result.parameters["memory_limit_bytes"], 16 * 1024 * 1024)
        self.assertEqual(result.parameters["depth_bits_per_character"], 14)
        self.assertEqual(result.answer, 62)
        self.assertTrue(result.code_verified)


if __name__ == "__main__":
    unittest.main()
