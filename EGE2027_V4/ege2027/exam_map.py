"""Нормативные карты approved2027, legacy2026 и perspective."""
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
    5: TaskSpec(5, "Условное преобразование троичной записи", ("condition_text",), "ближайшее десятичное значение", "ternary_transform"),
    6: TaskSpec(6, "Черепаха: периметр объединённых нарисованных отрезков", ("condition_text",), "суммарная длина уникальных нарисованных отрезков", "turtle_perimeter"),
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

_APPROVED_OVERRIDES: dict[int, TaskSpec] = {
    10: TaskSpec(10, "Информационный поиск в текстовом документе", ("condition_text", "odt"), "количество отдельных слов/вхождений", "odt_word_count"),
    12: TaskSpec(12, "Исполнение алгоритма фиксированного исполнителя (строковый редактор — поддерживаемый подтип)", ("condition_text",), "итоговая строка или её характеристика", "string_editor"),
    13: TaskSpec(13, "IPv4: определение адреса сети по IP-адресу и маске подсети", ("condition_text",), "сумма октетов адреса сети", "ipv4_network_address"),
    23: TaskSpec(23, "Анализ выполнения алгоритма / числовой исполнитель", ("condition_text",), "количество программ или результат выполнения", "number_executor_count"),
    26: TaskSpec(26, "Обработка целочисленной информации с использованием сортировки", ("condition_text", "txt_or_csv"), "результат обработки файла целых чисел", "integer_sorting"),
}

# approved2027 is the default KIM map. _BASE is preserved as the perspective map:
# it contains Turing №12, number executor №13, weighted DAG №23 and server log №26.
TASKS_PERSPECTIVE: Mapping[int, TaskSpec] = dict(_BASE)
TASKS_2027: Mapping[int, TaskSpec] = {**_BASE, **_APPROVED_OVERRIDES}
TASKS_APPROVED_2027: Mapping[int, TaskSpec] = TASKS_2027
TASKS_LEGACY_2026: Mapping[int, TaskSpec] = {
    **TASKS_2027,
    26: TaskSpec(26, "Обработка целочисленной информации с использованием сортировки",
                 ("condition_text", "txt_or_csv"), "результат обработки файла целых чисел", "integer_sorting"),
    27: TaskSpec(27, "Кластеризация частиц: legacy 2026", ("condition_text", "ods_or_xlsx_or_csv"),
               "ДВЕ строки, в каждой по два числа (legacy 2026)", "particle_clustering_legacy"),
}


def normalize_exam(exam: str | None) -> str:
    """Нормализует имя карты; отсутствие значения означает approved2027."""
    value = (exam or "2027").strip().lower().replace("-", "").replace("_", "")
    aliases = {
        "2027": "2027", "ege2027": "2027", "approved2027": "2027",
        "approved": "2027",
        "legacy2026": "legacy2026", "2026": "legacy2026", "ege2026": "legacy2026",
        "perspective": "perspective", "prospective": "perspective",
        "auto": "auto",
    }
    if value not in aliases:
        raise ValueError("Карта экзамена должна быть approved2027 (или 2027), legacy2026, perspective или auto")
    return aliases[value]


def get_exam_map(exam: str = "2027") -> Mapping[int, TaskSpec]:
    """Возвращает полную карту выбранной модели экзамена."""
    normalized = normalize_exam(exam)
    if normalized == "auto":
        normalized = "2027"
    if normalized == "perspective":
        return TASKS_PERSPECTIVE
    return TASKS_LEGACY_2026 if normalized == "legacy2026" else TASKS_2027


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


def _task12_turing_marker_count(text: str) -> int:
    value = text.casefold().replace("ё", "е")
    markers = (
        "машина тьюринга" in value,
        "исполнитель мт" in value,
        "головк" in value,
        "лент" in value,
        "ячейк" in value,
        bool(re.search(r"состояни[еяю]\s+q\d*", value)),
        bool(re.search(r"\bq0\b", value)),
        "λ" in text,
        "пустой символ" in value,
        bool(re.search(r"(?:λ|[01])\s*,\s*[lrs]\s*,\s*q\d+", value)),
        bool(re.search(r"q\d+\s*:\s*.+?(?:→|->)\s*\(", value)),
    )
    return sum(bool(marker) for marker in markers)


def _task12_editor_marker_count(text: str) -> int:
    value = text.casefold().replace("ё", "е")
    markers = ("строковый редактор" in value or "редактор строк" in value,
               "заменить" in value, "приписать" in value, "пока нашлось" in value,
               "правила замены" in value)
    return sum(bool(marker) for marker in markers)

def detect_exam_from_markers(text: str, task_hint: int | None = None) -> str | None:
    """Определяет карту по уникальным семействам; legacy2026 отличается контрактом №27."""
    value = text.lower().replace("ё", "е")
    number = _explicit_number(text, task_hint)

    turing_markers = _task12_turing_marker_count(text)
    editor_markers = _task12_editor_marker_count(text)
    if turing_markers >= 3 and editor_markers >= 2:
        return "ambiguous"
    # Preserve the exam-map marker contract: two classic Turing terms identify the perspective map.
    # The task classifier itself continues to require at least three independent Turing cues.
    turing_map_marker = (
        "тьюринг" in value
        or ("таблиц" in value and "переход" in value and any(x in value for x in ("лент", "состояни")))
    )
    dag_marker = ("граф" in value and
                  any(x in value for x in ("кратчайш", "минимальн")) and
                  any(x in value for x in ("ациклическ", "ориентированн", "взвешенн")))
    if turing_map_marker or turing_markers >= 3 or dag_marker:
        return "perspective"

    ip_marker = bool(re.search(r"\bip[- ]?адрес|маск[аеиу]\s+сети|адрес\s+сети", value))
    executor_marker = (
        bool(re.search(r"\b(?:прибавь|прибавить|добавь|добавить)\s+(?:на\s+)?1\b", value))
        and bool(re.search(r"\b(?:поменя\w*\s+местами|перестав\w*|перестанов\w*)\b", value))
    )
    if ip_marker:
        if number == 10:
            return "perspective"
        if number == 13:
            return "2027"
        return "ambiguous"
    if executor_marker:
        if number == 13:
            return "perspective"
        if number == 23:
            return "2027"
        return "ambiguous"

    server_log_marker = "журнал" in value and ("сервер" in value or "резервн" in value)
    if server_log_marker and number == 26:
        return "perspective"

    approved_document = (
        bool(re.search(r"\.odt\b|\bodt\b|\bодт\b|глава\s+ii", value))
        or ("поединок" in value and any(x in value for x in ("отдельное слово", "подсчитать слово", "подсчитайте количество слов")))
        or ("редактор" in value and any(x in value for x in ("заменить", "пока нашлось")))
        or ("заменить(" in value and "пока" in value)
    )
    if approved_document:
        return "2027"
    return None


def resolve_exam(
    text: str,
    exam: str = "2027",
    task_hint: int | None = None,
) -> tuple[str | None, str | None, str | None]:
    """Выбирает одну из трёх карт; server-backup №26 относится к perspective."""
    selected = normalize_exam(exam)
    marker = detect_exam_from_markers(text, task_hint)
    if marker == "ambiguous":
        if selected == "auto":
            return None, "По формулировке нельзя однозначно различить approved2027 и perspective; укажите --exam.", marker
        return selected, None, marker
    if selected == "auto":
        return marker or "2027", None, marker
    if (marker == "2027" and selected == "legacy2026" and _explicit_number(text, task_hint) == 26
            and "журнал" in text.lower() and ("сервер" in text.lower() or "резервн" in text.lower())):
        return None, "Серверный журнал из демоверсии 2027 относится к карте approved2027; legacy2026 использует отдельный числовой подтип №26.", marker
    if marker == "perspective" and selected != "perspective":
        is_task12_turing = (
            (task_hint == 12 or _explicit_number(text, task_hint) == 12)
            and _task12_turing_marker_count(text) >= 3
        )
        if not is_task12_turing:
            return None, "Условие содержит признаки perspective-модели (Тьюринг/IPv4-10/исполнитель-13/DAG-23); выберите --exam perspective.", marker
    if marker == "2027" and selected == "perspective":
        return None, "Условие содержит признаки approved2027 (текстовый поиск/IPv4-13/исполнитель-23); выберите --exam 2027 или legacy2026.", marker
    return selected, None, marker
