"""Регрессионные фикстуры ODS/XLSX/CSV для фазы 4."""
from __future__ import annotations

import tempfile
import unittest
import zipfile
from pathlib import Path

from ege2027.ioformats import read_workbook, read_workbook_safe


ODS_CONTENT = """<?xml version="1.0" encoding="UTF-8"?>
<office:document-content
 xmlns:office="urn:oasis:names:tc:opendocument:xmlns:office:1.0"
 xmlns:table="urn:oasis:names:tc:opendocument:xmlns:table:1.0"
 xmlns:text="urn:oasis:names:tc:opendocument:xmlns:text:1.0">
 <office:body><office:spreadsheet>
  <table:table table:name="Data">
   <table:table-row>
    <table:table-cell office:value-type="float" office:value="7"/>
    <table:table-cell table:number-columns-repeated="4"/>
   </table:table-row>
   <table:table-row table:number-rows-repeated="2">
    <table:table-cell office:value-type="string"><text:p>x</text:p></table:table-cell>
   </table:table-row>
  </table:table>
 </office:spreadsheet></office:body>
</office:document-content>
""".replace("xmlns:office", "xmlns:office")


def write_zip(path: Path, members: dict[str, str]) -> None:
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, content in members.items():
            archive.writestr(name, content)


def make_xlsx(path: Path) -> None:
    members = {
        "xl/workbook.xml": """<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
          xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
          <sheets><sheet name="Data" sheetId="1" r:id="rId1"/></sheets></workbook>""",
        "xl/_rels/workbook.xml.rels": """<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
          <Relationship Id="rId1" Type="worksheet" Target="worksheets/sheet1.xml"/></Relationships>""",
        "xl/sharedStrings.xml": """<sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
          <si><t>shared</t></si></sst>""",
        "xl/worksheets/sheet1.xml": """<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
          <dimension ref="A1:D2"/><sheetData>
          <row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="inlineStr"><is><t>inline</t></is></c>
          <c r="C1"><f>1+2</f><v>3</v></c><c r="D1" t="b"><v>1</v></c></row>
          <row r="2"><c r="A2"><v>9</v></c></row>
          </sheetData><mergeCells count="1"><mergeCell ref="A2:B2"/></mergeCells></worksheet>""",
    }
    write_zip(path, members)


class SpreadsheetFormatRegressionTests(unittest.TestCase):
    def test_ods_trims_trailing_empty_columns_and_preserves_repeats(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data.ods"
            write_zip(path, {"content.xml": ODS_CONTENT})
            sheet = read_workbook(path)["Data"]
            self.assertEqual(sheet[0], [7])
            self.assertEqual(sheet[1], ["x"])
            self.assertEqual(sheet[2], ["x"])

    def test_ods_repeat_expansion_cap(self) -> None:
        content = ODS_CONTENT.replace('table:number-rows-repeated="2"',
                                      'table:number-rows-repeated="1000001"')
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "oversized.ods"
            write_zip(path, {"content.xml": content})
            result = read_workbook_safe(path)
            self.assertEqual(result.status, "error")
            self.assertIn("лимит", result.error)

    def test_xlsx_shared_inline_formula_boolean_and_merge(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data.xlsx"
            make_xlsx(path)
            sheet = read_workbook(path)["Data"]
            self.assertEqual(sheet[0][:4], ["shared", "inline", 3, True])
            self.assertEqual(sheet[1][:2], [9, None])
            self.assertEqual(sheet.formulas, {"C1": "1+2"})
            self.assertEqual(sheet.merged_ranges, ["A2:B2"])
            self.assertEqual(sheet.dimension, "A1:D2")

    def test_csv_cp1251_utf16_and_decimal_comma(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cp = root / "кириллица.csv"
            cp.write_bytes("имя;значение\nтест;1,5\n".encode("cp1251"))
            self.assertEqual(read_workbook(cp)["Лист1"][1], ["тест", 1.5])
            utf16 = root / "utf16.tsv"
            utf16.write_bytes("a\tb\n1\t2\n".encode("utf-16"))
            self.assertEqual(read_workbook(utf16)["Лист1"][1], [1, 2])

    def test_malformed_zip_returns_structured_error(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "broken.xlsx"
            path.write_bytes(b"not a zip")
            result = read_workbook_safe(path)
            self.assertEqual(result.status, "error")
            self.assertEqual(result.sheets, {})


if __name__ == "__main__":
    unittest.main()
