"""Регрессии JSONL-журнала решений."""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import tempfile
import unittest

from ege2027.solves_log import append_solution_log, read_solution_log


class SolvesLogTests(unittest.TestCase):
    def test_append_writes_jsonl_and_reader_roundtrips_record(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "nested" / "solves.log"
            timestamp = datetime(2026, 12, 8, 8, 0, tzinfo=timezone.utc)
            expected = append_solution_log(
                path,
                task_number=13,
                exam="approved2027",
                subtype="ipv4_network_address",
                status="solved",
                answer=336,
                checks=["network address verified", "codegen verified"],
                runtime_seconds=0.125,
                timestamp=timestamp,
            )
            lines = path.read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(lines), 1)
            self.assertEqual(json.loads(lines[0]), expected)
            self.assertEqual(read_solution_log(path), [expected])
            self.assertEqual(set(expected), {
                "time", "task_number", "exam", "subtype",
                "status", "answer", "checks", "runtime",
            })

    def test_append_preserves_multiple_records_in_order(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "solves.log"
            common = {
                "exam": "approved2027",
                "subtype": "sample",
                "status": "solved",
                "answer": "A",
                "checks": [],
                "runtime_seconds": 0.0,
            }
            first = append_solution_log(path, task_number=1, **common)
            second = append_solution_log(path, task_number=2, **common)
            self.assertEqual(read_solution_log(path), [first, second])

    def test_invalid_runtime_is_rejected_without_writing(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "solves.log"
            for value in (-0.1, float("nan"), float("inf")):
                with self.subTest(runtime=value):
                    with self.assertRaises(ValueError):
                        append_solution_log(
                            path, task_number=1, exam="approved2027",
                            subtype="sample", status="solved", answer=1,
                            checks=[], runtime_seconds=value,
                        )
            self.assertFalse(path.exists())

    def test_reader_reports_malformed_json_line(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "solves.log"
            path.write_text(
                json.dumps({
                    "time": "2026-12-08T08:00:00+00:00",
                    "task_number": 1,
                    "exam": "approved2027",
                    "subtype": "sample",
                    "status": "solved",
                    "answer": 1,
                    "checks": [],
                    "runtime": 0.0,
                }) + "\nnot-json\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "строке 2"):
                read_solution_log(path)

    def test_reader_reports_missing_schema_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "solves.log"
            path.write_text('{"time":"ok"}\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "схема"):
                read_solution_log(path)


if __name__ == "__main__":
    unittest.main()
