"""Regression tests for the in-memory session solution history."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import unittest

from ege2027.session_history import HistoryEntry, SessionHistory


class SessionHistoryTests(unittest.TestCase):
    @staticmethod
    def make_entry(index: int = 0, *, task_number: int = 14) -> HistoryEntry:
        return HistoryEntry(
            index=index,
            task_number=task_number,
            exam="approved2027",
            subtype="base_conversion",
            status="solved",
            answer="2029",
            elapsed_seconds=0.64,
            recognized_text="Задание №14",
            solution_snapshot={
                "task": task_number,
                "family": "base_conversion",
                "operation": "convert",
                "status": "solved",
                "answer": 2029,
                "steps": ["step 1", "step 2"],
                "checks": ["answer verified"],
                "parameters": {"exam": "approved2027"},
            },
            timestamp=datetime(2026, 12, 8, 15, 0, tzinfo=timezone.utc).isoformat(),
        )

    def test_add_and_get_roundtrip(self):
        history = SessionHistory()
        index = history.add(self.make_entry())
        stored = history.get(index)
        self.assertIsNotNone(stored)
        self.assertEqual(stored.index, 1)
        self.assertEqual(stored.task_number, 14)
        self.assertEqual(stored.subtype, "base_conversion")
        self.assertEqual(stored.status, "solved")
        self.assertEqual(stored.solution_snapshot["steps"], ["step 1", "step 2"])

    def test_maxlen_drops_oldest(self):
        history = SessionHistory(maxlen=20)
        indices = [history.add(self.make_entry(task_number=number)) for number in range(1, 22)]
        self.assertEqual(len(history), 20)
        self.assertIsNone(history.get(indices[0]))
        self.assertEqual(history.get(indices[1]).task_number, 2)
        self.assertEqual(history.get(indices[-1]).task_number, 21)

    def test_list_brief_format(self):
        history = SessionHistory()
        history.add(self.make_entry())
        row = history.list_brief()[0]
        for value in ("[1]", "№14", "base_conversion", "solved", "2029", "0.64с"):
            self.assertIn(value, row)

    def test_to_jsonl_lines_valid_json_and_solves_log_schema(self):
        history = SessionHistory()
        history.add(self.make_entry())
        parsed = [json.loads(line) for line in history.to_jsonl_lines()]
        self.assertEqual(len(parsed), 1)
        self.assertEqual(set(parsed[0]), {
            "time", "task_number", "exam", "subtype",
            "status", "answer", "checks", "runtime",
        })
        self.assertEqual(parsed[0]["checks"], ["answer verified"])
        self.assertEqual(parsed[0]["runtime"], 0.64)

    def test_history_survives_menu_return(self):
        history = SessionHistory()
        index = history.add(self.make_entry())
        # Returning to the menu does not replace or clear the session object.
        self.assertEqual(history.get(index).answer, "2029")
        self.assertEqual(len(history.list_brief()), 1)

    def test_add_and_get_defensively_copy_solution_snapshot(self):
        history = SessionHistory()
        source = self.make_entry()
        index = history.add(source)
        source.solution_snapshot["steps"].append("mutated after add")
        first = history.get(index)
        first.solution_snapshot["steps"].append("mutated after get")
        second = history.get(index)
        self.assertEqual(second.solution_snapshot["steps"], ["step 1", "step 2"])


if __name__ == "__main__":
    unittest.main()
