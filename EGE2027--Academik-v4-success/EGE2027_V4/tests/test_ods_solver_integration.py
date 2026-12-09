"""Real ODS integration: two-table JOIN and six-column task 27 numeric input."""
from __future__ import annotations

import tempfile
import unittest
import zipfile
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from xml.sax.saxutils import escape

from ege2027.ioformats import read_workbook
from ege2027.solvers_v3 import solve_task27_file
from ege2027.task3_pipeline import solve_task3_from_text


OFFICE = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"
TABLE = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
TEXT = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"


def _ods_cell(value):
    if isinstance(value, str):
        return (
            '<table:table-cell office:value-type="string">'
            f"<text:p>{escape(value)}</text:p></table:table-cell>"
        )
    if isinstance(value, Fraction):
        decimal_value = Decimal(value.numerator) / Decimal(value.denominator)
        if Fraction(decimal_value) != value:
            raise ValueError("ODS test fixture requires a finite exact decimal")
        value = format(decimal_value, "f")
    return f'<table:table-cell office:value-type="float" office:value="{value}"/>'


def _write_ods(path: Path, sheets: dict[str, list[list[object]]]) -> None:
    tables = []
    for name, rows in sheets.items():
        row_xml = "".join(
            "<table:table-row>" + "".join(_ods_cell(value) for value in row)
            + "</table:table-row>"
            for row in rows
        )
        tables.append(f'<table:table table:name="{escape(name)}">{row_xml}</table:table>')
    content = (
        f'<office:document-content xmlns:office="{OFFICE}" '
        f'xmlns:table="{TABLE}" xmlns:text="{TEXT}">'
        "<office:body><office:spreadsheet>"
        + "".join(tables)
        + "</office:spreadsheet></office:body></office:document-content>"
    )
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("content.xml", content)


class OdsSolverIntegrationTests(unittest.TestCase):
    def test_two_sheet_ods_join_codegen_and_verifier(self) -> None:
        sheets = {
            "Orders": [["id", "name"], [1, "A"], [2, "B"]],
            "Amounts": [["order_id", "amount"], [1, 10], [1, 5], [2, 20]],
        }
        condition = (
            "JOIN: Orders.id = Amounts.order_id\n"
            "Агрегат: sum Amounts.amount"
        )
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "orders.ods"
            _write_ods(path, sheets)
            result = solve_task3_from_text(condition, str(path))

        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, "35")
        self.assertTrue(result.code_verified)
        self.assertTrue(any("двойным перебором" in item for item in result.checks))
        self.assertTrue(any("Codegen-exec" in item for item in result.checks))
        self.assertEqual(result.parameters["source_file"], str(path))

    def test_six_column_ods_task27_converts_fraction_cells_and_verifies_code(self) -> None:
        sheets = {
            "Particles": [
                ["x", "y", "vx", "vy", "m", "feature"],
                [Fraction(1, 2), Fraction(1, 2), 1, 0, 2, "II"],
                [3, 0, 2, 0, 1, "II"],
                [7, 0, 3, 0, 1, "I"],
                [12, 0, 4, 0, 1, "II"],
            ]
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "particles.ods"
            _write_ods(path, sheets)
            rows = read_workbook(path)["Particles"]
            self.assertEqual(len(rows[0]), 6)
            self.assertEqual(rows[1][0], Fraction(1, 2))
            result = solve_task27_file(
                str(path), k=4, radius=0.5, feature="II", sheet="Particles"
            )

        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, "0 80000")
        self.assertTrue(result.code_verified)
        self.assertEqual(result.parameters["particles"], 4)
        self.assertEqual(result.parameters["file"], str(path))


if __name__ == "__main__":
    unittest.main()
