"""Regression tests for approved2027, legacy2026 and perspective maps."""
import os
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from ege2027.catalog import CATALOG
from ege2027.engine import detect_task, solve_text
from ege2027.solvers_v3 import solve_task13_ip_mask, solve_task27_particles


class FinalFipiNumberingTests(unittest.TestCase):
    def test_perspective_task10_is_ipv4_network_mask(self):
        text = "Задание №10. Сеть задана IP-адресом узла 95.106.135.150 и маской 255.255.255.0. Найдите сумму октетов адреса сети."
        self.assertEqual(detect_task(text, exam="perspective"), 10)
        result = solve_text(text, 10, exam="perspective")
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.task, 10)
        self.assertEqual(result.answer, 336)
        self.assertEqual(result.parameters["network"], "95.106.135.0")

    def test_perspective_task12_routes_to_turing_structured_input(self):
        text = "Задание №12. Выполните машину Тьюринга по таблице переходов и исходной ленте."
        self.assertEqual(detect_task(text, exam="perspective"), 12)
        result = solve_text(text, 12, exam="perspective")
        self.assertEqual(result.status, "needs_input")
        self.assertEqual(result.family, "turing_machine")
        self.assertTrue(any("таблиц" in item.lower() for item in result.missing))

    def test_perspective_task13_is_number_executor(self):
        text = "Задание №13. Исполнитель преобразует число: Прибавь 1; Поменяй местами цифры десятков и единиц, если десятки меньше единиц. Сколько программ переводят 100 в 141?"
        self.assertEqual(detect_task(text, exam="perspective"), 13)
        result = solve_text(text, 13, exam="perspective")
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.task, 13)
        self.assertEqual(result.answer, 16)

    def test_perspective_task23_is_weighted_dag_shortest_path_not_approved_executor(self):
        text = "Задание №23. Найдите кратчайший путь во взвешенном ориентированном ациклическом графе из файла."
        self.assertEqual(detect_task(text, exam="perspective"), 23)
        result = solve_text(text, 23, exam="perspective")
        self.assertEqual(result.status, "unsupported")
        self.assertEqual(result.family, "weighted_dag")

    def test_approved2027_routes_text_search_editor_ipv4_and_executor(self):
        odt = solve_text("Задание №10. В ODT-файле найти отдельное слово «и» в главе II.", 10, exam="approved2027")
        self.assertEqual(odt.status, "needs_input")
        self.assertEqual(odt.family, "document_text")
        editor = solve_text("Задание №12. Редактор: ПОКА нашлось(00) ЗАМЕНИТЬ(00, 1).", 12, exam="approved2027")
        self.assertEqual(editor.status, "needs_input")
        self.assertEqual(editor.family, "string_editor")
        ip = solve_text("Задание №13. IP-адрес узла 95.106.135.150, маска 255.255.255.0. Найдите адрес сети.", 13, exam="approved2027")
        self.assertEqual(ip.status, "solved")
        self.assertEqual(ip.answer, 336)
        executor = solve_text("Задание №23. Исполнитель: Прибавь 1 и Поменяй местами цифры десятков и единиц. Сколько программ переводят 100 в 141?", 23, exam="approved2027")
        self.assertEqual(executor.status, "solved")
        self.assertEqual(executor.answer, 16)
        sorting = solve_text("Задание №26. Обработайте файл целочисленной последовательности с сортировкой.", 26, exam="approved2027")
        self.assertEqual(sorting.status, "needs_input")
        self.assertEqual(sorting.family, "integer_file_processing")
        self.assertIn("TXT-файл", " ".join(sorting.missing))

    def test_legacy_task10_remains_odt_word_count(self):
        text = "Задание №10. В файле Поединок.odt найдите количество отдельного слова и в главе II."
        self.assertEqual(detect_task(text, exam="legacy2026"), 10)
        result = solve_text(text, 10, exam="legacy2026")
        self.assertEqual(result.status, "needs_input")
        self.assertIn("ODT", " ".join(result.missing))

    def test_legacy_task12_remains_string_editor(self):
        text = "Задание №12. Редактор: ПОКА нашлось(00) ЗАМЕНИТЬ(00, 1)."
        self.assertEqual(detect_task(text, exam="legacy2026"), 12)
        result = solve_text(text, 12, exam="legacy2026")
        self.assertEqual(result.status, "needs_input")
        self.assertIn("Начальная строка", " ".join(result.missing))

    def test_legacy_task13_remains_ipv4(self):
        text = "Задание №13. Сеть задана IP-адресом узла 95.106.135.150 и маской 255.255.255.0. Определите адрес сети."
        result = solve_text(text, 13, exam="legacy2026")
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 336)

    def test_legacy_task23_remains_number_executor(self):
        text = "Задание №23. Исполнитель: Прибавь 1 и Поменяй местами цифры десятков и единиц. Сколько программ переводят 100 в 141?"
        result = solve_text(text, 23, exam="legacy2026")
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 16)

    def test_cross_map_markers_require_explicit_correction(self):
        text = "Задание №10. Сеть задана IP-адресом 95.106.135.150 и маской 255.255.255.0."
        result = solve_text(text, 10, exam="approved2027")
        self.assertEqual(result.status, "needs_input")
        self.assertEqual(result.operation, "exam_map_conflict")

    def test_legacy_odt_reader_counts_only_standalone_word_in_chapter_ii(self):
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
            for exam in ("approved2027", "legacy2026"):
                with self.subTest(exam=exam):
                    result = solve_text(
                        "Задание №10. Найдите количество отдельного слова и в главе II романа.",
                        10, str(path), exam=exam,
                    )
                    self.assertEqual(result.status, "solved")
                    self.assertEqual(result.answer, 5)
                    self.assertIn("chapters = {", result.code)
                    self.assertIn("И слово и книга.", result.code)
                    env = os.environ.copy()
                    env["PYTHONUTF8"] = "1"
                    env["PYTHONIOENCODING"] = "utf-8"
                    executed = subprocess.run(
                        [sys.executable, "-c", result.code], cwd=tmp,
                        capture_output=True, text=True, encoding="utf-8",
                        errors="replace", env=env, check=True,
                    )
                    self.assertEqual(executed.stdout.strip(), "5")

    def test_legacy_ip_mask_rejects_non_contiguous_mask(self):
        with self.assertRaises(ValueError):
            solve_task13_ip_mask("192.168.1.10", "255.0.255.0")

    def test_catalog_exposes_approved2027_content(self):
        self.assertIn("поиск", CATALOG[10][0].lower())
        self.assertIn("исполнител", CATALOG[12][0].lower())
        self.assertIn("IPv4", CATALOG[13][0])
        self.assertIn("исполнител", CATALOG[23][0].lower())
        self.assertIn("сортиров", CATALOG[26][0].lower())

    def test_legacy_task27_does_not_use_2027_one_line_solver(self):
        text = "Задание №27. Кластеризация частиц по кинетической энергии."
        result = solve_text(text, 27, exam="legacy2026")
        self.assertEqual(result.status, "unsupported")
        self.assertEqual(result.operation, "legacy_two_line_output")

    def test_task27_answer_and_generated_code_use_one_line(self):
        rows = [
            ["0", "0", "1", "0", "2", "II"],
            ["3", "4", "2", "0", "2", "II"],
            ["1", "0", "3", "0", "2", "II"],
        ]
        result = solve_task27_particles(rows, k=1, radius=10.0, feature="II")
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, "50000 40000")
        self.assertNotIn("\n", result.answer)
        output = subprocess.run(
            [sys.executable, "-c", result.code],
            capture_output=True, text=True, check=True,
        )
        self.assertEqual(output.stdout.strip(), "50000 40000")


if __name__ == "__main__":
    unittest.main()
