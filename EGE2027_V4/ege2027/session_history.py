"""In-memory history of recent EGE2027 solutions for one interactive session."""
from __future__ import annotations

from collections import deque
from copy import deepcopy
from dataclasses import dataclass, replace
from datetime import datetime
import json
import math
from typing import Any, Iterable


@dataclass(frozen=True)
class HistoryEntry:
    """Immutable session record with a complete JSON-compatible solution snapshot."""

    index: int
    task_number: int
    exam: str
    subtype: str | None
    status: str
    answer: str
    elapsed_seconds: float
    recognized_text: str | None
    solution_snapshot: dict[str, Any]
    timestamp: str


class SessionHistory:
    """Keep the most recent 20 results in memory without performing file I/O."""

    def __init__(self, maxlen: int = 20) -> None:
        if isinstance(maxlen, bool) or not isinstance(maxlen, int) or maxlen < 1:
            raise ValueError("maxlen должен быть положительным целым числом")
        self._entries: deque[HistoryEntry] = deque(maxlen=maxlen)
        self._next_index = 1

    def add(self, entry: HistoryEntry) -> int:
        """Append a defensive copy and return its monotonically increasing index."""
        if not isinstance(entry, HistoryEntry):
            raise TypeError("entry должен быть HistoryEntry")
        runtime = float(entry.elapsed_seconds)
        if not math.isfinite(runtime) or runtime < 0:
            raise ValueError("elapsed_seconds должен быть конечным и неотрицательным")
        if not isinstance(entry.task_number, int) or isinstance(entry.task_number, bool):
            raise TypeError("task_number должен быть целым числом")
        if not isinstance(entry.exam, str) or not entry.exam.strip():
            raise ValueError("exam должен быть непустой строкой")
        if not isinstance(entry.status, str) or not entry.status.strip():
            raise ValueError("status должен быть непустой строкой")
        if not isinstance(entry.answer, str):
            raise TypeError("answer должен быть строкой")
        if not isinstance(entry.solution_snapshot, dict):
            raise TypeError("solution_snapshot должен быть словарём")
        if not isinstance(entry.timestamp, str) or not entry.timestamp.strip():
            raise ValueError("timestamp должен быть ISO-строкой")
        try:
            datetime.fromisoformat(entry.timestamp.replace("Z", "+00:00"))
        except ValueError as exc:
            raise ValueError("timestamp должен содержать ISO 8601 дату/время") from exc

        # Validate JSON compatibility before mutating session state.
        snapshot = deepcopy(entry.solution_snapshot)
        json.dumps(snapshot, ensure_ascii=False, allow_nan=False)
        indexed = replace(
            entry,
            index=self._next_index,
            elapsed_seconds=runtime,
            solution_snapshot=snapshot,
        )
        self._entries.append(indexed)
        self._next_index += 1
        return indexed.index

    def get(self, index: int) -> HistoryEntry | None:
        """Return a defensive copy of the entry with this stable session index."""
        if isinstance(index, bool) or not isinstance(index, int):
            return None
        for entry in self._entries:
            if entry.index == index:
                return replace(entry, solution_snapshot=deepcopy(entry.solution_snapshot))
        return None

    def list_brief(self) -> list[str]:
        """Return compact human-readable rows for the history screen."""
        rows: list[str] = []
        for entry in self._entries:
            subtype = entry.subtype or "unknown"
            answer = entry.answer if entry.answer else "—"
            rows.append(
                f"[{entry.index}] №{entry.task_number} {subtype} "
                f"{entry.status} {answer} {entry.elapsed_seconds:.2f}с"
            )
        return rows

    def clear(self) -> None:
        """Remove current entries; future additions continue the stable index sequence."""
        self._entries.clear()

    def to_jsonl_lines(self) -> list[str]:
        """Serialize records using the exact schema accepted by ege2027.solves_log."""
        lines: list[str] = []
        for entry in self._entries:
            checks = entry.solution_snapshot.get("checks", [])
            if not isinstance(checks, list) or not all(isinstance(item, str) for item in checks):
                checks = []
            record = {
                "time": entry.timestamp,
                "task_number": entry.task_number,
                "exam": entry.exam,
                "subtype": entry.subtype,
                "status": entry.status,
                "answer": entry.answer,
                "checks": list(checks),
                "runtime": entry.elapsed_seconds,
            }
            lines.append(json.dumps(
                record,
                ensure_ascii=False,
                separators=(",", ":"),
                allow_nan=False,
            ))
        return lines

    def __len__(self) -> int:
        return len(self._entries)

    def __iter__(self) -> Iterable[HistoryEntry]:
        for entry in self._entries:
            yield replace(entry, solution_snapshot=deepcopy(entry.solution_snapshot))
