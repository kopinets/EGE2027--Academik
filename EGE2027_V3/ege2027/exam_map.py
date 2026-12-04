"""Двойная карта экзамена: утверждённый ЕГЭ-2027 и учебная карта legacy 2026."""
from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Mapping


@dataclass(frozen=True)
class TaskSpec:
    """Описание семейства задания и ожидаемого входа/выхода."""
    number: int
    title: str
    input_kinds: tuple[str, ...]
    answer_contract: str
    solver_family: str


_BASE: dict[int, TaskSpec] = {
    1: TaskSpec(1, "Сопоставление дорожного графа и таблицы расстояний", ("condition_text", "edge_list_or_distance_table"), "сумма двух весов", "weighted_graph_mapping"),
    2: TaskSpec(2, "Логическая функция и фрагмент таблицы истинности", ("condition_text", "truth_table"), "порядок переменных", "boolean_logic"),
    3: TaskSpec(3, "Реляционная база данных и связанные таблицы", ("condition_text", "ods_or_xlsx_or_csv"), "числовой результат", "relational_join"),
    4: TaskSpec(4, "Кодирование по условию Фано", ("condition_text",), "длина кода", "prefix_code"),
    5: TaskSpec(5, "Условное преобразование двоичной записи", ("condition_text",), "целое число", "binary_transform"),
    6: TaskSpec(6, "Исполнитель Черепаха и геометрия", ("condition_text",), "количество целочисленных точек", "turtle_geometry"),
    7: TaskSpec(7, "Объём звуковой или графической информации", ("condition_text",), "числовой результат", "information_volume"),
    8: TaskSpec(8, "Комбинаторика и нумерация слов", ("condition_text",), "номер слова", "combinatorics"),
    9: TaskSpec(9, "Обработка строк электронной таблицы", ("condition_text", "ods_or_xlsx_or_csv"), "количество строк", "spreadsheet_filter"),
    10: TaskSpec(10, "IPv4: адрес сети по адресу узла и маске", ("condition_text",), "сумма октетов адреса сети", "ipv4_network_address"),
    11: TaskSpec(11, "Информационный объём и мощность алфавита", ("condition_text",), "целое число", "alphabet_information"),
    12: TaskSpec(12, "Машина Тьюринга: выполнение таблицы переходов", ("condition_text", "transition_table_text_or_file"), "содержимое ленты или запрошенное значение", "turing_machine"),
    13: TaskSpec(13, "Подсчёт программ числового исполнителя", ("condition_text",), "количество программ", "number_executor_count"),
    14: TaskSpec(14, "Позиционные системы счисления", ("condition_text",), "целое число", "base_conversion"),
    15: TaskSpec(15, "Логические выражения с делимостью", ("condition_text",), "целое значение параметра", "divisibility_predicate"),
    16: TaskSpec(16, "Рекурсивные функции и вычисление значения", ("condition_text",), "целое число", "recurrence"),
    17: TaskSpec(17, "Пары элементов последовательности из файла", ("condition_text", "txt_or_csv"), "количество и максимум", "sequence_windows"),
    18: TaskSpec(18, "Робот на поле с внутренними стенами", ("condition_text", "ods_or_xlsx"), "максимальная и минимальная суммы", "robot_grid"),
    19: TaskSpec(19, "Теория игр: выигрыш первым ходом", ("condition_text",), "позиции параметра", "two_heap_game"),
    20: TaskSpec(20, "Теория игр: гарантированная победа вторым ходом", ("condition_text",), "позиции параметра", "two_heap_game"),
    21: TaskSpec(21, "Теория игр: стратегия при любом ходе соперника", ("condition_text",), "позиции параметра", "two_heap_game"),
    22: TaskSpec(22, "Параллельные процессы и зависимости", ("condition_text", "ods_or_xlsx_or_csv"), "количество активных процессов", "process_schedule"),
    23: TaskSpec(23, "Кратчайший путь во взвешенном ориентированном ациклическом графе", ("condition_text", "txt_or_csv_or_tsv_edge_list"), "целая часть кратчайшего расстояния", "weighted_dag_shortest_path"),
    24: TaskSpec(24, "Максимальный корректный арифметический фрагмент строки", ("condition_text", "txt"), "длина фрагмента", "string_automaton"),
    25: TaskSpec(25, "Поиск чисел по маске или простым множителям", ("condition_text",), "таблица чисел и делителей", "numeric_search"),
    26: TaskSpec(26, "Журнал запросов сервера и резервные копии", ("condition_text", "txt_or_csv"), "идентификатор и сумма двух копий", "server_backup_log"),
    27: TaskSpec(27, "Кластеризация частиц по кинетической энергии", ("condition_text", "ods_or_xlsx_or_csv"), "ОДНА строка из двух чисел, разделённых пробелом", "particle_clustering"),
}

_LEGACY_OVERRIDES: dict[int, TaskSpec] = {
    10: TaskSpec(10, "Поиск отдельного слова в главе ODT-документа", ("condition_text", "odt"), "количество вхождений", "odt_word_count"),
    12: TaskSpec(12, "Строковый исполнитель «Редактор»", ("condition_text",), "итоговая строка или её характеристика", "string_editor"),
    13: TaskSpec(13, "IPv4: адрес сети по адресу узла и маске", ("condition_text",), "сумма октетов адреса сети", "ipv4_network_address"),
    23: TaskSpec(23, "Подсчёт программ числового исполнителя", ("condition_text",), "количество программ", "number_executor_count"),
}

TASKS_2027: Mapping[int, TaskSpec] = dict(_BASE)
TASKS_LEGACY_2026: Mapping[int, TaskSpec] = {
    **_BASE,
    **_LEGACY_OVERRIDES,
    27: TaskSpec(27, "Кластеризация частиц: legacy 2026", ("condition_text", "ods_or_xlsx_or_csv"),
               "ДВЕ строки, в каждой по два числа (legacy 2026)", "particle_clustering_legacy"),
}


def normalize_exam(exam: str | None) -> str:
    """Нормализует название карты; отсутствие значения означает утверждённый 2027."""
    value = (exam or "2027").strip().lower().replace("-", "").replace("_", "")
    aliases = {
        "2027": "2027", "ege2027": "2027",
        "legacy2026": "legacy2026", "2026": "legacy2026", "ege2026": "legacy2026",
        "auto": "auto",
    }
    if value not in aliases:
        raise ValueError("Карта экзамена должна быть 2027, legacy2026 или auto")
    return aliases[value]


def get_exam_map(exam: str = "2027") -> Mapping[int, TaskSpec]:
    """Возвращает полную карту одного экзамена."""
    normalized = normalize_exam(exam)
    if normalized == "auto":
        normalized = "2027"
    return TASKS_2027 if normalized == "2027" else TASKS_LEGACY_2026


def get_task_spec(number: int, exam: str = "2027") -> TaskSpec:
    """Возвращает описание указанного задания."""
    if not 1 <= number <= 27:
        raise ValueError("Номер задания должен находиться в диапазоне 1..27")
    return get_exam_map(exam)[number]


def _explicit_number(text: str, task_hint: int | None) -> int | None:
    if task_hint is not None:
        return task_hint
    match = re.search(r"\b(?:задани[еияю]|задач[аеияу])\s*(?:№|номер)?\s*(\d{1,2})\b",
                      text.lower().replace("ё", "е"))
    if match:
        number = int(match.group(1))
        if 1 <= number <= 27:
            return number
    return None


def detect_exam_from_markers(text: str, task_hint: int | None = None) -> str | None:
    """Находит уникальные маркеры редакции; неоднозначные семейства возвращают ambiguous."""
    value = text.lower().replace("ё", "е")
    number = _explicit_number(text, task_hint)

    legacy_unique = (
        bool(re.search(r"\.odt\b|\bодт\b|глава\s+ii", value))
        or ("поединок" in value and any(x in value for x in ("отдельное слово", "подсчитать слово", "подсчитайте количество слов")))
        or ("редактор" in value and any(x in value for x in ("заменить", "пока нашлось")))
        or ("заменить(" in value and "пока" in value)
    )
    current_unique = (
        ("машин" in value and "тьюринг" in value)
        or ("таблиц" in value and "переход" in value and any(x in value for x in ("состояни", "лента")))
        or (any(x in value for x in ("кратчайш", "минимальн")) and any(x in value for x in ("ациклическ", "ориентированн")) and "граф" in value)
        or ("расстояни" in value and "граф" in value and any(x in value for x in ("вес", "ребер")))
    )
    if legacy_unique and current_unique:
        return "conflict"
    if legacy_unique:
        return "legacy2026"
    if current_unique:
        return "2027"

    ip_marker = bool(re.search(r"\bip[- ]?адрес|маск[аеиу]\s+сети|адрес\s+сети", value))
    executor_marker = (("прибавь 1" in value or "прибавить 1" in value)
                       and ("поменяй местами" in value or "поменять местами" in value))
    candidates: set[str] = set()
    if ip_marker:
        if number == 10:
            candidates.add("2027")
        elif number == 13:
            candidates.add("legacy2026")
        else:
            candidates.add("ambiguous")
    if executor_marker:
        if number == 13:
            candidates.add("2027")
        elif number == 23:
            candidates.add("legacy2026")
        else:
            candidates.add("ambiguous")
    if len(candidates) > 1:
        return "conflict"
    return next(iter(candidates)) if candidates else None


def resolve_exam(
    text: str,
    exam: str = "2027",
    task_hint: int | None = None,
) -> tuple[str | None, str | None, str | None]:
    """Выбирает карту или сообщает о конфликте маркеров и выбранной редакции."""
    selected = normalize_exam(exam)
    marker = detect_exam_from_markers(text, task_hint)
    if marker == "conflict":
        return None, "Одновременно найдены маркеры разных редакций ЕГЭ.", marker
    if selected == "auto":
        if marker == "ambiguous":
            return None, "По формулировке нельзя однозначно различить карты 2027 и legacy2026; укажите --exam.", marker
        return marker or "2027", None, marker
    if marker not in (None, "ambiguous", selected):
        return None, f"Текст содержит маркеры {marker}, но выбрана карта {selected}. Уточните редакцию экзамена.", marker
    return selected, None, marker
