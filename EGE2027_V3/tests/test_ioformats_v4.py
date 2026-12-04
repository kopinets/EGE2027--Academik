"""Регрессии чтения CSV/XLSX/ODS: точность, пустоты и пределы расширения."""
from __future__ import annotations

import tempfile
import unittest
import zipfile
from fractions import Fraction
from pathlib import Path

from ege2027.ioformats import read_workbook, read_workbook_safe


MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PACKAGE = "http://schemas.openxmlformats.org/package/2006/relationships"
TABLE = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
OFFICE = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"
TEXT = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"


class CsvHardeningTests(unittest.TestCase):
    def test_cp1251_semicolon_and_empty_cells(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "таблица.csv"
            path.write_bytes("Название;Значение;Пусто\nтест;123;\nстрока;456;\n".encode("cp1251"))
            rows = read_workbook(path)["Лист1"]
            self.assertEqual(rows[0], ["Название", "Значение", "Пусто"])
            self.assertEqual(rows[1], ["тест", 123, None])
            self.assertEqual(rows.cell_addresses["B2"], 123)

    def test_decimal_comma_is_normalized_only_with_non_comma_delimiter(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "decimal.csv"
            path.write_text('"A;B\n"1,5";2,25\n', encoding="utf-8")
            rows = read_workbook(path)["Лист1"]
            self.assertEqual(rows[1], [Fraction(3, 2), Fraction(9, 4)])

    def test_three_digit_comma_suffix_is_not_assumed_decimal(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "ambiguous.csv"
            path.write_text("A;B\n1,234;2\n", encoding="utf-8")
            rows = read_workbook(path)["Лист1"]
            self.assertEqual(rows[1][0], "1,234")

    def test_csv_keeps_decimal_with_comma_delimiter_as_separate_columns(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "comma.csv"
            path.write_text("A,B\n1,5\n", encoding="utf-8")
            rows = read_workbook(path)["Лист1"]
            self.assertEqual(rows[1], [1, 5])


class XlsxHardeningTests(unittest.TestCase):
    def _create_xlsx(self, path: Path) -> None:
        workbook = f'<workbook xmlns="{MAIN}" xmlns:r="{REL}"><sheets><sheet name="Данные" sheetId="1" r:id="rId1"/></sheets></workbook>'
        rels = f'<Relationships xmlns="{PACKAGE}"><Relationship Id="rId1" Type="{REL}/worksheet" Target="worksheets/sheet1.xml"/></Relationships>'
        shared = f'<sst xmlns="{MAIN}"><si><t>shared value</t></si></sst>'
        sheet = f'''<worksheet xmlns="{MAIN}"><dimension ref="A1:XFD1048576"/><sheetData>
        <row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="inlineStr"><is><t>inline value</t></is></c><c r="C1" t="b"><v>1</v></c><c r="D1" t="e"><v>#N/A</v></c></row>
        <row r="2"><c r="A2"><f>1+2</f><v>3</v></c><c r="C2" t="str"><v>cached text</v></c><c r="D2"><v>900719925474099312345</v></c></row>
        <row r="3"><c r="A3"><v>2.5</v></c></row></sheetData><mergeCells count="1"><mergeCell ref="B2:C3"/></mergeCells></worksheet>'''
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("xl/workbook.xml", workbook)
            archive.writestr("xl/_rels/workbook.xml.rels", rels)
            archive.writestr("xl/sharedStrings.xml", shared)
            archive.writestr("xl/worksheets/sheet1.xml", sheet)

    def test_types_formula_cache_exact_numbers_merge_and_dimension(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "book.xlsx"
            self._create_xlsx(path)
            rows = read_workbook(path)["Данные"]
            self.assertEqual(rows[0], ["shared value", "inline value", True, "#ERROR:#N/A"])
            self.assertEqual(rows[1][0], 3)
            self.assertEqual(rows[1][2], None)
            self.assertEqual(rows[1][3], 900719925474099312345)
            self.assertEqual(rows[2][0], Fraction(5, 2))
            self.assertEqual(rows.formulas["A2"], "1+2")
            self.assertIn("B2:C3", rows.merged_ranges)
            self.assertIsNone(rows[2][1])
            self.assertEqual(rows.dimension, "A1:XFD1048576")
            self.assertEqual(len(rows), 3)

    def test_missing_part_returns_error_without_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.xlsx"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("xl/workbook.xml", "<workbook/>")
            result = read_workbook_safe(path)
            self.assertEqual(result.status, "error")
            self.assertIn("структура XLSX не поддержана", result.error)


class OdsHardeningTests(unittest.TestCase):
    def _create_ods(self, path: Path) -> None:
        content = f'''<office:document-content xmlns:office="{OFFICE}" xmlns:table="{TABLE}" xmlns:text="{TEXT}">
        <office:body><office:spreadsheet><table:table table:name="Лист 1">
        <table:table-row><table:table-cell table:number-columns-repeated="1"/><table:table-cell office:value-type="float" office:value="1.25"/><table:table-cell office:value-type="string"><text:p>text</text:p></table:table-cell><table:table-cell table:number-columns-repeated="1000000"/></table:table-row>
        <table:table-row table:number-rows-repeated="2"><table:table-cell office:value-type="boolean" office:boolean-value="true"/></table:table-row>
        </table:table></office:spreadsheet></office:body></office:document-content>'''
        with zipfile.ZipFile(path, "w") as archive:
            archive.writestr("content.xml", content)

    def test_repeated_trailing_empty_columns_are_trimmed_and_interior_blank_kept(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "book.ods"
            self._create_ods(path)
            rows = read_workbook(path)["Лист 1"]
            self.assertEqual(rows[0], [None, Fraction(5, 4), "text"])
            self.assertEqual(rows[1], [True, None, None])
            self.assertEqual(rows[2], [True, None, None])

    def test_repeated_nonempty_ods_cells_are_capped(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "too_wide.ods"
            content = f'<office:document-content xmlns:office="{OFFICE}" xmlns:table="{TABLE}"><office:body><office:spreadsheet><table:table table:name="Data"><table:table-row><table:table-cell table:number-columns-repeated="1000001" office:value-type="float" office:value="1"/></table:table-row></table:table></office:spreadsheet></office:body></office:document-content>'
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("content.xml", content)
            result = read_workbook_safe(path)
            self.assertEqual(result.status, "error")
            self.assertIn("лимит", result.error)

    def test_damaged_archive_is_an_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "broken.ods"
            path.write_text("not a zip", encoding="utf-8")
            result = read_workbook_safe(path)
            self.assertEqual(result.status, "error")
            self.assertIn("повреждён", result.error)


if __name__ == "__main__":
    unittest.main()
