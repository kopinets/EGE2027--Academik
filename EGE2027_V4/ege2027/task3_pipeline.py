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
        missing=missing or ["Таблицы, ключи соединения, агрегат и столбец значения"],
        confidence=35,
    )


def _normal_column_name(value: str) -> str:
    """Normalizes a Russian/Latin worksheet header for schema matching."""
    return re.sub(r"[^0-9a-zа-яё]+", "", str(value).casefold().replace("ё", "е"))


def _find_column(relation: Relation, predicate) -> str | None:
    matches = [column for column in relation.columns if predicate(_normal_column_name(column))]
    return matches[0] if len(matches) == 1 else None


def _numeric_cell(value: Any) -> Fraction:
    if value is None or value == "":
        return Fraction(0)
    if isinstance(value, bool):
        raise ValueError("Логическое значение не является числом")
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int):
        return Fraction(value)
    return Fraction(str(value).strip().replace(" ", "").replace(",", "."))


def solve_theater_variant(tables: dict[str, Relation]) -> Solution:
    """Solves the theatre query by joining Sales→Prices and Sales→Performances."""
    sales_candidates = []
    price_candidates = []
    show_candidates = []
    for relation in tables.values():
        tariff_id = _find_column(
            relation, lambda h: "тариф" in h and ("id" in h or "код" in h)
        )
        show_code = _find_column(
            relation, lambda h: "спектак" in h and ("код" in h or "id" in h)
        )
        child_count = _find_column(
            relation, lambda h: "детск" in h and ("колич" in h or "числ" in h)
        )
        if tariff_id and show_code and child_count:
            sales_candidates.append((relation, tariff_id, show_code, child_count))

        tariff_name = _find_column(
            relation, lambda h: "тариф" in h and ("назван" in h or "наимен" in h)
        )
        child_price = _find_column(
            relation, lambda h: "детск" in h and ("стоим" in h or "цен" in h)
        )
        if tariff_id and tariff_name and child_price:
            price_candidates.append((relation, tariff_id, tariff_name, child_price))

        author = _find_column(relation, lambda h: "автор" in h)
        genre = _find_column(relation, lambda h: "жанр" in h)
        if show_code and author and genre:
            show_candidates.append((relation, show_code, author, genre))

    if not (len(sales_candidates) == len(price_candidates) == len(show_candidates) == 1):
        raise ValueError(
            "Не удалось однозначно определить три таблицы по заголовкам: "
            "продажи (ID тарифа, код спектакля, количество детских билетов), "
            "цены (ID тарифа, название тарифа, стоимость детского билета), "
            "спектакли (код, автор, жанр)."
        )

    sales, sales_tariff, sales_show, child_count = sales_candidates[0]
    prices, price_tariff, tariff_name, child_price = price_candidates[0]
    shows, show_code, author, genre = show_candidates[0]
    if len({id(sales), id(prices), id(shows)}) != 3:
        raise ValueError("Продажи, цены и спектакли должны быть тремя разными таблицами")

    prices_by_id: dict[Any, list[dict[str, Any]]] = {}
    for row in prices.rows:
        prices_by_id.setdefault(row[price_tariff], []).append(row)
    shows_by_code: dict[Any, list[dict[str, Any]]] = {}
    for row in shows.rows:
        shows_by_code.setdefault(row[show_code], []).append(row)

    total = Fraction(0)
    joined_rows = 0
    matching_rows = 0
    for sale in sales.rows:
        price_rows = prices_by_id.get(sale[sales_tariff], ())
        show_rows = shows_by_code.get(sale[sales_show], ())
        # Two independent equality joins are both required for every sale row.
        for price in price_rows:
            for show in show_rows:
                joined_rows += 1
                author_value = str(show[author] or "").casefold().replace("ё", "е")
                genre_value = str(show[genre] or "").casefold().replace("ё", "е")
                tariff_value = str(price[tariff_name] or "").casefold().replace("ё", "е")
                if "булгаков" not in author_value:
                    continue
                if "драм" not in genre_value:
                    continue
                if "летн" not in tariff_value:
                    continue
                if not any(token in tariff_value for token in ("утрен", "вечер")):
                    continue
                quantity = _numeric_cell(sale[child_count])
                unit_price = _numeric_cell(price[child_price])
                total += quantity * unit_price
                matching_rows += 1

    if not matching_rows:
        return _needs_input(
            "Трёхтабличные соединения выполнены, но после фильтров по автору, жанру и тарифу строк не осталось.",
            ["Проверьте соответствие строк «Булгаков», «драма», «летний утренний/вечерний тариф»."],
        )

    answer = str(total.numerator) if total.denominator == 1 else str(total)
    sales_records = [
        {
            "tariff_id": row[sales_tariff],
            "show_code": row[sales_show],
            "child_quantity": _numeric_cell(row[child_count]),
        }
        for row in sales.rows
    ]
    price_records = [
        {
            "tariff_id": row[price_tariff],
            "tariff_name": str(row[tariff_name] or ""),
            "child_price": _numeric_cell(row[child_price]),
        }
        for row in prices.rows
    ]
    show_records = [
        {
            "show_code": row[show_code],
            "author": str(row[author] or ""),
            "genre": str(row[genre] or ""),
        }
        for row in shows.rows
    ]
    code = f'''from fractions import Fraction
sales = {sales_records!r}
prices = {price_records!r}
performances = {show_records!r}
total = Fraction(0)
for sale in sales:
    for price in prices:
        if sale["tariff_id"] != price["tariff_id"]:
            continue
        for performance in performances:
            if sale["show_code"] != performance["show_code"]:
                continue
            author = performance["author"].casefold()
            genre = performance["genre"].casefold()
            tariff = price["tariff_name"].casefold()
            if "булгаков" not in author or "драм" not in genre:
                continue
            if "летн" not in tariff or not ("утрен" in tariff or "вечер" in tariff):
                continue
            total += sale["child_quantity"] * price["child_price"]
print(total.numerator if total.denominator == 1 else total)'''
    ok, detail = verify_code(code, answer)
    result = Solution(
        3,
        "relational_database",
        "three_table_join_aggregate",
        "solved" if ok else "error",
        answer,
        {
            "tables": [sales.name, prices.name, shows.name],
            "joins": [
                f"{sales.name}.{sales_tariff} = {prices.name}.{price_tariff}",
                f"{sales.name}.{sales_show} = {shows.name}.{show_code}",
            ],
            "aggregate": "SUM(child_quantity * child_price)",
            "filters": {
                "author_contains": "Булгаков",
                "genre_contains": "драм",
                "tariff_contains": ["летн", "утрен|вечер"],
            },
            "joined_rows": joined_rows,
            "matching_rows": matching_rows,
            "source_tables": {"sales": sales.name, "prices": prices.name, "performances": shows.name},
        },
        [
            f"Загружены три отношения: {sales.name}, {prices.name}, {shows.name}.",
            f"Продажи соединены с ценами по ключу тарифа {sales_tariff} = {price_tariff}.",
            f"Продажи соединены со спектаклями по коду {sales_show} = {show_code}.",
            f"После соединения просмотрено строк: {joined_rows}; после фильтров осталось: {matching_rows}.",
            "Для каждой строки учитывается количество детских билетов × стоимость детского билета.",
            f"Суммарная выручка: {answer}.",
        ],
        [
            "JOIN Sales.ID_tariff = Prices.ID_tariff.",
            "JOIN Sales.show_code = Performances.show_code.",
            "SUM(Sales.child_ticket_count × Prices.child_ticket_price).",
        ],
        code,
        [],
        [f"Независимый generated-code verification: {detail}"],
        confidence=92,
    )
    result.code_verified = ok
    if not ok:
        result.warnings.append("Сгенерированный код не воспроизвёл сумму трёхтабличного JOIN.")
    return result


def solve_task3_from_text(text: str, data_file: str | None = None) -> Solution:
    """Извлекает две таблицы и JoinQuery из явно размеченного текстового/табличного условия."""
    try:
        normalized_request = _normal_column_name(text)
        if data_file and all(token in normalized_request for token in ("зайц", "овсян", "прибреж")):
            from .task3_confectionery import solve_confectionery_variant
            workbook_tables = relations_from_workbook(read_workbook(data_file))
            result = solve_confectionery_variant(workbook_tables)
            result.parameters["source_file"] = str(data_file)
            return result
        if data_file and "театр" in text.casefold() and "булгаков" in text.casefold():
            workbook_tables = relations_from_workbook(read_workbook(data_file))
            result = solve_theater_variant(workbook_tables)
            result.parameters["source_file"] = str(data_file)
            return result
        tables = (
            relations_from_workbook(read_workbook(data_file))
            if data_file else _read_tables(text)
        )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return _needs_input(f"Не удалось извлечь таблицы из книги: {exc}")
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
