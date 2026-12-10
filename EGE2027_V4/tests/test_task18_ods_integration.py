from __future__ import annotations

import tempfile
import unittest
import zipfile
from pathlib import Path

from ege2027.robot_grid import solve_task18_robot_grid_five_launches
from ege2027.robot_grid_ods import read_robot_grid_ods


OFFICE = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"
TABLE = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
TEXT = "urn:oasis:names:tc:opendocument:xmlns:text:1.0"
STYLE = "urn:oasis:names:tc:opendocument:xmlns:style:1.0"
FO = "urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0"


def _write_robot_ods(path: Path) -> None:
    styles = f'''<office:document-styles xmlns:office="{OFFICE}" xmlns:style="{STYLE}" xmlns:fo="{FO}">
      <office:styles>
        <style:style style:name="plain" style:family="table-cell"/>
        <style:style style:name="start_top_left" style:family="table-cell">
          <style:table-cell-properties fo:border-top="0.06cm solid #000000" fo:border-left="0.06cm solid #000000"/>
        </style:style>
      </office:styles>
    </office:document-styles>'''
    rows = [
        [("1", "start_top_left"), ("2", "plain")],
        [("3", "start_top_left"), ("4", "plain")],
    ]
    row_xml = []
    for row in rows:
        cells = []
        for value, style in row:
            cells.append(
                f'<table:table-cell table:style-name="{style}" office:value-type="float" office:value="{value}"/>'
            )
        row_xml.append("<table:table-row>" + "".join(cells) + "</table:table-row>")
    content = f'''<office:document-content xmlns:office="{OFFICE}" xmlns:table="{TABLE}" xmlns:text="{TEXT}">
      <office:body><office:spreadsheet><table:table table:name="Robot">
        {''.join(row_xml)}
      </table:table></office:spreadsheet></office:body>
    </office:document-content>'''
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("mimetype", "application/vnd.oasis.opendocument.spreadsheet", compress_type=zipfile.ZIP_STORED)
        archive.writestr("content.xml", content)
        archive.writestr("styles.xml", styles)


class RobotGridOdsTests(unittest.TestCase):
    def test_thick_borders_create_two_start_cells_and_internal_wall(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "robot.ods"
            _write_robot_ods(path)
            parsed = read_robot_grid_ods(path, "Robot")
            self.assertEqual(parsed.weights, ((1, 2), (3, 4)))
            self.assertEqual(set(parsed.starts), {(0, 0), (1, 0)})
            self.assertEqual(set(parsed.blocked_edges), {((0, 0), (1, 0))})
            result = solve_task18_robot_grid_five_launches(
                parsed.weights, parsed.starts, blocked_edges=set(parsed.blocked_edges), launches=2
            )
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertEqual(result.answer, "14 14")
        self.assertTrue(result.code_verified)

    def test_real_variant_fixture_is_loaded_and_solved(self) -> None:
        path = (
            Path(__file__).resolve().parents[1]
            / "data" / "variant_IN2510301" / "Копия - 18-1.ods"
        )
        self.assertTrue(path.is_file(), f"Missing fixture: {path}")
        parsed = read_robot_grid_ods(path)
        self.assertGreaterEqual(len(parsed.starts), 5, parsed.starts)
        result = solve_task18_robot_grid_five_launches(
            parsed.weights, parsed.starts,
            blocked_edges=set(parsed.blocked_edges), launches=5,
        )
        self.assertEqual(result.status, "solved", result.warnings)
        self.assertTrue(result.code_verified)
        self.assertRegex(result.answer or "", r"^\d+ \d+$")
        self.assertEqual(result.answer, "9440 5100")

        from ege2027.engine import solve_text
        engine_result = solve_text(
            "Робот перемещается по клеткам квадратного поля только вправо и вниз. "
            "Пять запусков начинаются в разных клетках, ограниченных стенами сверху и слева. "
            "Найдите сначала максимальную, затем минимальную сумму монет.",
            task=18,
            exam="approved2027",
            data_file=str(path),
        )
        self.assertEqual(engine_result.status, "solved", engine_result.warnings)
        self.assertEqual(engine_result.answer, "9440 5100")
        self.assertTrue(engine_result.code_verified)


if __name__ == "__main__":
    unittest.main()
