"""Ограниченный текстовый конвейер извлечения отношений и JOIN для задания №3."""
from __future__ import annotations

import csv
import re
from fractions import Fraction
from typing import Any

from .core import verify_code
from .model import Solution
from .ioformats import read_workbook
from .task3_file_loader import relations_from_workbook
from .task3_relational import (
    JoinQuery,
    Relation,
    relation_from_rows,
    solve_join_aggregate,
    verify_join_aggregate_bruteforce,
)


_TABLE_HEADER = re.compile(
    r"^\s*(?:таблица|table)\s+([A-Za-zА-Яа-яЁё0-9_]+)\s*[:：]?\s*$",
    re.IGNORECASE,
)
_DIRECTIVE_PREFIXES = (
    "join", "ключи", "условие соединения", "операция", "агрегат",
    "фильтр", "filter", "группировка", "group by",
)
_JOIN_PATTERN = re.compile(
    r"(?im)^\s*(?:join|ключи(?:\s+соединения)?|условие\s+соединения)\s*[:：=]?\s*"
    r"([A-Za-zА-Яа-яЁё0-9_]+)\.([A-Za-zА-Яа-яЁё0-9_]+)\s*=\s*"
    r"([A-Za-zА-Яа-яЁё0-9_]+)\.([A-Za-zА-Яа-яЁё0-9_]+)\s*$"
)
_AGGREGATE_PATTERN = re.compile(
    r"(?im)^\s*(?:операция|агрегат|aggregate)\s*[:：=]\s*"
    r"([A-Za-zА-Яа-яЁё]+)\s+"
    r"([A-Za-zА-Яа-яЁё0-9_]+)\.([A-Za-zА-Яа-яЁё0-9_]+)\s*$"
)
_FILTER_PATTERN = re.compile(
    r"(?im)^\s*(?:фильтр|filter)\s*[:：=]\s*"
    r"([A-Za-zА-Яа-яЁё0-9_]+)\.([A-Za-zА-Яа-яЁё0-9_]+)\s*=\s*(.*?)\s*$"
)
_GROUP_PATTERN = re.compile(
    r"(?im)^\s*(?:группировка|group\s+by)\s*[:：=]?\s*"
    r"([A-Za-zА-Яа-яЁё0-9_]+)\.([A-Za-zА-Яа-яЁё0-9_]+)\s*$"
)
_AGGREGATES = {
    "sum": "sum", "сумма": "sum", "суммировать": "sum",
    "min": "min", "минимум": "min", "минимальное": "min",
    "max": "max", "максимум": "max", "максимальное": "max",
    "count": "count", "количество": "count", "число": "count",
}


def _split_fields(line: str) -> list[str]:
    """Разбивает одну строку CSV/TSV/Markdown-таблицы."""
    stripped = line.strip()
    if stripped.startswith("|") and stripped.endswith("|"):
        return [cell.strip() for cell in stripped[1:-1].split("|")]
    if "|" in stripped:
        return [cell.strip() for cell in stripped.split("|")]
    try:
        dialect = csv.Sniffer().sniff(stripped, delimiters=",;\t")
        return [cell.strip() for cell in next(csv.reader([stripped], dialect))]
    except csv.Error:
        return [cell.strip() for cell in next(csv.reader([stripped]))]


def _cell_value(raw: str) -> Any:
    """Преобразует только однозначные целые/рациональные значения; остальное оставляет строкой."""
    value = raw.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        value = value[1:-1]
    if re.fullmatch(r"[+-]?\d+", value):
        return int(value)
    if re.fullmatch(r"[+-]?\d+/\d+", value):
        return Fraction(value)
    return value


def _read_tables(text: str) -> dict[str, Relation]:
    """Извлекает ровно две таблицы с именованными заголовками и строками данных."""
    lines = text.splitlines()
    tables: dict[str, Relation] = {}
    index = 0
    while index < len(lines):
        match = _TABLE_HEADER.match(lines[index])
        if not match:
            index += 1
            continue
        name = match.group(1).strip()
        key = name.casefold()
        if key in tables:
            raise ValueError(f"Таблица {name!r} объявлена повторно")
        index += 1
        while index < len(lines) and not lines[index].strip():
            index += 1
        if index >= len(lines) or _TABLE_HEADER.match(lines[index]):
            raise ValueError(f"Для таблицы {name!r} отсутствует строка заголовков")
        headers = _split_fields(lines[index])
        if not headers or any(not item for item in headers):
            raise ValueError(f"Для таблицы {name!r} заголовки пусты")
        index += 1
        rows: list[list[Any]] = []
        while index < len(lines):
            line = lines[index].strip()
            if not line:
                break
            if _TABLE_HEADER.match(line) or line.casefold().startswith(_DIRECTIVE_PREFIXES):
                break
            values = _split_fields(line)
            if len(values) != len(headers):
                raise ValueError(
                    f"Таблица {name!r}, строка {index + 1}: "
                    f"ожидалось {len(headers)} значений, получено {len(values)}"
                )
            rows.append([_cell_value(value) for value in values])
            index += 1
        if not rows:
            raise ValueError(f"Таблица {name!r} не содержит строк данных")
        tables[key] = relation_from_rows(name, headers, rows)
    if len(tables) != 2:
        raise ValueError(f"Ожидались ровно две явно описанные таблицы, найдено {len(tables)}")
    return tables


def _aggregate(values: list[Any], operation: str) -> Any:
    """Независимо вычисляет один агрегат по прямому списку значений."""
    if operation == "count":
        return len(values)
    if operation == "sum":
        return sum(values)
    if operation == "min":
        return min(values)
    return max(values)


def _independent_join(left: Relation, right: Relation, query: JoinQuery) -> Any:
    """Проверяет JOIN двойным перебором без индекса и без кода production-агрегатора."""
    grouped: dict[Any, list[Any]] = {}
    for left_row in left.rows:
        for right_row in right.rows:
            if left_row[query.left_key] != right_row[query.right_key]:
                continue
            if query.filter_column is not None and right_row[query.filter_column] != query.filter_value:
                continue
            group = right_row[query.group_column] if query.group_column else None
            grouped.setdefault(group, []).append(right_row[query.value_column])
    if not grouped:
        return None
    results = {key: _aggregate(values, query.aggregate) for key, values in grouped.items()}
    return results[None] if query.group_column is None else results


def _needs_input(message: str, missing: list[str] | None = None) -> Solution:
    """Формирует адресный результат при нехватке условий или данных."""
    return Solution(
        3, "relational_database", "extract_join_aggregate", "needs_input",
        warnings=[message],
        missing=missing or ["Две таблицы, ключи соединения, агрегат и столбец значения"],
        confidence=35,
    )


def solve_task3_from_text(text: str, data_file: str | None = None) -> Solution:
    """Извлекает две таблицы и JoinQuery из явно размеченного текстового/табличного условия."""
    try:
        tables = (
            relations_from_workbook(read_workbook(data_file))
            if data_file else _read_tables(text)
        )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return _needs_input(f"Не удалось извлечь две таблицы: {exc}")
    join_match = _JOIN_PATTERN.search(text)
    aggregate_match = _AGGREGATE_PATTERN.search(text)
    if join_match is None:
        return _needs_input(
            "Не найдено явное равенство ключей соединения вида A.id = B.id.",
            ["Ключи соединения: ИмяТаблицы.поле = ИмяТаблицы.поле"],
        )
    if aggregate_match is None:
        return _needs_input(
            "Не найден агрегат и столбец значения.",
            ["Агрегат: sum|min|max|count ИмяТаблицы.поле"],
        )
    left_name, left_key, right_name, right_key = join_match.groups()
    left = tables.get(left_name.casefold())
    right = tables.get(right_name.casefold())
    if left is None or right is None or left is right:
        return _needs_input(
            "Имена таблиц в JOIN не совпадают с двумя извлечёнными таблицами.",
            [f"Проверить таблицы {left_name!r} и {right_name!r}"],
        )
    operation_token, value_table, value_column = aggregate_match.groups()
    operation = _AGGREGATES.get(operation_token.casefold())
    if operation is None:
        return _needs_input(
            f"Агрегат {operation_token!r} не поддерживается.",
            ["Один агрегат: sum, min, max или count"],
        )
    if value_table.casefold() != right.name.casefold():
        return _needs_input(
            "Агрегируемый столбец должен принадлежать правой таблице JOIN в текущем контракте.",
            [f"Столбец {right.name}.<поле>"],
        )
    filter_match = _FILTER_PATTERN.search(text)
    filter_column = None
    filter_value = None
    if filter_match:
        filter_table, filter_column, raw_filter = filter_match.groups()
        if filter_table.casefold() != right.name.casefold():
            return _needs_input("Фильтр должен относиться к правой таблице JOIN.")
        filter_value = _cell_value(raw_filter)
    group_match = _GROUP_PATTERN.search(text)
    group_column = None
    if group_match:
        group_table, group_column = group_match.groups()
        if group_table.casefold() != right.name.casefold():
            return _needs_input("Группировка должна относиться к правой таблице JOIN.")
    query = JoinQuery(
        left_key=left_key,
        right_key=right_key,
        value_column=value_column,
        aggregate=operation,
        group_column=group_column,
        filter_column=filter_column,
        filter_value=filter_value,
    )
    try:
        result = solve_join_aggregate(left, right, query)
    except (ValueError, TypeError) as exc:
        return _needs_input(f"Проверка схемы JOIN не пройдена: {exc}")
    if result.status != "solved":
        return result
    expected = result.answer
    independent = _independent_join(left, right, query)
    if independent is None or str(independent) != expected:
        result.status = "error"
        result.warnings.append(
            f"Независимый двойной перебор дал {independent!r}, production-ядро вернуло {expected!r}"
        )
        return result
    ok, detail = verify_code(result.code, expected)
    result.checks.append(f"Независимый JOIN двойным перебором: {independent!r}")
    result.checks.append(f"Codegen-exec: {detail}")
    result.code_verified = ok
    if not ok:
        result.status = "error"
        result.warnings.append("Сгенерированный код не воспроизвёл агрегат; ответ не использовать.")
    result.parameters.update({
        "left_table": left.name,
        "right_table": right.name,
        "join": f"{left.name}.{left_key} = {right.name}.{right_key}",
        "aggregate": operation,
        "value_column": value_column,
        "filter_column": filter_column,
        "filter_value": filter_value,
        "group_column": group_column,
    })
    if data_file:
        result.parameters["source_file"] = str(data_file)
    result.confidence = 90
    return result
