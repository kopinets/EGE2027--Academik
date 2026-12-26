from __future__ import annotations

import itertools
import os
import math
import tempfile
import zipfile
import unittest
from pathlib import Path

from ege2027.engine import detect_task, solve_text
from ege2027.core import verify_code
from ege2027.solvers_v3 import (
    parse_task8,
    solve_task9_five_numbers,
    solve_tasks19_21_game,
    solve_task22_processes,
    solve_weighted_dag_helper,
    parse_task27,
    solve_task27_file,
    solve_task24_longest_expression,
    solve_task25_mask,
    solve_task25_semiprimes,
    solve_task26_server_log,
    solve_task27_particles,
)


class Task2Tests(unittest.TestCase):
    def test_fipi_2027_truth_table_sample(self):
        text = """Миша заполнял таблицу истинности логической функции F
        ((x ≡ ¬y) → ¬(w → x)) ∨ ¬z, но успел заполнить лишь фрагмент.
        |   | 0 | 1 | 0 | 0 |
        | 0 |   | 1 | 0 | 0 |
        |   | 1 | 1 |   | 0 |"""
        result = solve_text(text, 2, exam="approved2027")
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, "yxzw")
        self.assertTrue(result.code.strip())
        self.assertIn("Вывод учебного кода", result.checks[-1])

    def test_ege_precedence_not_python_precedence(self):
        # In EGE, OR has higher priority than implication: (A OR B) -> C.
        from ege2027.solvers_v3 import _bool_expr, _eval_bool
        node = _bool_expr("A ∨ B → C")
        self.assertEqual(_eval_bool(node, {"A": 0, "B": 1, "C": 0}), 0)
        self.assertEqual(_eval_bool(node, {"A": 0, "B": 0, "C": 0}), 1)


class Task4Tests(unittest.TestCase):
    def test_fipi_2027_fano_sample(self):
        text = """По каналу связи используются буквы Б, К, Л, О, Н.
        Условие Фано. Известны коды: Б – 00, Н – 010, Л – 111.
        Найдите минимальную длину кодирования слова КОЛОБОК."""
        result = solve_text(text, 4, exam="approved2027")
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 17)

    def test_user_fano_example(self):
        text = """Известны кодовые слова: Т — 10, Я — 111.
        Минимально закодируйте слово ТЕМАТИКА по условию Фано."""
        result = solve_text(text, 4, exam="approved2027")
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 22)


class Task8Tests(unittest.TestCase):
    def test_russian_alphabet_order_with_yo(self):
        from ege2027.solvers_v3 import solve_task8_words
        result = solve_task8_words(list("АЁБ"), 2, set(), set(), even_index=False)
        self.assertEqual(result.parameters["alphabet"], ["А", "Б", "Ё"])
        self.assertEqual(result.parameters["word"], "АА")

    def test_fipi_word_index(self):
        text = """Все пятибуквенные слова, составленные из букв А, К, Ц, Е, Н, Т,
        записаны в алфавитном порядке и пронумерованы. Определите первое слово
        с чётным номером, которое не начинается с букв А, Е или К и при этом
        содержит в своей записи не менее одной буквы Т."""
        result = parse_task8(text)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 3914)
        self.assertEqual("".join(result.parameters["alphabet"]), "АЕКНТЦ")


class Task9Tests(unittest.TestCase):
    def test_five_numbers_rule_and_header(self):
        rows = [
            ["A", "B", "C", "D", "E"],
            [1, 2, 3, 4, 10],
            [1, 1, 2, 3, 9],
            [1, 2, 3, 4, 5],
        ]
        result = solve_task9_five_numbers(rows)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 2)
        self.assertIn("Вывод учебного кода", result.checks[-1])

    def test_large_integer_values_are_not_rounded_through_float(self):
        base = 10**30
        rows = [[
            str(base),
            str(base + 1),
            str(base + 2),
            str(base + 3),
            str(base + 100),
        ]]
        result = solve_task9_five_numbers(rows)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 1)

    def test_fractional_cells_are_not_silently_truncated(self):
        rows = [
            ["1.5", "2", "3", "4", "10"],
            ["1", "2", "3", "4", "10"],
        ]
        result = solve_task9_five_numbers(rows)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 1)

    def test_xlsx_file_route_without_external_libraries(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "task9.xlsx"
            ns_main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
            ns_rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
            workbook = ('<workbook xmlns="' + ns_main + '" xmlns:r="' + ns_rel + '">'
                        '<sheets><sheet name="Data" sheetId="1" r:id="rId1"/></sheets></workbook>')
            rels = ('<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" '
                    'Target="worksheets/sheet1.xml"/></Relationships>')
            header = ''.join('<c r="' + col + '1" t="inlineStr"><is><t>' + col + '</t></is></c>' for col in 'ABCDE')
            row2 = ''.join('<c r="' + col + '2"><v>' + str(value) + '</v></c>' for col, value in zip('ABCDE', [1, 2, 3, 4, 10]))
            row3 = ''.join('<c r="' + col + '3"><v>' + str(value) + '</v></c>' for col, value in zip('ABCDE', [1, 2, 3, 4, 5]))
            sheet = ('<worksheet xmlns="' + ns_main + '"><sheetData><row r="1">' + header + '</row>'
                     '<row r="2">' + row2 + '</row><row r="3">' + row3 + '</row></sheetData></worksheet>')
            with zipfile.ZipFile(path, "w") as zf:
                zf.writestr("xl/workbook.xml", workbook)
                zf.writestr("xl/_rels/workbook.xml.rels", rels)
                zf.writestr("xl/worksheets/sheet1.xml", sheet)
            result = solve_text("В каждой строке таблицы пять натуральных чисел. Найдите число строк по условию удвоенной суммы наибольшего и наименьшего числа.", 9, str(path), "Data", exam="approved2027")
            self.assertEqual(result.status, "solved")
            self.assertEqual(result.answer, 2)

    def test_csv_file_route(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "task9.csv"
            path.write_text("A;B;C;D;E\n1;2;3;4;10\n1;1;2;3;9\n1;2;3;4;5\n", encoding="utf-8")
            result = solve_text("В каждой строке пять натуральных чисел. Найдите количество строк.", 9, str(path), exam="approved2027")
            self.assertEqual(result.status, "solved")
            self.assertEqual(result.answer, 2)


class Task23ExecutorTests(unittest.TestCase):
    def test_fipi_2027_executor_sample_is_number_23(self):
        text = """Исполнитель преобразует число на экране. Команды: А. Прибавь 1.
        В. Поменяй местами цифры десятков и единиц, если десятки меньше единиц.
        Сколько программ при исходном числе 100 дают результатом число 141?"""
        result = solve_text(text, 23, exam="approved2027")
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.task, 23)
        self.assertEqual(result.answer, 16)


class Task15Tests(unittest.TestCase):
    def test_fipi_2027_parameter(self):
        text = """Пусть B = [70; 90]. Для какого наибольшего натурального A
        выражение ДЕЛ(x,A) ИЛИ ((x принадлежит B) -> НЕ ДЕЛ(x,22))
        истинно для любого положительного x?"""
        result = solve_text(text, 15, exam="approved2027")
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 88)


class Task16Tests(unittest.TestCase):
    def test_fipi_factorial_recurrence(self):
        text = """F(n)=1 при n=1; F(n)=n*F(n-1), если n>1.
        Чему равно значение выражения (F(3038)+5*F(3037))/F(3036)?"""
        result = solve_text(text, 16, exam="approved2027")
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 9241591)
        self.assertIn("for n in range", result.code)
        self.assertIn("//", result.code)


    def test_large_factorial_recurrence_uses_bounded_window(self):
        text = """F(n)=1 при n=1; F(n)=n*F(n-1), если n>1.
        Чему равно значение выражения F(20000)/F(19999)?"""
        result = solve_text(text, 16, exam="approved2027")
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 20000)
        self.assertEqual(result.parameters["memory_window"], 2)
        self.assertIn("del F[old_n]", result.code)
        ok, detail = verify_code(result.code, "20000")
        self.assertTrue(ok, detail)


class GameTests(unittest.TestCase):
    def test_fipi_2027_tasks_19_21(self):
        expected = {19: 29, 20: [28, 48], 21: 44}
        for task, answer in expected.items():
            with self.subTest(task=task):
                result = solve_tasks19_21_game(17, 1, 115, 4, 2, 133, task)
                self.assertEqual(result.status, "solved")
                self.assertEqual(result.answer, answer)
                self.assertIn("Вывод учебного кода", result.checks[-1])

    def test_auto_detect_follow_up_variants(self):
        self.assertEqual(detect_task("Для игры, описанной в задании 19, найдите два наименьших значения S.", exam="approved2027"), 20)
        self.assertEqual(detect_task("У Вани есть выигрышная стратегия первым или вторым своим ходом, но не первым.", exam="approved2027"), 21)
        self.assertEqual(detect_task("Известно, что Ваня выиграл своим первым ходом. Найдите S.", exam="approved2027"), 19)


class Task22Tests(unittest.TestCase):
    def test_missing_target_time_is_not_guessed(self):
        from ege2027.engine import solve_text
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "processes.csv"
            path.write_text("ID;duration;deps\n1;3;0\n", encoding="utf-8")
            result = solve_text("Вычислите число процессов, выполнявшихся параллельно.", 22, str(path), exam="approved2027")
            self.assertEqual(result.status, "needs_input")
            self.assertIn("Момент времени", result.missing[0])

    def test_fipi_sample_process_table(self):
        rows = [
            [1, 3, "0"], [2, 4, "1"], [3, 2, "2; 4"],
            [4, 5, "0"], [5, 8, "1; 4"], [6, 3, "1"],
        ]
        result = solve_task22_processes(rows, 7)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 2)
        self.assertIn("Вывод учебного кода", result.checks[-1])

    def test_auto_detect_2027_wording(self):
        text = "В файле процессы могут выполняться параллельно или последовательно. Определите число процессов на 7-й мс."
        self.assertEqual(detect_task(text, exam="approved2027"), 22)


class WeightedDagHelperTests(unittest.TestCase):
    def test_decimal_weights_do_not_round_below_integer(self):
        edges = [(1, 2, "0.1"), (2, 3, "0.2"), (3, 100, "2.7"), (1, 100, "3.0001")]
        result = solve_weighted_dag_helper(edges)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 3)
        self.assertIn("Decimal", result.code)
        self.assertIn("Вывод учебного кода", result.checks[-1])

    def test_weighted_dag_helper_sample(self):
        edges = [
            (100, 12, 1.0), (6, 7, 7.0), (6, 1, 1.0), (1, 7, 5.5),
            (7, 100, 2.0), (4, 100, 8.0), (1, 100, 12.0), (1, 4, 2.5),
        ]
        result = solve_weighted_dag_helper(edges)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, 7)
        self.assertIn("Вывод учебного кода", result.checks[-1])


class Task24Tests(unittest.TestCase):
    @staticmethod
    def brute(text: str) -> int:
        allowed = set("06789-*")
        best = 0
        for i in range(len(text)):
            for j in range(i + 1, len(text) + 1):
                part = text[i:j]
                if any(ch not in allowed for ch in part):
                    continue
                if not part or part[0] in "-*" or part[-1] in "-*":
                    continue
                if "--" in part or "**" in part or "-*" in part or "*-" in part:
                    continue
                # Каждый операнд — ноль либо число без ведущих нулей.
                pieces = re_split_ops(part)
                if all(piece == "0" or (piece and piece[0] in "6789" and piece.isdigit()) for piece in pieces):
                    best = max(best, len(part))
        return best

    @unittest.skipUnless(os.environ.get("RUN_SLOW_TESTS"), "slow Task24 exhaustive cross-check")
    def test_dfa_matches_bruteforce_for_all_short_strings(self):
        for length in range(1, 5):
            for chars in itertools.product("067-", repeat=length):
                text = "".join(chars)
                with self.subTest(text=text):
                    result = solve_task24_longest_expression(text)
                    self.assertEqual(result.answer, self.brute(text))

    @unittest.skipUnless(os.environ.get("RUN_SLOW_TESTS"), "slow Task24 exhaustive cross-check")
    def test_full_alphabet_exhaustive_length_four(self):
        for chars in itertools.product("06789-*", repeat=3):
            text = "".join(chars)
            with self.subTest(text=text):
                result = solve_task24_longest_expression(text)
                self.assertEqual(result.answer, self.brute(text))

    def test_edge_cases(self):
        cases = {"60": 2, "00": 1, "-0": 1, "0-0": 3, "-60": 2, "06": 1}
        for text, answer in cases.items():
            with self.subTest(text=text):
                self.assertEqual(solve_task24_longest_expression(text).answer, answer)


def re_split_ops(text: str) -> list[str]:
    import re
    return re.split(r"[-*]", text)


class Task25Tests(unittest.TestCase):
    def test_official_mask_example(self):
        result = solve_task25_mask("3?12?14*5", 1917, 10**10)
        expected = "\n".join([
            "351261495 183235", "3212614035 1675855", "3412614645 1780185",
            "3712414275 1936575", "3912414885 2040905",
        ])
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, expected)
        self.assertIn("Вывод учебного кода", result.checks[-1])

    def test_leading_star_mask(self):
        result = solve_task25_mask("*3", 3, 100)
        self.assertEqual(result.answer, "3 1\n33 11\n63 21\n93 31")
        self.assertIn("Вывод учебного кода", result.checks[-1])

    def test_official_semiprime_example(self):
        result = solve_task25_semiprimes(1_103_285_717, 5)
        expected = "\n".join([
            "1103299319 1693", "1103309477 1693", "1103322107 16187",
            "1103323021 1693", "1103328547 3169",
        ])
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, expected)
        self.assertIn("Вывод учебного кода", result.checks[-1])


class Task26Tests(unittest.TestCase):
    def test_fipi_sample_log(self):
        log = """8 140000
01:01:01 101 20000
03:03:03 202 110000
05:05:05 101 90000
07:07:07 303 62000
10:10:10 101 48000
15:15:15 202 12000
21:21:21 303 120000
23:23:23 404 134000"""
        result = solve_task26_server_log(log)
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, "303 220000")
        self.assertIn("Вывод учебного кода", result.checks[-1])


class Task27Tests(unittest.TestCase):
    def test_parameter_parser_requires_data_file_and_extracts_settings(self):
        text = "Частицы делятся на K=4 кластера; R=2,0. Для Q1 используйте признак II."
        result = parse_task27(text)
        self.assertEqual(result.status, "needs_input")
        self.assertEqual(result.parameters, {"K": 4, "R": 2.0, "feature": "II"})

    def test_ods_file_reader_for_task27(self):
        ns = {
            "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
            "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
            "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
        }
        rows_xml = []
        for base, x0 in [(1.0, 0.0), (4.0, 10.0), (7.0, 20.0), (10.0, 30.0)]:
            for j, extra in enumerate((0.0, 0.1, 0.2)):
                energy = base + extra
                vx = math.sqrt(2 * energy)
                values = [x0 + j, 0.0, vx, 0.0, 1.0, "II"]
                cells = []
                for value in values:
                    if isinstance(value, str):
                        cells.append(f'<table:table-cell office:value-type="string"><text:p>{value}</text:p></table:table-cell>')
                    else:
                        cells.append(f'<table:table-cell office:value-type="float" office:value="{value:.15g}"/>')
                rows_xml.append('<table:table-row>' + ''.join(cells) + '</table:table-row>')
        content = (
            '<office:document-content xmlns:office="' + ns["office"] + '" '
            'xmlns:table="' + ns["table"] + '" xmlns:text="' + ns["text"] + '">'
            '<office:body><office:spreadsheet><table:table table:name="Particles">'
            + ''.join(rows_xml) + '</table:table></office:spreadsheet></office:body></office:document-content>'
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "particles.ods"
            with zipfile.ZipFile(path, "w") as zf:
                zf.writestr("mimetype", "application/vnd.oasis.opendocument.spreadsheet", compress_type=zipfile.ZIP_STORED)
                zf.writestr("content.xml", content)
            result = solve_task27_file(str(path), k=4, radius=2.0, feature="II", sheet="Particles")
            self.assertEqual(result.status, "solved")
            self.assertEqual(result.answer, "20000 101000")

    def test_synthetic_four_cluster_dataset(self):
        rows = []
        for base_energy, base_x in [(0.5, 0), (4.5, 10), (8.5, 20), (12.5, 30)]:
            for j, delta in enumerate([0.0, 0.1, 0.2]):
                energy = base_energy + delta
                vx = (2 * energy) ** 0.5
                rows.append([base_x + j * 0.5, j * 0.2, vx, 0, 1, "II"])
        result = solve_task27_particles(rows, k=4, radius=2, feature="II")
        self.assertEqual(result.status, "solved")
        self.assertEqual(result.answer, "10770 126000")
        self.assertIn("Вывод учебного кода", result.checks[-1])


if __name__ == "__main__":
    unittest.main()
