import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from ege2027.catalog import CATALOG
from ege2027.engine import detect_task, solve_text
from ege2027.solvers_v3 import solve_task13_ip_mask, solve_task10_odt


class FinalFipiNumberingTests(unittest.TestCase):
    def test_task13_is_ip_and_mask_not_number_executor(self):
        text = "Сеть задана IP-адресом узла 95.106.135.150 и маской 255.255.255.0. Найдите IP-адрес сети и сумму октетов."
        self.assertEqual(detect_task(text), 13)
        result = solve_text(text, 13)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 336)
        self.assertEqual(result.parameters["network"], "95.106.135.0")

    def test_task13_rejects_non_contiguous_mask(self):
        with self.assertRaises(ValueError):
            solve_task13_ip_mask("192.168.1.10", "255.0.255.0")

    def test_task23_is_add_swap_executor(self):
        text = "Исполнитель преобразует число на экране. Команды: Прибавь 1 и Поменяй местами цифры десятков и единиц, если десятки меньше единиц. Сколько программ при исходном числе 100 приводят к числу 141?"
        self.assertEqual(detect_task(text), 23)
        result = solve_text(text, 23)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 16)

    def test_task23_exact_fipi_demo_wording(self):
        text = "Исполнитель преобразует число на экране. Сколько существует программ, для которых при исходном числе 100 результатом является число 141?"
        result = solve_text(text, 23)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 16)

    def test_task23_simple_wording_from_100_to_141(self):
        text = "Исполнитель. Сколько программ переводят 100 в 141?"
        result = solve_text(text, 23)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 16)

    def test_task10_detected_as_odt_word_count(self):
        text = "В файле Поединок.odt найдите количество отдельного слова и в главе II."
        self.assertEqual(detect_task(text), 10)
        result = solve_text(text, 10)
        self.assertEqual(result.status, "needs_input")
        self.assertIn("ODT", " ".join(result.missing))

    def test_task10_odt_reader_counts_standalone_word_in_chapter_ii(self):
        xml = '''<?xml version="1.0" encoding="UTF-8"?>
        <office:document-content
          xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
          xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">
          <office:body><office:text>
            <text:h>ГЛАВА I</text:h><text:p>и и до начала.</text:p>
            <text:h>ГЛАВА II</text:h>
            <text:p>И слово и книга.</text:p>
            <text:p>синий<text:s/>и<text:s/>большой</text:p>
            <text:p>иное и, и.</text:p>
            <text:h>ГЛАВА III</text:h><text:p>и и и после главы.</text:p>
          </office:text></office:body>
        </office:document-content>'''
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "demo_10.odt"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("mimetype", "application/vnd.oasis.opendocument.text")
                archive.writestr("content.xml", xml)
            result = solve_text("Найдите количество отдельного слова и в главе II романа.", 10, str(path))
            self.assertEqual(result.status, "solved")
            self.assertEqual(result.answer, 5)
            self.assertIn("content.xml", result.code)
            executed = subprocess.run([sys.executable, "-c", result.code], cwd=tmp,
                                      capture_output=True, text=True, check=True)
            self.assertEqual(executed.stdout.strip(), "5")

    def test_task10_code_does_not_count_letter_inside_words(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "doc.odt"
            xml = '''<office:document-content xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0" xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0"><office:body><office:text><text:h>ГЛАВА II</text:h><text:p>история и идея</text:p><text:h>ГЛАВА III</text:h></office:text></office:body></office:document-content>'''
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("content.xml", xml)
            result = solve_task10_odt(str(path))
            self.assertEqual(result.answer, 1)

    def test_catalog_uses_final_task_numbers(self):
        self.assertIn("ODT", CATALOG[10][0])
        self.assertIn("маска", CATALOG[13][0].lower())
        self.assertIn("Прибавь 1", CATALOG[23][0])


if __name__ == "__main__":
    unittest.main()
