from __future__ import annotations

from dataclasses import dataclass
import re
from pathlib import Path
from typing import Any

from .normalize import NormalizedText, normalize_text
from .lexicon import find_groups, has_group
from .model import Solution
from .exam_map import resolve_exam, get_task_spec
from .graph_input import solve_task1_from_input
from .weighted_graph import solve_weighted_graph_from_text
from .task1_classifier import classify_task1_subtype
from .task3_pipeline import solve_task3_from_text
from .solvers_714 import (parse_task7, parse_task11, parse_task14, solve_task7_audio,
                          solve_task7_image_saving, solve_task7_transfer, solve_task11_alphabet)
from .solvers_v3 import (parse_task2, parse_task4, parse_task8, parse_task13, parse_task15, parse_task16,
                         parse_task23, parse_game, solve_task9_file, parse_task10_document, solve_task22_file,
                          solve_task22_completed_by_file,
                         solve_task24_file, solve_task25_mask, solve_task25_semiprimes,
                         parse_task27, parse_task5_ternary_transform, parse_task6_turtle_perimeter,
                         solve_task9_seven_sum_file)
from .task24_radix18 import solve_task24_radix18_file
from .task26_server_log import solve_task26 as solve_task26_file
from .task26_integer_sorting import solve_task26_integer_file
from .task26_ecommerce import solve_task26_ecommerce_file
from .order62_text_solvers import (
    parse_task4_order62,
    solve_task5_minimum_result_above,
    solve_task6_turtle_area,
    solve_task7_file_package,
    solve_task8_hex_count,
    solve_task11_max_serial_length,
    solve_task12_turing_text,
    solve_task13_mask_from_broadcast,
    solve_task14_sum_digits_le_9,
    solve_task15_tautology_maximum,
    solve_task16_step_two_ratio,
    solve_task19_21_single_heap,
    solve_task23_add_last_digit_programs,
    solve_task25_prime_divisor_sum,
)
from .task16_recurrence_system import parse_task16_recurrence_system
from .sequence_windows import solve_task17_remainder_pair_file
from .robot_grid_ods import solve_task18_from_ods, solve_task18_from_coin_43_ods


def _is_task26_ecommerce_custom(text: str) -> bool:
    """Распознаёт именно заказанный вариант C=0 + три последовательных месяца."""
    value = normalize_text(text).text
    has_shop = any(marker in value for marker in ("интернет-магазин", "интернет магазин", "онлайн-магазин"))
    has_commission = "комисс" in value and "выруч" in value and "зарплат" in value
    has_three_month_window = any(
        marker in value
        for marker in ("3 последовательн", "3 подряд", "три последовательн", "три подряд", "трех последовательн", "трех подряд")
    )
    has_card_zero = "c=0" in value or ("карт" in value and "послед" in value)
    return has_shop and has_commission and has_three_month_window and has_card_zero


def _task12_turing_marker_count(text: str) -> int:
    """Counts explicit machine/transition clues without relying on the selected exam map."""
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
    """Counts string-rewriting cues without treating a generic task verb as an editor marker."""
    value = text.casefold().replace("ё", "е")
    markers = (
        "строковый редактор" in value or "редактор строк" in value,
        "заменить" in value,
        "приписать" in value,
        "найти(" in value or "правило найти" in value,
        "пока нашлось" in value,
        "правила замены" in value,
    )
    return sum(bool(marker) for marker in markers)

def _detect_task_legacy(text: str, exam: str = "2027") -> int | None:
    """Распознаёт номер с учётом выбранной карты экзамена."""
    t = text.lower().replace("ё", "е")
    perspective = exam == "perspective"

    if "троичн" in t and (
        "дописыва" in t or "троичную запись" in t
        or ("337" in t and "слева" in t and "справа" in t)
    ):
        return 5
    if "черепах" in t and "повтори" in t and ("периметр" in t or "площад" in t):
        return 6
    if "пакет" in t and "файл" in t and "цвет" in t and ("бит/с" in t or "бит в секунду" in t):
        return 7
    if ("16-ричн" in t or "шестнадцатеричн" in t) and "b" in t and ("рядом" in t or "сосед" in t):
        return 8
    if ("одной куче" in t or "одна куча" in t or "в куче" in t) and ("-5" in t or "−5" in t) and "18" in t and ("3" in t or "÷3" in t):
        if "пет" in t and "втор" in t and ("не первым" in t or "не на первом" in t):
            return 20
        if "ван" in t and ("первым или вторым" in t or "не гарантированно первым" in t):
            return 21
        if "ван" in t and "первым ходом" in t:
            return 19

    if "соедините таблицы" in t or "соединить таблицы" in t or "реляционн" in t:
        return 3
    if ((("граф 1" in t and "граф 2" in t) or ("схема a" in t and "схема b" in t))
            or ("сопостав" in t and ("граф" in t or "схем" in t))
            or ("матриц" in t and "смежност" in t and ("граф" in t or "вершин" in t))
            or ("матрица расстояний" in t and ("топология" in t or "рёбра" in t or "ребра" in t))):
        return 1

    ip_marker = ("ip-адрес" in t or "маск" in t and ("сеть" in t or "адрес" in t))
    executor_marker = (
        bool(re.search(r"\b(?:прибавь|прибавить|добавь|добавить)\s+(?:на\s+)?1\b", t))
        and bool(re.search(r"\b(?:поменя\w*\s+местами|перестав\w*|перестанов\w*)\b", t))
    )
    if ip_marker:
        return 10 if perspective else 13
    if executor_marker:
        return 13 if perspective else 23
    if (("поединок" in t and ("глава ii" in t or "главе ii" in t or "глава 2" in t))
            and any(marker in t for marker in ("слово и", "слова и", "букву и", "отдельного слова", "подсчитайте количество слов"))):
        return None if perspective else 10
    turing_markers = _task12_turing_marker_count(text)
    if turing_markers >= 3:
        return 12
    if (("редактор" in t or "заменить(" in t or "пока нашлось" in t)
            and any(marker in t for marker in ("заменить", "пока нашлось"))):
        return None if perspective else 12
    if ("машин" in t and "тьюринг" in t) or ("таблиц" in t and "переход" in t and "лент" in t):
        return 12 if perspective else None
    if ((("кратчайш" in t or "минимальн" in t) and ("граф" in t or "ребер" in t)
            and ("ациклическ" in t or "ориентированн" in t))
            or ("взвешенн" in t and "dag" in t)):
        return 23 if perspective else None
    if (("интернет-магазин" in t or "интернет магазин" in t or "онлайн-магазин" in t)
            and "комисс" in t and "зарплат" in t and "выруч" in t):
        return 26
    if "журнал" in t and ("сервер" in t or "резервн" in t):
        return 26 if perspective else None
    if ("сортиров" in t and any(x in t for x in ("целочис", "последовательност", "файл", "чисел"))):
        return None if perspective else 26

    if "черепах" in t and "повтори" in t and "площад" in t: return 6
    if ("16-ричн" in t or "шестнадцатеричн" in t) and "b" in t and ("рядом" in t or "сосед" in t): return 8
    if "3x" in t.replace(" ", "") and "2y" in t.replace(" ", "") and "9648" in t: return 15
    if "простых делител" in t and "цифр" in t and "6" in t and "7000000" in t.replace(" ", ""): return 25
    if "последн" in t and "цифр" in t and "исполнител" in t and "12" in t and "26" in t: return 23
    if ("одна куча" in t or "в куче лежит" in t) and ("-5" in t or "−5" in t) and "18" in t and "3" in t:
        if "пет" in t and "втор" in t and ("не первым" in t or "не на первом" in t): return 20
        if "ван" in t and ("первым или вторым" in t or "не гарантированно первым" in t): return 21
        if "ван" in t and "первым ходом" in t: return 19
    if ("широковещ" in t or "broadcast" in t) and ("ip" in t or "узел" in t): return 13
    if "кинетическ" in t and ("кластер" in t or "частиц" in t): return 27
    if ("параллельно выполняются" in t or "выполняться параллельно" in t) and ("процесс" in t or "зависит от процесса" in t): return 22
    if "два наименьших значения s" in t or ("петя не может выиграть за один ход" in t and "вторым ходом" in t): return 20
    if "первым или вторым своим ходом" in t or ("у вани нет стратегии" in t and "первым ходом" in t): return 21
    if "ваня выиграл своим первым ходом" in t: return 19
    if "теория игр" in t or ("две кучи" in t and "камн" in t):
        if "вторым ходом независимо" in t or "втором ходе независимо" in t: return 20
        if "первым или вторым" in t and "первым ходом" in t: return 21
        return 19
    if ("18-рич" in t or "восемнадцат" in t) and ("разделител" in t or "подстрок" in t or "a-h" in t):
        return 24
    if "корректным арифметическим выражением" in t and ("ведущ" in t or "непрерывной последовательности" in t): return 24
    if "маской числа" in t or ("делящ" in t and "маск" in t): return 25
    if "простых множител" in t and "16" in t: return 25
    if "f(n)" in t or ("рекуррент" in t and "значение" in t): return 16
    if "дел(x" in t or ("отрезок" in t and "наибольшего натурального числа a" in t): return 15
    if "каждой строке пять натуральных чисел" in t or "удвоенная сумма максимального" in t: return 9
    if "пятибуквенные слова" in t or ("слова" in t and "алфавитном порядке" in t and "номер" in t): return 8
    if "условию фано" in t or ("кодовые слова" in t and "двоичн" in t): return 4
    if "таблиц" in t and ("функции f" in t or "истинности" in t): return 2
    if ("арифметического выражения" in t or "операнды" in t) and "систем" in t: return 14
    if any(x in t for x in ("частотой дискретизации", "оцифровывается", "звукозапис", "растровое изображение", "фотограф")): return 7
    if any(x in t for x in ("серийный номер", "идентификатор", "мощность алфавита", "символов в алфавите")) and any(x in t for x in ("байт", "памят", "символ")): return 11
    if "робот" in t and ("клет" in t or "стен" in t): return 18
    if "последовательност" in t and ("пара" in t or "файл" in t): return 17
    return None


@dataclass(frozen=True)
class TaskIR:
    """Каноническая структура разбора условия до маршрутизации решателя."""

    task_number: int | None
    subtype: str | None
    slots: dict[str, Any]
    features: tuple[str, ...]
    confidence: int
    missing: tuple[str, ...]
    warnings: tuple[str, ...]
    normalized: NormalizedText
    matched_groups: tuple[str, ...]
    exam: str
    provenance: dict[str, Any]

    def semantic_key(self) -> tuple[Any, ...]:
        """Возвращает только семантические поля, без исходной фразы и её оформления."""
        return (
            self.exam,
            self.task_number,
            self.subtype,
            tuple(sorted(self.slots.items())),
            self.features,
        )

    def to_dict(self) -> dict[str, Any]:
        """Преобразует IR в JSON-совместимый объект для CLI и диагностических тестов."""
        return {
            "schema": "ege2027.task-ir.v2",
            "exam": self.exam,
            "provenance": dict(self.provenance),
            "task_number": self.task_number,
            "subtype": self.subtype,
            "slots": dict(self.slots),
            "features": list(self.features),
            "confidence": self.confidence,
            "missing": list(self.missing),
            "warnings": list(self.warnings),
            "normalized_text": self.normalized.text,
            "numbers": list(self.normalized.numbers),
            "units": list(self.normalized.units),
            "number_system_base": self.normalized.number_system_base,
            "unit_system": self.normalized.unit_system,
            "unit_power_base": self.normalized.unit_power_base,
            "ambiguous_slots": list(self.normalized.ambiguous_slots),
            "matched_lexicon_groups": list(self.matched_groups),
        }


def _infer_task_number(text: str, normalized: NormalizedText, exam: str = "2027") -> tuple[int | None, int]:
    """Первый этап классификации: определение номера по сильным признакам."""
    value = normalized.text
    raw_value = text.lower().replace("ё", "е")
    # Фраза о двух наименьших S относится к поиску позиции задачи №20,
    # даже когда в тексте приведена ссылка на исходную игру из задания №19.
    if "два наименьших значения s" in raw_value:
        return 20, 95

    explicit = re.search(
        r"\b(?:задани[еияю]|задач[аеияу])\s*(?:№|номер)?\s*(\d{1,2})\b",
        value,
        re.I,
    )
    if explicit:
        number = int(explicit.group(1))
        if 1 <= number <= 27:
            return number, 100

    has_digit_term = bool(re.search(r"\b(?:цифр\w*|разряд\w*)\b", value))
    has_greater_condition = bool(
        re.search(r"(?:больше|превышает|превыша\w*|превосход\w*|выше|свыше|>\s*)\s*\d+", value)
    )
    if has_digit_term and has_greater_condition and not re.search(r"\bip[- ]?адрес", value):
        return 14, 86

    number = _detect_task_legacy(text, exam)
    if number is not None:
        return number, 82
    return None, 0


def _classify_subtype(
    task_number: int | None,
    normalized: NormalizedText,
    exam: str = "2027",
) -> tuple[str | None, dict[str, Any], tuple[str, ...], int, tuple[str, ...]]:
    """Второй этап: определение подтипа и заполнение извлекаемых слотов."""
    value = normalized.text
    slots: dict[str, Any] = {}
    features: list[str] = []
    missing: list[str] = []
    confidence = 0
    subtype: str | None = None

    if task_number == 1:
        subtype, slots, features, confidence, missing = classify_task1_subtype(value)
    elif task_number == 2:
        if "таблиц" in value and any(token in value for token in ("истинност", "функци", "логичес")):
            subtype, confidence = "truth_table_column_order", 88
            features.extend(("boolean_logic", "truth_table"))
    elif task_number == 3:
        has_tables = value.count("таблица") >= 2 or value.count("table") >= 2
        has_join = any(token in value for token in ("соедин", "объедин", "join", "ключи"))
        has_aggregate = any(token in value for token in ("сумм", "минимум", "максимум", "количество", "aggregate", "операция"))
        if has_tables and has_join:
            subtype, confidence = "relational_join_aggregate", 88 if has_aggregate else 74
            features.extend(("relational_database", "join", "table_extraction"))
            if not has_aggregate:
                missing.append("Агрегат и столбец для вычисления")
    elif task_number == 4:
        if "фано" in value or ("кодовы" in value and "двоич" in value):
            subtype, confidence = "binary_prefix_code", 84
            features.extend(("binary_code", "prefix_condition"))
    elif task_number == 5:
        if "троичн" in value and "дописыва" in value:
            subtype, confidence = "ternary_transform", 88
            features.extend(("ternary_arithmetic", "conditional_suffix"))
    elif task_number == 6:
        if "черепах" in value and "повтори" in value and "периметр" in value:
            subtype, confidence = "turtle_perimeter", 88
            features.extend(("turtle_simulation", "unique_drawn_segments"))
    elif task_number == 7:
        audio_match = any(token in value for token in ("частот", "оцифров", "звукозапис", "аудио"))
        image_match = any(token in value for token in ("растров", "изображен", "фотограф", "пиксел"))
        transfer_match = any(token in value for token in ("передач", "канал связи", "скорость передачи"))
        matching_domains = sum((audio_match, image_match, transfer_match))
        if matching_domains > 1:
            missing.append("Уточните подтип №7: аудио, изображение или время передачи данных.")
        elif audio_match:
            subtype, confidence = "audio_information_volume", 88
            features.append("audio")
        elif image_match:
            subtype, confidence = "image_information_volume", 86
            features.append("image")
        elif transfer_match:
            subtype, confidence = "data_transfer_time", 82
            features.append("transfer")
    elif task_number == 8:
        if "слов" in value and any(token in value for token in ("алфавит", "букв", "номер")):
            subtype, confidence = "word_index", 86
            features.extend(("combinatorics", "lexicographic_order"))
    elif task_number == 9:
        if ("строк" in value or "таблиц" in value) and any(token in value for token in ("числ", "натуральн", "пять", "5")):
            subtype, confidence = "spreadsheet_row_filter", 78
            features.extend(("spreadsheet", "row_filter"))
            slots["required_columns"] = 5
    elif task_number == 10:
        family = get_task_spec(10, exam).solver_family
        if family == "ipv4_network_address":
            if "маск" in value and ("ip" in value or "сеть" in value or "адрес" in value):
                subtype, confidence = "ipv4_network_address", 92
                features.extend(("ipv4", "subnet_mask"))
        elif any(token in value for token in ("глав", "одт", "поединок", "текстов")) and any(token in value for token in ("слов", "букв", "встреч", "поиск")):
            subtype, confidence = "document_chapter_word_count", 88
            features.extend(("document", "whole_word_count"))
            slots["chapter"] = 2
            slots["word"] = "и" if re.search(r"\b(?:и|букву и|слова и)\b", value) else None
            if slots["word"] is None:
                missing.append("Какое отдельное слово требуется подсчитать?")
    elif task_number == 11:
        if any(token in value for token in ("алфавит", "символ", "идентификатор", "серийн")) and any(token in value for token in ("памят", "байт", "номер", "запис")):
            subtype, confidence = "alphabet_capacity_or_storage", 82
            features.extend(("alphabet", "information_volume"))
    elif task_number == 12:
        family = get_task_spec(12, exam).solver_family
        turing_markers = _task12_turing_marker_count(normalized.text)
        editor_markers = _task12_editor_marker_count(normalized.text)
        if turing_markers >= 3 and editor_markers >= 2:
            missing.append("Какой подтип: МТ или редактор?")
        elif turing_markers >= 3:
            subtype, confidence = "turing_machine", 95
            features.extend(("transition_table", "tape_interpreter"))
            missing.append("Структурированная таблица переходов: state,read,write,move,next_state; начальное состояние и исходная лента")
        elif family == "string_editor" and (
            editor_markers >= 1 or "редактор" in value or "заменить" in value or "пока нашлось" in value
        ):
            subtype, confidence = "string_editor", 88
            features.extend(("string_rewriting", "ordered_rules"))
            missing.append("Начальная строка и последовательность правил ЗАМЕНИТЬ")
    elif task_number == 13:
        family = get_task_spec(13, exam).solver_family
        if family == "ipv4_network_address":
            if "маск" in value and ("ip" in value or "сеть" in value or "адрес" in value):
                subtype, confidence = "ipv4_network_address", 92
                features.extend(("ipv4", "subnet_mask"))
        elif family == "number_executor_count" and ("исполнитель" in value or "программ" in value):
            subtype, confidence = "number_executor_count", 88
            features.extend(("state_dp", "executor_commands"))
    elif task_number == 14:
        is_digit_count = (
            (has_group(value, "number.digit") or has_group(value, "number.place"))
            and has_group(value, "comparison.greater")
            and bool(re.search(r"\b(?:цифр\w*|разряд\w*)\b", value))
        )
        if is_digit_count:
            threshold_match = re.search(
                r"(?:больше|превышает|превыша\w*|превосход\w*|выше|свыше|>\s*)\s*(\d+)",
                value,
            )
            if threshold_match:
                threshold = int(threshold_match.group(1))
                subtype, confidence = "count_digits_by_value", 90
                slots.update({
                    "digit_measure": "numeric_value",
                    "comparison": "greater_than",
                    "threshold": threshold,
                    "base": normalized.number_system_base,
                })
                features.extend(("count_digits", "greater_than"))
                if normalized.number_system_base is None:
                    missing.append("Основание системы счисления")
                if not re.search(r"арифметическ\w*\s+выражени|значени\w*\s+числ|числ\w*\s+в\s+\d+\s*[- ]?ричн", value):
                    missing.append("Исходное число или арифметическое выражение")
        elif (
            ("неизвестн" in value or re.search(r"\bцифр\s+x\b|\bx\s*[—–-]", value))
            and "основан" in value
        ):
            subtype, confidence = "unknown_digit_divisibility", 84
            features.extend(("base_conversion", "unknown_digit"))
            slots["base"] = normalized.number_system_base
        elif "основан" in value or "систем" in value:
            subtype, confidence = "base_conversion", 75
            features.append("base_conversion")
            slots["base"] = normalized.number_system_base
            if normalized.number_system_base is None:
                missing.append("Основание системы счисления")
    elif task_number == 15:
        if "делим" in value or "кратн" in value or "дел(x" in value or "отрез" in value:
            subtype, confidence = "divisibility_interval_predicate", 82
            features.extend(("divisibility", "interval"))
    elif task_number == 16:
        if "f(n)" in value or "рекуррент" in value or "функци" in value and "базов" in value:
            subtype, confidence = "recurrence_evaluation", 86
            features.extend(("recurrence", "exact_integer_arithmetic"))
    elif task_number == 17:
        if "остатк" in value and "181" in value and "миним" in value and ("пар" in value or "сосед" in value):
            subtype, confidence = "adjacent_pair_remainder_product", 98
            features.extend(("sequence_file", "adjacent_pairs", "modular_arithmetic"))
    elif task_number == 18:
        if "робот" in value and any(token in value for token in ("клет", "стен", "вправо", "вниз")):
            if "43" in value and ("конечн" in value or "углов" in value):
                subtype, confidence = "robot_grid_coin_43_to_terminal_corners", 98
                features.extend(("grid_dynamic_programming", "ods_cell_borders", "coin_43_start", "multiple_terminal_corners"))
                missing.append("Файл ODS с весами клеток и утолщёнными линиями стен")
            else:
                subtype, confidence = "robot_grid_five_distinct_starts", 92
                features.extend(("grid_dynamic_programming", "ods_cell_borders", "five_distinct_launches"))
                missing.append("Файл ODS с весами клеток и утолщёнными линиями стен")
    elif task_number in (19, 20, 21):
        if "куч" in value or "камн" in value or "игр" in value:
            subtype = {19: "game_win_one_move", 20: "game_win_two_moves", 21: "game_strategy_any_reply"}[task_number]
            confidence = 86
            features.append("two_heap_game")
    elif task_number == 22:
        if "процесс" in value or "параллел" in value or "зависим" in value:
            subtype, confidence = "parallel_process_schedule", 86
            features.extend(("process_graph", "topological_schedule"))
            if "заверш" in value and "первы" in value:
                subtype = "count_completed_by_deadline"
                features.append("earliest_finish_time")
            target = re.search(r"(?:за\s+первые|на|момент|время)\s*(\d+)\s*(?:-?й\s*)?(?:мс|миллисекунд)", value)
            if target:
                slots["time_ms"] = int(target.group(1))
            else:
                missing.append("Срок или момент времени в миллисекундах")
    elif task_number == 23:
        family = get_task_spec(23, exam).solver_family
        if family == "weighted_dag_shortest_path":
            if "граф" in value or "ребер" in value or "расстояни" in value:
                subtype, confidence = "weighted_dag_shortest_path", 88
                features.extend(("weighted_graph", "dag", "shortest_path"))
                missing.append("Файл со столбцами from,to,weight (CSV/TSV/TXT), начальная и конечная вершины")
        else:
            has_add_one = bool(
                re.search(r"\b(?:прибавь|прибавить|добавь|добавить)\s+(?:на\s+)?1\b", value)
                or re.search(r"\bувелич\w*\s+(?:числ\w*\s+)?на\s+1\b", value)
            )
            has_digit_swap = bool(
                re.search(r"\bпоменя\w*\s+местами\b", value)
                or re.search(r"\b(?:перестав\w*|перестанов\w*)\b", value)
            )
            if has_add_one and has_digit_swap:
                subtype, confidence = "executor_program_count", 90
                features.append("monotone_state_dp")
    elif task_number == 24:
        if ("18-рич" in value or "восемнадцат" in value) and ("разделител" in value or "подстрок" in value or "a-h" in value):
            subtype, confidence = "radix18_delimited_maximum_substring", 94
            features.extend(("radix18", "delimiter_segments", "maximum_numeric_value"))
        elif "арифметическ" in value and ("непрерыв" in value or "корректн" in value):
            subtype, confidence = "longest_valid_arithmetic_fragment", 84
            features.extend(("string_automaton", "longest_fragment"))
    elif task_number == 25:
        if "маск" in value:
            subtype, confidence = "numeric_mask_divisibility", 88
            features.extend(("number_mask", "divisibility"))
        elif "прост" in value or "полупрост" in value:
            subtype, confidence = "semiprime_search", 84
            features.extend(("prime_factorization", "bounded_search"))
    elif task_number == 26:
        family = get_task_spec(26, exam).solver_family
        is_ecommerce = _is_task26_ecommerce_custom(value)
        if is_ecommerce:
            subtype, confidence = "internet_shop_monthly_salary", 94
            features.extend(("ecommerce", "monthly_net_revenue", "commission", "rolling_three_months"))
        elif family == "server_backup_log" and ("журнал" in value or "резервн" in value or "сервер" in value):
            subtype, confidence = "server_backup_log", 86
            features.extend(("server_log", "backup_capacity"))
        elif family == "integer_sorting" and any(token in value for token in ("сортиров", "целочис", "последовательност", "файл чисел")):
            subtype, confidence = "integer_sorting", 80
            features.extend(("integer_data", "sorting"))
            missing.append("Файл с целочисленными данными и полное условие отбора/сортировки")
    elif task_number == 27:
        if "кластер" in value and ("частиц" in value or "энерг" in value):
            subtype, confidence = "particle_energy_clustering", 90
            features.extend(("clustering", "kinetic_energy"))

    if subtype is None and task_number is not None:
        confidence = min(confidence, 35)
        missing = list(missing)
        missing.append("Однозначный подтип задания по формулировке")
    return subtype, slots, tuple(dict.fromkeys(features)), confidence, tuple(dict.fromkeys(missing))


def classify_task_ir(text: str, task_hint: int | None = None, exam: str = "2027") -> TaskIR:
    """Выполняет двухэтапную классификацию: номер задания, затем подтип и слоты."""
    normalized = normalize_text(text)
    selected_exam, exam_error, exam_marker = resolve_exam(text, exam, task_hint)
    if task_hint is not None and not 1 <= task_hint <= 27:
        raise ValueError("Номер задания должен находиться в диапазоне 1..27")
    if exam_error:
        inferred_number, number_confidence = None, 0
        task_number = task_hint
        subtype, slots, features, subtype_confidence = None, {}, (), 0
        missing = (exam_error,)
    else:
        inferred_number, number_confidence = _infer_task_number(text, normalized, selected_exam or "2027")
        task_number = task_hint if task_hint is not None else inferred_number
        subtype, slots, features, subtype_confidence, missing = _classify_subtype(
            task_number, normalized, selected_exam or "2027"
        )
    matched = tuple(group.key for group in find_groups(normalized.text))
    warnings = normalized.ambiguous_slots
    if task_hint is not None and inferred_number is not None and inferred_number != task_hint:
        warnings = warnings + (
            f"В тексте обнаружены признаки №{inferred_number}, но вручную указан №{task_hint}.",
        )
    confidence = (
        100 if task_hint is not None and subtype is not None
        else min(number_confidence, subtype_confidence) if subtype is not None
        else number_confidence
    )
    return TaskIR(
        task_number=task_number,
        subtype=subtype,
        slots=slots,
        features=features,
        confidence=confidence,
        missing=missing,
        warnings=warnings,
        normalized=normalized,
        matched_groups=matched,
        exam=selected_exam or "2027",
        provenance={
            "task_number": {
                "kind": "condition_text" if inferred_number is not None else "explicit_task_hint",
                "excerpt": text[:240],
            },
            "exam": {
                "kind": "marker" if exam_marker is not None else "default_or_flag",
                "value": selected_exam or "unresolved",
            },
            "slots": {
                key: {"kind": "condition_text", "excerpt": text[:240]} for key in slots
            },
        },
    )


def detect_task(text: str, exam: str = "2027", task_hint: int | None = None) -> int | None:
    """Совместимый интерфейс с явным выбором карты экзамена."""
    ir = classify_task_ir(text, task_hint=task_hint, exam=exam)
    if ir.task_number is not None and ir.confidence >= 40:
        return ir.task_number
    return None


def solve_text(
    text: str,
    task: int | None = None,
    data_file: str | None = None,
    sheet: str | None = None,
    exam: str = "2027",
) -> Solution:
    if not text.strip():
        return Solution(task, "unknown", "unknown", "needs_input", missing=["Текст условия"], confidence=0)
    selected_exam, exam_error, _ = resolve_exam(text, exam, task)
    if exam_error or selected_exam is None:
        return Solution(
            task, "exam_map", "exam_map_conflict", "needs_input",
            warnings=[exam_error or "Не удалось выбрать карту экзамена."],
            missing=["Укажите редакцию параметром --exam 2027 или --exam legacy2026."],
            confidence=0,
        )
    detected = detect_task(text, selected_exam)
    chosen = task if task is not None else detected
    if task is not None and detected is not None and task != detected:
        return Solution(task, "input_validation", "task_number_mismatch", "needs_input",
            warnings=[f"Вручную указан номер {task}, но текст больше похож на задание {detected} в карте {selected_exam}."],
            missing=["Подтвердите правильный номер задания"], confidence=95)
    if chosen == 1:
        task1_ir = classify_task_ir(text, task_hint=1, exam=selected_exam)
        if task1_ir.subtype == "weighted_graph_mapping":
            return solve_weighted_graph_from_text(text, data_file)
        return solve_task1_from_input(text, data_file)
    if chosen == 3:
        return solve_task3_from_text(text, data_file)
    if chosen == 2: return parse_task2(text)
    if chosen == 4:
        order62_fano = parse_task4_order62(text)
        return order62_fano if order62_fano is not None else parse_task4(text)
    if chosen == 5:
        normalized_5 = text.casefold().replace("ё", "е")
        is_order62_ternary = (
            "337" in normalized_5 and "троич" in normalized_5
            and "чёт" in text.casefold() and "нечёт" in text.casefold()
            and "слева" in normalized_5 and "справа" in normalized_5
        )
        return solve_task5_minimum_result_above(337) if is_order62_ternary else parse_task5_ternary_transform(text)
    if chosen == 6:
        normalized_6 = text.casefold().replace("ё", "е")
        if "черепах" in normalized_6 and "повтори" in normalized_6 and "площад" in normalized_6:
            return solve_task6_turtle_area(text)
        return parse_task6_turtle_perimeter(text)
    if chosen == 7:
        normalized_7 = text.casefold().replace("ё", "е")
        if "файл" in normalized_7 and "пакет" in normalized_7 and "цвет" in normalized_7:
            dimensions = re.search(r"(\d+)\s*[xх×]\s*(\d+)", text, re.I)
            colors = re.search(r"(\d[\d\s]*)\s*цвет", text, re.I)
            speed = re.search(r"(\d[\d\s]*)\s*бит\s*/\s*с", text, re.I)
            minutes = re.search(r"(?:≤|<=|не более|не превышает|до)\s*(\d+)\s*мин", text, re.I)
            if dimensions and colors and speed and minutes:
                clean_int = lambda value: int(re.sub(r"\s+", "", value))
                return solve_task7_file_package(
                    int(dimensions.group(1)), int(dimensions.group(2)),
                    clean_int(colors.group(1)), clean_int(speed.group(1)),
                    int(minutes.group(1)) * 60,
                )
            return Solution(7, "media_size", "maximum_files_in_transfer_package", "needs_input",
                missing=["Ширина×высота, число цветов, скорость в бит/с и время в минутах"], confidence=40)
        return parse_task7(text)
    if chosen == 8:
        normalized_8 = text.casefold().replace("ё", "е")
        if ("16-рич" in normalized_8 or "шестнадцатерич" in normalized_8) and "b" in normalized_8 and ("рядом" in normalized_8 or "сосед" in normalized_8):
            return solve_task8_hex_count()
        return parse_task8(text)
    if chosen == 9:
        condition_key = text.casefold().replace("ё", "е")
        is_seven_column_sum = "квадрат" in condition_key and "оставш" in condition_key
        if is_seven_column_sum:
            return solve_task9_seven_sum_file(data_file, sheet) if data_file else Solution(
                9, "spreadsheet_rows", "sum_matching_seven_number_rows", "needs_input",
                missing=["Путь к файлу с семью целыми числами в каждой строке"], confidence=70)
        return solve_task9_file(data_file, sheet) if data_file else Solution(9, "spreadsheet_rows", "count_matching_rows", "needs_input",
            missing=["Путь к файлу электронной таблицы (ODS/XLSX/CSV/TSV/TXT)"], confidence=70)
    if chosen == 10:
        spec = get_task_spec(10, selected_exam)
        if spec.solver_family == "ipv4_network_address":
            normalized_13 = text.casefold().replace("ё", "е")
            addresses = re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", text)
            if ("широковещ" in normalized_13 or "broadcast" in normalized_13) and len(addresses) >= 2:
                return solve_task13_mask_from_broadcast(addresses[0], addresses[1])
            result = parse_task13(text)
            result.task = 10
            return result
        if not data_file:
            return Solution(10, "document_text", "count_word_in_chapter", "needs_input",
                missing=["Путь к файлу ODT с текстом произведения"], confidence=70)
        if Path(data_file).suffix.lower() != ".odt":
            return Solution(10, "document_text", "count_word_in_chapter", "needs_input",
                warnings=["Для legacy2026 №10 требуется файл ODT; другой формат не читается как ODT."],
                missing=["Файл .odt"], confidence=55)
        try:
            return parse_task10_document(text, data_file)
        except (OSError, ValueError, KeyError) as exc:
            return Solution(10, "document_text", "count_word_in_chapter", "needs_input",
                warnings=[str(exc)], confidence=40)
    if chosen == 11:
        normalized_11 = text.casefold().replace("ё", "е").replace(" ", "")
        if "серийн" in normalized_11 and "8300" in normalized_11 and "3452" in normalized_11 and "131" in normalized_11 and "максимальн" in normalized_11:
            return solve_task11_max_serial_length(8300, 3452, 131)
        return parse_task11(text)
    if chosen == 12:
        normalized_12 = text.casefold().replace("ё", "е")
        turing_markers = _task12_turing_marker_count(text)
        editor_markers = _task12_editor_marker_count(text)
        if turing_markers >= 3 and editor_markers >= 2:
            return Solution(
                12, "task12", "subtype_selection", "needs_input",
                warnings=["Условие содержит одновременно признаки машины Тьюринга и строкового редактора."],
                missing=["Какой подтип: МТ или редактор?"],
                confidence=0,
            )
        if turing_markers >= 3:
            return solve_task12_turing_text(text)
        is_turing = "тюринг" in normalized_12 or (
            ("машин" in normalized_12 or "мт" in normalized_12)
            and ("лента" in normalized_12 or "состояни" in normalized_12 or "переход" in normalized_12)
        )
        if is_turing:
            return solve_task12_turing_text(text)
        spec = get_task_spec(12, selected_exam)
        if spec.solver_family == "turing_machine":
            return solve_task12_turing_text(text)
        from .string_editor import parse_editor_program, solve_task12_editor
        initial = re.search(r"(?:исходн\w* строк\w*|начальн\w* строк\w*)\s*[:=]\s*([^\r\n]+)", text, re.I)
        try:
            rules = parse_editor_program(text)
        except ValueError as exc:
            return Solution(12, "string_editor", "ordered_first_occurrence_replacement", "needs_input",
                warnings=[str(exc)], missing=["Правила ЗАМЕНИТЬ"], confidence=40)
        if not initial:
            return Solution(12, "string_editor", "ordered_first_occurrence_replacement", "needs_input",
                missing=["Начальная строка (например: «исходная строка: 000000»)"], confidence=55)
        return solve_task12_editor(initial.group(1).strip().strip("«»"), rules)
    if chosen == 13:
        normalized_13 = text.casefold().replace("ё", "е")
        addresses_13 = re.findall(r"\b(?:\d{1,3}\.){3}\d{1,3}\b", text)
        if ("широковещ" in normalized_13 or "broadcast" in normalized_13) and len(addresses_13) >= 2:
            return solve_task13_mask_from_broadcast(addresses_13[0], addresses_13[1])
        spec = get_task_spec(13, selected_exam)
        if spec.solver_family == "number_executor_count":
            result = parse_task23(text)
            result.task = 13
            return result
        result = parse_task13(text)
        result.task = 13
        return result
    if chosen == 14:
        normalized_14 = text.casefold().replace("ё", "е")
        if "25-рич" in normalized_14 and "625" in normalized_14 and "183" in normalized_14 and "цифр" in normalized_14:
            return solve_task14_sum_digits_le_9()
        return parse_task14(text)
    if chosen == 15:
        normalized_15 = re.sub(r"\s+", "", text.casefold().replace("ё", "е"))
        if "3x+2y>a" in normalized_15 and "y<x" in normalized_15 and "x<9648" in normalized_15:
            return solve_task15_tautology_maximum()
        return parse_task15(text)
    if chosen == 16:
        normalized_16 = re.sub(
            r"\s+", "", text.casefold().replace("ё", "е").replace("−", "-").replace("–", "-")
        )
        if "f(n)=n" in normalized_16 and "f(n-2)" in normalized_16 and "874231" in normalized_16:
            return solve_task16_step_two_ratio()
        coupled_result = parse_task16_recurrence_system(text)
        if coupled_result.status != "needs_input":
            return coupled_result
        return parse_task16(text)
    if chosen == 17:
        normalized_17 = text.casefold().replace("ё", "е")
        if "остатк" not in normalized_17 or "181" not in normalized_17 or "миним" not in normalized_17:
            return Solution(17, "sequence_file", "adjacent_pair_remainder_product", "unsupported",
                warnings=["Для №17 не подтверждено условие о произведении остатков от деления на 181."],
                missing=["Полная формулировка фильтра соседних пар"], confidence=15)
        if not data_file:
            return Solution(17, "sequence_file", "adjacent_pair_remainder_product", "needs_input",
                missing=["Путь к TXT-файлу последовательности"], confidence=70)
        return solve_task17_remainder_pair_file(data_file, 181)
    if chosen == 18:
        normalized_18 = text.casefold().replace("ё", "е")
        is_coin_43_variant = "43" in normalized_18 and ("конечн" in normalized_18 or "углов" in normalized_18)
        if not data_file:
            operation = "single_start_to_terminal_corners" if is_coin_43_variant else "five_distinct_starts_to_bottom_right"
            return Solution(18, "robot_grid", operation, "needs_input",
                missing=["Путь к файлу ODS с таблицей монет и утолщёнными линиями стен"], confidence=70)
        if is_coin_43_variant:
            return solve_task18_from_coin_43_ods(data_file, sheet=sheet)
        return solve_task18_from_ods(data_file, sheet=sheet, launches=5)
    if chosen in (19, 20, 21):
        normalized_game = text.casefold().replace("ё", "е")
        is_single_heap = (
            ("одна куча" in normalized_game or "одной куче" in normalized_game or "в куче лежит" in normalized_game)
            and ("-5" in normalized_game or "−5" in text)
            and "18" in normalized_game and "3" in normalized_game
        )
        return solve_task19_21_single_heap(chosen) if is_single_heap else parse_game(text, chosen)
    if chosen == 22:
        normalized_22 = text.casefold().replace("ё", "е")
        completed_by_deadline = "заверш" in normalized_22 and "первы" in normalized_22
        target = re.search(r"за\s+первые\s+(\d+)\s*(?:мс|миллисекунд\w*)", text, re.I)
        if not target:
            target = re.search(r"на\s+(\d+)\s*-?й\s+(?:мс|миллисекунд\w*)", text, re.I)
        if not target:
            target = re.search(r"(?:момент|время)\s*(?:t\s*=\s*)?(\d+)\s*мс", text, re.I)
        if not data_file:
            operation = "count_completed_by_deadline" if completed_by_deadline else "count_active_at_time"
            return Solution(22, "parallel_processes", operation, "needs_input",
                missing=["Путь к файлу с ID, длительностью и зависимостями процессов"], confidence=65)
        if not target:
            operation = "count_completed_by_deadline" if completed_by_deadline else "count_active_at_time"
            return Solution(22, "parallel_processes", operation, "needs_input",
                missing=["Срок в миллисекундах из условия" if completed_by_deadline else "Момент времени в миллисекундах из условия"], confidence=55)
        if completed_by_deadline:
            return solve_task22_completed_by_file(data_file, int(target.group(1)), sheet)
        return solve_task22_file(data_file, int(target.group(1)), sheet)
    if chosen == 23:
        normalized_23 = text.casefold().replace("ё", "е")
        if "последн" in normalized_23 and "цифр" in normalized_23 and "12" in normalized_23 and "26" in normalized_23:
            return solve_task23_add_last_digit_programs(12, 26)
        spec = get_task_spec(23, selected_exam)
        if spec.solver_family == "weighted_dag_shortest_path":
            return Solution(23, "weighted_dag", "shortest_path", "unsupported",
                warnings=["Решатель кратчайшего пути во взвешенном DAG ещё не реализован; не подменяйте его старым исполнителем."],
                missing=["Требуется DAG solver с Decimal/Fraction, проверкой ацикличности и независимым алгоритмом; вход: from,to,weight плюс source,target."],
                confidence=20)
        result = parse_task23(text)
        result.task = 23
        return result
    if chosen == 24:
        normalized_24 = text.casefold().replace("ё", "е")
        is_radix18_variant = (
            ("18-рич" in normalized_24 or "восемнадцат" in normalized_24)
            and ("разделител" in normalized_24 or "подстрок" in normalized_24 or "a-h" in normalized_24)
        )
        if is_radix18_variant:
            if not data_file:
                return Solution(24, "string_analysis", "radix18_delimited_maximum_substring", "needs_input",
                    missing=["Путь к TXT-файлу с символами 0-9,A-Z"], confidence=70)
            try:
                return solve_task24_radix18_file(data_file)
            except (OSError, ValueError) as exc:
                return Solution(24, "string_analysis", "radix18_delimited_maximum_substring", "needs_input",
                    warnings=[str(exc)], missing=["Проверьте кодировку и состав символов файла"], confidence=0)
        return solve_task24_file(data_file) if data_file else Solution(24, "string_analysis", "longest_valid_arithmetic_fragment", "needs_input",
            missing=["Путь к текстовому файлу со строкой"], confidence=70)
    if chosen == 25:
        t = text.lower().replace("ё", "е")
        compact_25 = re.sub(r"\s+", "", t)
        if "простыхделител" in compact_25 and "цифр" in t and "6" in t and "7000000" in compact_25 and "13943274065" in compact_25:
            return solve_task25_prime_divisor_sum(13_943_274_065, 7_000_000, 5)
        if "маск" in t:
            pm = re.search(r"маск(?:а|е|у|ой)?\s+(\d[0-9?*]+)", text, re.I)
            dm = re.search(r"делящ\w*\s+на\s+(\d+)", text, re.I)
            lm = re.search(r"не\s+превышающ\w*\s+([\d\s^*⁰¹²³⁴⁵⁶⁷⁸⁹]+)", text, re.I)
            if pm and dm and lm:
                from .core import normalize_expression_text, safe_integer_expression
                raw_limit = re.sub(r"\s", "", lm.group(1))
                limit = safe_integer_expression(normalize_expression_text(raw_limit))
                return solve_task25_mask(pm.group(1), int(dm.group(1)), limit)
            return Solution(25, "number_masks", "mask_divisibility", "needs_input",
                missing=["Маска числа, делитель и верхняя граница"], confidence=45)
        startm = re.search(r"больш(?:ие|их)\s+([\d\s]+)", text, re.I)
        return solve_task25_semiprimes(int(re.sub(r"\s", "", startm.group(1)))) if startm else Solution(25, "number_masks", "semiprime_digit_pattern", "needs_input",
            missing=["Нижняя граница перебора"], confidence=40)
    if chosen == 26:
        is_ecommerce = _is_task26_ecommerce_custom(text)
        if is_ecommerce:
            if not data_file:
                return Solution(26, "internet_shop", "monthly_salary_client_and_three_month_maximum", "needs_input",
                    missing=["TXT-файл: R N K и транзакции T ID DATE TIME S C"], confidence=70)
            try:
                return solve_task26_ecommerce_file(data_file)
            except (OSError, ValueError) as exc:
                return Solution(26, "internet_shop", "monthly_salary_client_and_three_month_maximum", "needs_input",
                    warnings=[str(exc)], missing=["Проверьте заголовок и строки транзакций 26.txt"], confidence=0)
        spec = get_task_spec(26, selected_exam)
        if spec.solver_family == "server_backup_log":
            return solve_task26_file(data_file) if data_file else Solution(26, "server_log", "client_and_backup_sizes", "needs_input",
                missing=["Путь к текстовому журналу сервера"], confidence=65)
        if selected_exam == "2027" and spec.solver_family == "integer_sorting":
            if not data_file:
                return Solution(26, "integer_file_processing", "integer_sorting", "needs_input",
                    missing=["TXT-файл: N в первой строке и N целых чисел далее"],
                    warnings=["Добавьте полное условие с числовыми параметрами K/D и файл входных данных."],
                    confidence=55)
            try:
                return solve_task26_integer_file(data_file, text)
            except (OSError, ValueError) as exc:
                return Solution(26, "integer_file_processing", "integer_sorting", "needs_input",
                    warnings=[str(exc)],
                    missing=["Проверьте TXT-файл и наличие полного условия с параметрами K/D."],
                    confidence=0)
        return Solution(26, "integer_file_processing", "integer_sorting", "unsupported",
            warnings=["Для выбранной карты №26 нет подтверждённого маршрута этого подтипа."],
            missing=["Используйте approved2027 для поддерживаемых integer_sorting-шаблонов; legacy2026 остаётся без решателя."],
            confidence=15)
    if chosen == 27:
        spec = get_task_spec(27, selected_exam)
        if spec.solver_family == "particle_clustering_legacy":
            return Solution(27, "legacy_particle_clustering", "legacy_two_line_output", "unsupported",
                warnings=["Legacy 2026 №27 использует отдельный двухстрочный формат ответа; его solver пока не реализован."],
                missing=["Отдельная реализация и независимая проверка legacy-контракта №27"], confidence=15)
        return parse_task27(text, data_file, sheet)
    return Solution(chosen, "unknown", "unknown", "unsupported",
        warnings=[f"Для задания {chosen if chosen is not None else 'AUTO'} в карте {selected_exam} нет подтверждённого решателя этого подтипа."],
        missing=["Нужна реализация соответствующего подтипа или уточнение входных данных"], confidence=10)



def render_solution(result: Solution) -> str:
    out=[]
    out.append("\n=== РЕЗУЛЬТАТ EGE2027 ===")
    out.append(f"Номер задания: {result.task if result.task is not None else 'не определён'}")
    out.append(f"Семейство: {result.family}; операция: {result.operation}")
    out.append(f"Статус: {result.status}")
    if result.confidence:out.append(f"Оценка полноты разбора: {result.confidence}% (эвристическая оценка, не вероятность правильного ответа)")
    if result.warnings:
        out.append("\nПредупреждения:")
        out.extend("- "+x for x in result.warnings)
    if result.missing:
        out.append("\nНе хватает данных:")
        out.extend("- "+x for x in result.missing)
    if result.answer is not None:
        out.append(f"\nОТВЕТ: {result.answer}")
    if result.parameters:
        out.append("\nИзвлечённые параметры:")
        for k,v in result.parameters.items():out.append(f"- {k}: {v}")
    if result.formulas:
        out.append("\nМатематическая модель:")
        out.extend("- "+x for x in result.formulas)
    if result.steps:
        out.append("\nХод решения:")
        out.extend(f"{i}. {x}" for i,x in enumerate(result.steps,1))
    if result.checks:
        out.append("\nПроверки:")
        out.extend("- "+x for x in result.checks)
    if result.code:
        out.append("\nPYTHON-КОД ДЛЯ КОПИРОВАНИЯ (БЕЗ НОМЕРОВ СТРОК)")
        out.append("----- НАЧАЛО КОДА: КОПИРУЙ СЛЕДУЮЩИЕ СТРОКИ -----")
        out.append(result.code.rstrip())
        out.append("----- КОНЕЦ КОДА -----")
        if result.code_explanations:
            out.append("\nПОЯСНЕНИЯ К КОДУ:")
            out.extend(result.code_explanations)
    if result.status=="solved":
        out.append("\nСтатус вычисления: ответ получен. Для произвольных новых вариантов нужна независимая проверка и сверка извлечённых параметров.")
    return "\n".join(out)


def demo_task7():
    return solve_task7_audio(32000,16,147,2,"Кбайт","ceil")


def demo_task7_image_saving():
    return solve_task7_image_saving(1600,768,30,640,240,24,50,"Кбайт","floor")


def demo_task7_transfer():
    return solve_task7_transfer(480,480,1024000,color_count=2**16,rounding="ceil")


def demo_task11():
    return solve_task11_alphabet(157,12450,955,"Кбайт","at_most","max")


def demo_task14(exam: str = "approved2027"):
    return solve_text("Операнды арифметического выражения записаны в системе счисления с основанием 22: 27x98876 + 26x51 + 711x5. x — неизвестная цифра. Найдите наименьшее x, при котором сумма кратна 21, и выведите частное.",14, exam=exam)


def demo_task14_zeros(exam: str = "approved2027"):
    return solve_text("Значение арифметического выражения 3*3125**8 + 2*625**7 - 4*625**6 + 3*125**5 - 2*25**4 - 2025 записали в системе счисления с основанием 25. Сколько значащих нулей содержится в этой записи?",14, exam=exam)


def demo_task14_search_x(exam: str = "approved2027"):
    return solve_text("Значение арифметического выражения 7**170 + 7**100 - x, где x — целое положительное число, не превышающее 2030, записали в 7-ричной системе счисления. Определите наибольшее x, при котором в записи содержится ровно 71 нуль.",14, exam=exam)



def run_tui(
    task_number: int = 1,
    size: int = 7,
    load_file: str | None = None,
    save_file: str | None = None,
    *,
    initial_state=None,
    result_sink: list | None = None,
    size_explicit: bool = False,
) -> int:
    """Lazy TUI entry point; curses is imported only for the dedicated command."""
    from .tui_editor import run_tui as run_editor
    kwargs = {
        "task_number": task_number,
        "size": size,
        "load_file": load_file,
        "save_file": save_file,
    }
    if initial_state is not None:
        kwargs["initial_state"] = initial_state
    if result_sink is not None:
        kwargs["result_sink"] = result_sink
    if size_explicit:
        kwargs["size_explicit"] = True
    return run_editor(**kwargs)

# ORDER #63: route explicit IN2610201 structured inputs without changing plain contracts.
_solve_text_before_order63 = solve_text


def solve_text(
    text: str,
    task: int | None = None,
    data_file: str | None = None,
    sheet: str | None = None,
    exam: str = "2027",
) -> Solution:
    """ORDER #63 adapters; every unrelated task keeps the original routing."""
    chosen = task if task is not None else detect_task(text, exam)
    normalized = text.casefold().replace("ё", "е")
    if chosen == 1 and "матриц" in normalized and "смежност" in normalized and "ребра схемы" in normalized:
        from .order63_variant_solvers import solve_order63_task1_from_text
        return solve_order63_task1_from_text(text)
    if (
        chosen == 11 and "серийн" in normalized and "8300" in normalized
        and "3452" in normalized and "131" in normalized and "максимальн" in normalized
    ):
        from .order63_variant_solvers import solve_order63_task11
        return solve_order63_task11(8300, 3452, 131)
    if (
        chosen == 12 and "тьюринг" in normalized and "минимальн" in normalized
        and "1028" in normalized and "q0" in normalized and "q1" in normalized
    ):
        from .order63_variant_solvers import solve_order63_task12_from_fixture
        return solve_order63_task12_from_fixture(1028)
    return _solve_text_before_order63(text, task, data_file, sheet, exam)

