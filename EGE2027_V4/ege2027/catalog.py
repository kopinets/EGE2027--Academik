"""Каталог семейства и проверенного статуса покрытия по выбранной карте."""
from __future__ import annotations

from .exam_map import get_exam_map, normalize_exam
from .coverage_registry import status_map_for_exam


LABELS = {
    "supported": "проверенный подтип: extraction, E2E, codegen и verifier; не весь номер",
    "partial": "реализован отдельный подтип; полный E2E-контракт не подтверждён",
    "file_partial": "решатель/загрузчик работает для описанного формата; требуется файл",
    "helper_only": "есть вычислительное ядро, но нет полного извлечения условия и E2E-конвейера",
    "not_ready": "решатель отсутствует; номер не заявлен как поддерживаемый",
}

# Совместимые имена словарей оставлены; источником значений теперь является реестр.
_STATUS_APPROVED_2027 = status_map_for_exam("approved2027")
_STATUS_2027 = _STATUS_APPROVED_2027
_STATUS_LEGACY_2026 = status_map_for_exam("legacy2026")
_STATUS_PERSPECTIVE = status_map_for_exam("perspective")


def catalog_for_exam(exam: str = "2027") -> dict[int, tuple[str, str]]:
    """Строит прежний формат каталога, получая статусы из единого реестра."""
    normalized = normalize_exam(exam)
    resolved = "2027" if normalized == "auto" else normalized
    specs = get_exam_map(resolved)
    statuses = status_map_for_exam(resolved)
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
