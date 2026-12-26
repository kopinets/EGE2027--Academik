"""Генерирует docs/COVERAGE_1_27.md из ege2027.coverage_registry."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ege2027.coverage_registry import TASK_REGISTRY, status_map_for_exam  # noqa: E402

OUTPUT_PATH = ROOT / "docs" / "COVERAGE_1_27.md"
_TICK = chr(96)


def _cell(value: object) -> str:
    return str(value).replace("|", "\\|").replace("\n", " ")


def render_coverage_markdown() -> str:
    """Возвращает детерминированную Markdown-карту по данным реестра."""
    statuses = {exam: status_map_for_exam(exam) for exam in ("approved2027", "legacy2026", "perspective")}
    lines = [
        "# Реестр покрытия заданий ЕГЭ №1–27",
        "",
        "Источник: " + _TICK + "ege2027/coverage_registry.py" + _TICK + ". Этот файл генерируется автоматически.",
        "Статусы относятся к перечисленным подтипам и форматам, а не ко всем вариантам номера.",
        "",
        "| № | Семейство approved2027 | Подтипы | Форматы | 2027 | 2026 | perspective | verifier | Годы с картой |",
        "|---:|---|---|---|---|---|---|---|---|",
    ]
    for number, record in TASK_REGISTRY.items():
        lines.append("| " + " | ".join(_cell(value) for value in (
            number, record["description"], ", ".join(record["subtypes"]),
            ", ".join(record["input_formats"]), statuses["approved2027"][number],
            statuses["legacy2026"][number], statuses["perspective"][number],
            record["verifier_kind"], ", ".join(str(year) for year in record["exam_years"]),
        )) + " |")
    lines += [
        "",
        "## Контракт проверок",
        "",
        "- " + _TICK + "runtime_independent" + _TICK + " — отдельная проверочная процедура в runtime-коде.",
        "- " + _TICK + "test_oracle_only" + _TICK + " — независимые ожидаемые значения/эталонные случаи в тестах; отдельный runtime-verifier не заявлен.",
        "- " + _TICK + "not_implemented" + _TICK + " — независимая проверка отсутствует.",
        "",
        "## Границы годового покрытия",
        "",
        "В репозитории есть карты " + _TICK + "legacy2026" + _TICK + ", " + _TICK + "approved2027" + _TICK + " и " + _TICK + "perspective" + _TICK + ". Нормативная карта 2025 года и E2E-доказательства по всем 27 номерам за 2025 год не обнаружены. Поэтому у каждой записи " + _TICK + "exam_years=[2026, 2027]" + _TICK + ", " + _TICK + "unverified_years=[2025]" + _TICK + ".",
        _TICK + "perspective" + _TICK + " — отдельная проектная карта подтипов, а не подтверждение нормативного варианта конкретного года.",
        "",
        "## Известные ограничения",
        "",
    ]
    for number, record in TASK_REGISTRY.items():
        lines.append(f"- №{number}: {_cell(record['notes'])}")
    lines += ["", "Сводка не заменяет полный T3 и доказательство решения каждого реального варианта."]
    return "\n".join(lines) + "\n"


def write_coverage_docs(path: Path | None = None) -> Path:
    """Записывает Markdown и возвращает точный путь к файлу."""
    target = path or OUTPUT_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_coverage_markdown(), encoding="utf-8", newline="\n")
    return target


if __name__ == "__main__":
    print(write_coverage_docs())
