"""Каталог семейства и проверенного статуса покрытия по выбранной карте."""
from __future__ import annotations

from .exam_map import get_exam_map, normalize_exam


LABELS = {
    "supported": "проверенный подтип: extraction, E2E, codegen и verifier; не весь номер",
    "partial": "реализован отдельный подтип; полный E2E-контракт не подтверждён",
    "file_partial": "решатель/загрузчик работает для описанного формата; требуется файл",
    "helper_only": "есть вычислительное ядро, но нет полного извлечения условия и E2E-конвейера",
    "not_ready": "решатель отсутствует; номер не заявлен как поддерживаемый",
}

_STATUS_APPROVED_2027 = {
    1: "helper_only", 2: "partial", 3: "supported", 4: "partial",
    5: "helper_only", 6: "helper_only", 7: "supported", 8: "partial",
    9: "supported", 10: "supported", 11: "supported", 12: "helper_only",
    13: "supported", 14: "supported", 15: "supported", 16: "helper_only",
    17: "helper_only", 18: "helper_only", 19: "partial", 20: "partial",
    21: "partial", 22: "file_partial", 23: "supported", 24: "file_partial",
    25: "partial", 26: "not_ready", 27: "supported",
}
_STATUS_2027 = _STATUS_APPROVED_2027  # compatibility alias
_STATUS_LEGACY_2026 = {**_STATUS_APPROVED_2027, 27: "not_ready"}
_STATUS_PERSPECTIVE = {
    1: "helper_only", 2: "partial", 3: "helper_only", 4: "partial",
    5: "helper_only", 6: "helper_only", 7: "partial", 8: "partial",
    9: "file_partial", 10: "partial", 11: "partial", 12: "helper_only",
    13: "partial", 14: "partial", 15: "partial", 16: "helper_only",
    17: "helper_only", 18: "helper_only", 19: "partial", 20: "partial",
    21: "partial", 22: "file_partial", 23: "not_ready", 24: "file_partial",
    25: "partial", 26: "file_partial", 27: "file_partial",
}


def catalog_for_exam(exam: str = "2027") -> dict[int, tuple[str, str]]:
    """Строит каталог из карты, не дублируя названия заданий вручную."""
    normalized = normalize_exam(exam)
    resolved = "2027" if normalized == "auto" else normalized
    specs = get_exam_map(resolved)
    statuses = (
        _STATUS_PERSPECTIVE if resolved == "perspective"
        else _STATUS_LEGACY_2026 if resolved == "legacy2026"
        else _STATUS_APPROVED_2027
    )
    return {number: (spec.title, statuses[number]) for number, spec in specs.items()}


CATALOG = catalog_for_exam("approved2027")


def render_catalog(exam: str = "2027") -> str:
    """Рендерит честный каталог для конкретной экзаменационной редакции."""
    normalized = normalize_exam(exam)
    mapping = catalog_for_exam(normalized)
    lines = [f"КАТАЛОГ ЕГЭ ({normalized})", ""]
    for number, (name, status) in mapping.items():
        lines.append(f"{number:02d}. {name}: {LABELS[status]}")
    lines += [
        "",
        "Статус относится к перечисленным подтипам и форматам входа, а не ко всем вариантам номера.",
        "Вход программы: текст условия и прикреплённые текстовые/табличные файлы.",
        "Для файловых заданий программа не восстанавливает отсутствующие строки или ячейки.",
        "Если требуются данные схемы или таблицы, они должны быть представлены структурированным текстом либо файлом.",
    ]
    return "\n".join(lines)
