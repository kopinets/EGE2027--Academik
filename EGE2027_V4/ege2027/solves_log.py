"""JSONL-журнал результатов запусков решателя EGE2027 V4."""
from __future__ import annotations

from datetime import datetime
import json
import math
from pathlib import Path
from typing import Any

_REQUIRED_FIELDS = (
    "time", "task_number", "exam", "subtype", "status",
    "answer", "checks", "runtime",
)


def append_solution_log(
    path: str | Path,
    *,
    task_number: int | None,
    exam: str,
    subtype: str | None,
    status: str,
    answer: Any,
    checks: list[str] | tuple[str, ...],
    runtime_seconds: float,
    timestamp: datetime | None = None,
) -> dict[str, Any]:
    """Дописывает одну JSONL-запись; ничего не выводит в stdout."""
    runtime = float(runtime_seconds)
    if not math.isfinite(runtime) or runtime < 0:
        raise ValueError("runtime должен быть конечным неотрицательным числом")
    if not isinstance(exam, str) or not exam.strip():
        raise ValueError("exam должен быть непустой строкой")
    if not isinstance(status, str) or not status.strip():
        raise ValueError("status должен быть непустой строкой")
    if not isinstance(checks, (list, tuple)) or not all(
        isinstance(item, str) for item in checks
    ):
        raise TypeError("checks должен быть списком строк")

    moment = timestamp or datetime.now().astimezone()
    record: dict[str, Any] = {
        "time": moment.isoformat(timespec="seconds"),
        "task_number": task_number,
        "exam": exam,
        "subtype": subtype,
        "status": status,
        "answer": answer,
        "checks": list(checks),
        "runtime": runtime,
    }
    # Проверяем сериализуемость до открытия файла, чтобы не оставить
    # частичную/повреждённую строку при несовместимом answer.
    line = json.dumps(
        record, ensure_ascii=False, separators=(",", ":"), allow_nan=False
    )
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8", newline="\n") as stream:
        stream.write(line + "\n")
    return record


def read_solution_log(path: str | Path) -> list[dict[str, Any]]:
    """Читает и валидирует JSONL; сообщает номер повреждённой строки."""
    target = Path(path)
    if not target.exists():
        return []
    records: list[dict[str, Any]] = []
    with target.open("r", encoding="utf-8-sig") as stream:
        for line_number, raw_line in enumerate(stream, start=1):
            if not raw_line.strip():
                continue
            try:
                record = json.loads(raw_line)
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"Некорректный JSON в строке {line_number}"
                ) from exc
            if not isinstance(record, dict) or any(
                field not in record for field in _REQUIRED_FIELDS
            ):
                raise ValueError(
                    f"Неверная схема записи в строке {line_number}"
                )
            if (
                not isinstance(record["time"], str)
                or not isinstance(record["exam"], str)
                or not isinstance(record["status"], str)
                or not isinstance(record["checks"], list)
                or not all(isinstance(item, str) for item in record["checks"])
                or isinstance(record["runtime"], bool)
                or not isinstance(record["runtime"], (int, float))
                or not math.isfinite(float(record["runtime"]))
                or float(record["runtime"]) < 0
            ):
                raise ValueError(
                    f"Неверные типы полей в строке {line_number}"
                )
            records.append(record)
    return records
