"""Единый реестр подтипов и статусов покрытия заданий ЕГЭ 1–27.

Статус относится к конкретной карте/подтипу, а не ко всем вариантам номера.
"""
from __future__ import annotations

from .exam_map import normalize_exam

SCHEMA_VERSION = "1.0"
ALLOWED_STATUSES = frozenset({"supported", "partial", "file_partial", "helper_only", "not_ready"})
EXAM_KEYS = ("approved2027", "legacy2026", "perspective")

# Статусы перенесены из действующего каталога v4-success без изменения значений.
_APPROVED = {
    1: "partial", 2: "partial", 3: "supported", 4: "partial",
    5: "helper_only", 6: "helper_only", 7: "supported", 8: "partial",
    9: "supported", 10: "supported", 11: "supported", 12: "helper_only",
    13: "supported", 14: "supported", 15: "supported", 16: "supported",
    17: "helper_only", 18: "supported", 19: "partial", 20: "partial",
    21: "partial", 22: "file_partial", 23: "supported", 24: "file_partial",
    25: "partial", 26: "supported", 27: "supported",
}
_LEGACY = {**_APPROVED, 26: "not_ready", 27: "not_ready"}
_PERSPECTIVE = {
    1: "partial", 2: "partial", 3: "helper_only", 4: "partial",
    5: "helper_only", 6: "helper_only", 7: "partial", 8: "partial",
    9: "file_partial", 10: "partial", 11: "partial", 12: "helper_only",
    13: "partial", 14: "partial", 15: "partial", 16: "helper_only",
    17: "helper_only", 18: "helper_only", 19: "partial", 20: "partial",
    21: "partial", 22: "file_partial", 23: "not_ready", 24: "file_partial",
    25: "partial", 26: "supported", 27: "file_partial",
}

# number, description, subtypes, parser, solver, verifier, verifier_kind, formats, notes
_TASK_DATA = (
    (1, "Сопоставление дорожного графа и таблицы расстояний", ["weighted_graph_mapping"],
     "task1_classifier.classify_task1_subtype; solvers_v4_tasks.parse_task1_question",
     "solvers_v4_tasks.solve_task1_graph; weighted_graph.solve_weighted_graph_from_text; graph_input.solve_task1_from_input",
     "solvers_v4_tasks.verify_task1_uniqueness", "runtime_independent",
     ["text", "tui", "ods", "edge_list", "distance_matrix"],
     "TUI вводит матрицу расстояний, степени буквенных вершин и вопрос; ODS поддерживает загрузку/сохранение. Сопоставление основано на степенях и наличии запрошенных дорог; OCR/извлечение полного исходного графа из рисунка не заявлено, неоднозначность не угадывается."),
    (2, "Логическая функция и фрагмент таблицы истинности", ["truth_table_column_order"],
     "solvers_v3.parse_task2", "solvers_v3.solve_task2_truth_table", "tests.test_task2_boolean_table",
     "test_oracle_only", ["text", "truth_table_fragment"], "Покрытие ограничено распознаваемыми логическими выражениями и фрагментами таблицы."),
    (3, "Реляционная база данных и связанные таблицы", ["relational_join_aggregate"],
     "task3_pipeline.solve_task3_from_text", "task3_pipeline.solve_task3_from_text",
     "task3_relational.verify_join_aggregate_bruteforce", "runtime_independent", ["text", "csv", "ods", "xlsx"],
     "Автоматический разбор произвольной схемы и всех связей между таблицами не подтверждён."),
    (4, "Кодирование по условию Фано", ["binary_prefix_code"],
     "solvers_v3.parse_task4", "solvers_v3.solve_task4_fano", "tests.test_order47_fano_complete",
     "test_oracle_only", ["text"], "Поддерживается проверенное подмножество формулировок и ограничений кодов."),
    (5, "Условное преобразование троичной записи", ["ternary_transform"],
     "solvers_v3.parse_task5_ternary_transform", "solvers_v3.solve_task5_ternary_transform",
     "tests.test_order47_ternary; tests.test_task5_binary_transform", "test_oracle_only", ["text"],
     "Подтверждён троичный подтип; другие варианты преобразования требуют отдельной реализации."),
    (6, "Черепаха: периметр объединённых нарисованных отрезков", ["turtle_perimeter"],
     "solvers_v3.parse_task6_turtle_perimeter", "solvers_v3.solve_task6_turtle_perimeter",
     "tests.test_order47_turtle_perimeter; tests.test_task6_turtle_geometry", "test_oracle_only", ["text"],
     "Поддерживается описанный набор команд и подсчёт уникальных нарисованных отрезков."),
    (7, "Объём звуковой или графической информации", ["audio_information_volume", "image_information_volume", "data_transfer_time"],
     "solvers_714.parse_task7", "solvers_714.solve_task7_audio; solve_task7_image_saving; solve_task7_transfer",
     "tests.test_order47_media_memory; tests.test_tasks_7_11_14", "test_oracle_only", ["text"],
     "Статус покрывает перечисленные аудио-, графические и передаточные подтипы, а не любые задачи на информацию."),
    (8, "Комбинаторика и нумерация слов", ["word_index"],
     "solvers_v3.parse_task8", "solvers_v3.solve_task8_words", "tests.test_order47_semantic_parsers",
     "test_oracle_only", ["text"], "Поддерживается ограниченное подмножество ограничений на слова и их порядок."),
    (9, "Обработка строк электронной таблицы", ["spreadsheet_row_filter"],
     "engine.solve_text (file routing)", "solvers_v3.solve_task9_file", "tests.test_phase4_spreadsheet_regressions",
     "test_oracle_only", ["text", "ods", "xlsx", "csv", "tsv", "txt"],
     "Проверен конкретный контракт строк с пятью числами; универсальная схема произвольной книги не заявляется."),
    (10, "Информационный поиск в текстовом документе", ["document_chapter_word_count"],
     "solvers_v3.parse_task10_document", "solvers_v3.solve_task10_document", "tests.test_order47_semantic_parsers",
     "test_oracle_only", ["text", "odt"],
     "Это approved2027/legacy2026 подтип. В perspective №10 является задачей IPv4."),
    (11, "Информационный объём и мощность алфавита", ["alphabet_capacity_or_storage"],
     "solvers_714.parse_task11", "solvers_714.solve_task11_alphabet", "tests.test_order47_media_memory",
     "test_oracle_only", ["text"], "Поддерживаются проверенные подтипы хранения идентификаторов и мощности алфавита."),
    (12, "Исполнение алгоритма фиксированного исполнителя — строковый редактор", ["string_editor", "turing_machine"],
     "string_editor.parse_editor_program", "string_editor.solve_task12_editor", "string_editor.verify_editor_run",
     "runtime_independent", ["text", "structured_transition_table"],
     "В approved2027 реализован строковый редактор. Машина Тьюринга относится к perspective и не подключена в CLI."),
    (13, "IPv4: определение адреса сети по IP-адресу и маске", ["ipv4_network_address", "number_executor_count"],
     "solvers_v3.parse_task13", "solvers_v3.solve_task13_ip_mask", "tests.test_order47_semantic_parsers",
     "test_oracle_only", ["text"], "В perspective №13 — числовой исполнитель; основной approved2027 подтип — IPv4."),
    (14, "Позиционные системы счисления", ["base_conversion", "count_digits_by_value", "unknown_digit_divisibility"],
     "solvers_714.parse_task14", "solvers_714.parse_task14 (parse-and-solve)", "tests.test_tasks_7_11_14",
     "test_oracle_only", ["text"], "Подтверждены отдельные подтипы точной целочисленной арифметики и поиска цифры/параметра."),
    (15, "Логические выражения с делимостью и интервалом", ["divisibility_predicate", "logic_inequality"],
     "solvers_v3.parse_task15", "solvers_v3.solve_task15_logic_inequality; solve_task15_divisibility_interval",
     "tests.test_order47_logic_inequality", "test_oracle_only", ["text"],
     "Поддерживается параметризованное подмножество предикатов; произвольные кванторы не заявляются."),
    (16, "Рекуррентные функции и вычисление значения", ["recurrence", "coupled_recurrence_system"],
     "task16_recurrence_system.parse_task16_recurrence_system; solvers_v3.parse_task16",
     "task16_recurrence_system.parse_task16_recurrence_system; solvers_v3.solve_task16_recurrence",
     "tests.test_golden_recurrence; tests.test_task16_recurrence_system", "test_oracle_only", ["text"],
     "Проверено сопряжённое рекуррентное семейство и отдельный старый подтип; не все возможные системы."),
    (17, "Пары элементов последовательности из файла", ["sequence_windows"],
     "sequence_windows.iter_integers; WindowCondition", "sequence_windows.solve_task17_sequence_file",
     "sequence_windows.verify_windows_bruteforce", "runtime_independent", ["text", "txt", "csv"],
     "Есть потоковое вычислительное ядро и brute-force verifier, но №17 не маршрутизирован в engine.solve_text."),
    (18, "Робот на поле с внутренними стенами", ["robot_grid"],
     "robot_grid_ods.read_robot_grid_ods", "robot_grid_ods.solve_task18_from_ods",
     "robot_grid.verify_robot_paths_bruteforce; robot_grid.verify_robot_paths_reverse_dp",
     "runtime_independent", ["text", "ods"], "Работает ODS-конвейер; отдельный TUI для №18 не требуется."),
    (19, "Теория игр: выигрыш первым ходом", ["two_heap_game_first_move"],
     "solvers_v3.parse_game", "solvers_v3.solve_tasks19_21_game", "tests.test_v3_new_tasks; tests.test_order25_expanded",
     "test_oracle_only", ["text"], "Поддерживаются отдельные контракты игры с двумя кучами."),
    (20, "Теория игр: гарантированная победа вторым ходом", ["two_heap_game_second_move"],
     "solvers_v3.parse_game", "solvers_v3.solve_tasks19_21_game", "tests.test_v3_new_tasks; tests.test_order25_expanded",
     "test_oracle_only", ["text"], "Поддерживаются отдельные контракты игры с двумя кучами."),
    (21, "Теория игр: стратегия при любом ходе соперника", ["two_heap_game_strategy"],
     "solvers_v3.parse_game", "solvers_v3.solve_tasks19_21_game", "tests.test_v3_new_tasks; tests.test_order25_expanded",
     "test_oracle_only", ["text"], "Поддерживаются отдельные контракты игры с двумя кучами."),
    (22, "Параллельные процессы и зависимости", ["process_schedule"],
     "engine.solve_text (time extraction); solvers_v3.solve_task22_file", "solvers_v3.solve_task22_file",
     "tests.test_topological_order", "test_oracle_only", ["text", "csv", "ods", "xlsx"],
     "Файловый подтип реализован; сложные зависимости и граничные модели требуют расширения."),
    (23, "Анализ выполнения алгоритма / числовой исполнитель", ["number_executor_count", "weighted_dag_shortest_path"],
     "solvers_v3.parse_task23", "solvers_v3.solve_task23_swap_programs", "tests.test_order25_expanded",
     "test_oracle_only", ["text", "edge_list"],
     "В approved2027 поддерживается числовой исполнитель. Weighted DAG — отдельный perspective-подтип без engine solver."),
    (24, "Поиск максимального числа в 18-ричной строке с разделителями", ["longest_valid_arithmetic_fragment", "radix18_delimited_maximum_substring"],
     "engine.solve_text; task24_radix18.solve_task24_radix18_file", "solvers_v3.solve_task24_file; task24_radix18.solve_task24_radix18_file",
     "task24_radix18.verify_task24_radix18_bruteforce", "runtime_independent", ["text", "txt"],
     "Сохранён старый автомат арифметических фрагментов; новый подтип ищет максимальную 18-ричную подстроку в блоках 0-9,A-H, разделяемых I-Z."),
    (25, "Поиск чисел по маске или простым множителям", ["numeric_mask_divisibility", "semiprime_search"],
     "engine.solve_text (inline parameter extraction)", "solvers_v3.solve_task25_mask; solvers_v3.solve_task25_semiprimes",
     "tests.test_order25_expanded", "test_oracle_only", ["text"], "Поддерживаются маски с делимостью и отдельный поиск полупростых чисел."),
    (26, "Обработка числовых данных: сортировка и зарплата интернет-магазина", ["integer_sorting", "internet_shop_monthly_salary"],
     "task26_integer_sorting.parse_task26_condition; task26_ecommerce.solve_task26_ecommerce_text",
     "task26_integer_sorting.solve_task26_integer_file; task26_ecommerce.solve_task26_ecommerce_file",
     "task26_integer_sorting.verify_task26_integer_bruteforce; task26_ecommerce.verify_task26_ecommerce_bruteforce",
     "runtime_independent", ["text", "txt"],
     "approved2027 поддерживает прежние шаблоны integer_sorting и отдельный потоковый подтип интернет-магазина: комиссии по C, чистая выручка, месячная минимальная зарплата, последний клиент с C=0 и максимум трёх последовательных месяцев. perspective сохраняет отдельный server_backup_log."),
    (27, "Кластеризация частиц по кинетической энергии", ["particle_energy_clustering", "particle_clustering_legacy"],
     "solvers_v3.parse_task27", "solvers_v3.parse_task27; solvers_v3.solve_task27_particles",
     "tests.test_v3_new_tasks", "test_oracle_only", ["text", "ods", "xlsx", "csv"],
     "approved2027 использует однострочный контракт; legacy2026 — отдельный двухстрочный, пока unsupported."),
)

_PERSPECTIVE_OVERRIDES = {
    10: {"subtypes": ["ipv4_network_address"], "parser": "solvers_v3.parse_task13",
         "solver": "solvers_v3.solve_task13_ip_mask", "input_formats": ["text"],
         "description": "IPv4: адрес сети по адресу узла и маске"},
    12: {"subtypes": ["turing_machine"], "parser": "solvers_v4_tasks.solve_task12_turing (not routed)",
         "solver": "solvers_v4_tasks.solve_task12_turing (not routed)", "input_formats": ["text", "structured_transition_table"],
         "description": "Машина Тьюринга: выполнение таблицы переходов"},
    13: {"subtypes": ["number_executor_count"], "parser": "solvers_v3.parse_task23",
         "solver": "solvers_v3.solve_task23_swap_programs", "input_formats": ["text"],
         "description": "Подсчёт программ числового исполнителя"},
    23: {"subtypes": ["weighted_dag_shortest_path"], "parser": "not_routed",
         "solver": "solvers_v3.solve_weighted_dag_file_helper (engine returns unsupported)",
         "input_formats": ["text", "edge_list"], "description": "Кратчайший путь во взвешенном ориентированном DAG"},
    26: {"subtypes": ["server_backup_log"], "parser": "task26_server_log.parse_task26_line",
         "solver": "task26_server_log.solve_task26", "verifier": "task26_server_log.verify_task26_bruteforce",
         "verifier_kind": "runtime_independent", "input_formats": ["txt"],
         "description": "Журнал запросов сервера и резервные копии (перспективная модель ФИПИ-2027)"},
}

TASK_REGISTRY: dict[int, dict[str, object]] = {}
for _row in _TASK_DATA:
    (number, description, subtypes, parser, solver, verifier, verifier_kind,
     input_formats, notes) = _row
    TASK_REGISTRY[number] = {
        "number": number,
        "subtypes": list(subtypes),
        "parser": parser,
        "solver": solver,
        "verifier": verifier,
        "verifier_kind": verifier_kind,
        "input_formats": list(input_formats),
        "status": _APPROVED[number],
        "status_by_exam": {
            "approved2027": _APPROVED[number],
            "legacy2026": _LEGACY[number],
            "perspective": _PERSPECTIVE[number],
        },
        "description": description,
        "exam_years": [2026, 2027],
        "unverified_years": [2025],
        "exam_variants": {
            "approved2027": {},
            "legacy2026": {},
            "perspective": dict(_PERSPECTIVE_OVERRIDES.get(number, {})),
        },
        "notes": notes,
    }

# В approved2027 и legacy2026 №26 остаётся неподдержанным контрактом сортировки.
TASK_REGISTRY[26]["exam_variants"]["legacy2026"] = {
    "subtypes": ["integer_sorting"],
    "parser": "not_implemented",
    "solver": "not_implemented",
    "verifier": "not_implemented",
    "verifier_kind": "not_implemented",
    "input_formats": ["text", "txt", "csv"],
    "description": "Обработка целочисленной информации с использованием сортировки",
}

# Отдельный legacy-контракт №27 отличается от approved2027.
TASK_REGISTRY[27]["exam_variants"]["legacy2026"] = {
    "subtypes": ["particle_clustering_legacy"],
    "parser": "not_routed",
    "solver": "not_implemented",
    "input_formats": ["text", "ods", "xlsx", "csv"],
    "description": "Кластеризация частиц: legacy 2026, двухстрочный ответ",
}


def _exam_key(exam: str | None) -> str:
    normalized = normalize_exam(exam)
    if normalized == "auto":
        normalized = "2027"
    return {
        "2027": "approved2027",
        "legacy2026": "legacy2026",
        "perspective": "perspective",
    }[normalized]


def status_map_for_exam(exam: str | None = "2027") -> dict[int, str]:
    """Возвращает статусы всех 27 заданий для выбранной экзаменационной карты."""
    key = _exam_key(exam)
    return {number: str(record["status_by_exam"][key]) for number, record in TASK_REGISTRY.items()}


def get_task_coverage(number: int, exam: str | None = "2027") -> dict[str, object]:
    """Возвращает запись покрытия с наложенным вариантом выбранной карты."""
    if number not in TASK_REGISTRY:
        raise ValueError("Номер задания должен находиться в диапазоне 1..27")
    key = _exam_key(exam)
    record = dict(TASK_REGISTRY[number])
    variant = record["exam_variants"].get(key, {})
    if variant:
        record.update(variant)
    record["status"] = record["status_by_exam"][key]
    return record


def validate_registry() -> list[str]:
    """Проверяет полноту и внутреннюю согласованность реестра без импорта решателей."""
    required = {
        "number", "subtypes", "parser", "solver", "verifier", "verifier_kind",
        "input_formats", "status", "status_by_exam", "description", "exam_years",
        "unverified_years", "exam_variants", "notes",
    }
    errors: list[str] = []
    if sorted(TASK_REGISTRY) != list(range(1, 28)):
        errors.append("TASK_REGISTRY должен содержать ровно номера 1..27")
    for number in range(1, 28):
        record = TASK_REGISTRY.get(number)
        if not isinstance(record, dict):
            errors.append(f"№{number}: запись отсутствует или имеет неверный тип")
            continue
        missing = sorted(required - set(record))
        if missing:
            errors.append(f"№{number}: отсутствуют поля {', '.join(missing)}")
            continue
        if record["number"] != number:
            errors.append(f"№{number}: поле number не совпадает с ключом")
        for field in ("parser", "solver", "verifier", "description", "verifier_kind"):
            if not isinstance(record[field], str) or not record[field].strip():
                errors.append(f"№{number}: поле {field} должно быть непустой строкой")
        for field in ("subtypes", "input_formats", "exam_years", "unverified_years"):
            if not isinstance(record[field], list) or not record[field]:
                errors.append(f"№{number}: поле {field} должно быть непустым списком")
        if record["status"] not in ALLOWED_STATUSES:
            errors.append(f"№{number}: неизвестный статус {record['status']!r}")
        if set(record["status_by_exam"]) != set(EXAM_KEYS):
            errors.append(f"№{number}: status_by_exam должен содержать {EXAM_KEYS}")
        else:
            for exam_key, status in record["status_by_exam"].items():
                if status not in ALLOWED_STATUSES:
                    errors.append(f"№{number}: неизвестный статус {exam_key}={status!r}")
        if set(record["exam_variants"]) != set(EXAM_KEYS):
            errors.append(f"№{number}: exam_variants должен содержать {EXAM_KEYS}")
    return errors
