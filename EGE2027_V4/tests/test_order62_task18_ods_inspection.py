"""Order 62: inspect thick borders and coin 43 in the real task 18 ODS."""
from __future__ import annotations

import os
import unittest
from pathlib import Path

from ege2027.robot_grid_ods import read_robot_grid_ods


class Task18OdsInspectionTests(unittest.TestCase):
    def test_real_ods_wall_and_coin_43_diagnostic(self) -> None:
        path = (
            Path(__file__).resolve().parents[1]
            / "data" / "Faily_IN11" / "18.ods"
        )
        self.assertTrue(path.is_file(), f"Missing ODS: {path}")
        parsed = read_robot_grid_ods(path, "Лист1", allow_no_starts=True)
        self.assertEqual(len(parsed.weights), 20)
        self.assertTrue(all(len(row) == 20 for row in parsed.weights))
        coin_43 = [
            (r, c)
            for r, row in enumerate(parsed.weights)
            for c, value in enumerate(row)
            if value == 43
        ]
        self.assertEqual(len(coin_43), 1, f"Expected unique coin 43, found {coin_43}")

        has_walls = bool(parsed.blocked_edges)
        diagnostic = (
            "\\nORDER62_TASK18_GRID_DIAGNOSTIC_BEGIN\\n"
            f"sheet={parsed.sheet_name.encode('unicode_escape').decode('ascii')}\\n"
            "grid=20x20\\n"
            f"coin_43={(coin_43[0][0] + 1, coin_43[0][1] + 1)}\\n"
            f"parser_start_cells={len(parsed.starts)}\\n"
            f"blocked_edges={len(parsed.blocked_edges)}\\n"
            f"has_walls={has_walls}\\n"
            f"blocked_edges_sample={sorted(parsed.blocked_edges)[:20]}\\n"
            "ORDER62_TASK18_GRID_DIAGNOSTIC_END\\n"
        )
        os.write(1, diagnostic.encode("ascii"))

        # Diagnostic test deliberately accepts either the wall or no-wall branch.
        self.assertIsInstance(has_walls, bool)


if __name__ == "__main__":
    unittest.main()
