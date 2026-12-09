"""Реляционное ядро задания №3: явные ключи, загрузчики и агрегации."""
from __future__ import annotations

import csv
import io
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, Iterable, Sequence

from .ioformats import read_workbook
from .model import Solution


@dataclass(frozen=True)
class Relation:
    """Таблица с уникальными именами колонок и строками-словарями."""
    name: str
    columns: tuple[str, ...]
    rows: tuple[dict[str, Any], ...]


@dataclass(frozen=True)
class JoinQuery:
    """Спецификация соединения двух таблиц по ключам из условия."""
    left_key: str
    right_key: str
    value_column: str
    aggregate: str = "sum"
    group_column: str | None = None
    filter_column: str | None = None
    filter_value: Any = None


def relation_from_rows(name: str, headers: Sequence[str], rows: Iterable[Sequence[Any]]) -> Relation:
    """Создаёт отношение и проверяет схему каждой строки."""
    columns = tuple(str(value).strip() for value in headers)
    if not columns or any(not value for value in columns) or len(set(columns)) != len(columns):
        raise ValueError("Заголовки должны быть непустыми и уникальными")
    materialized = []
    for number, row in enumerate(rows, 1):
        values = tuple(row)
        if len(values) != len(columns):
            raise ValueError(f"Строка {number}: неверное число значений")
        materialized.append(dict(zip(columns, values)))
    return Relation(name, columns, tuple(materialized))


def load_csv_relation(path: str | Path, name: str | None = None) -> Relation:
    """Загружает однотабличный CSV/TSV/TXT через штатный offline loader."""
    source = Path(path)
    sheets = read_workbook(source)
    if len(sheets) != 1:
        raise ValueError("Ожидается файл с одной таблицей")
    rows = next(iter(sheets.values()))
    if not rows:
        raise ValueError("Таблица пуста")
    return relation_from_rows(name or source.stem, [str(value) for value in rows[0]], rows[1:])


def load_zip_csv_relation(path: str | Path, member: str, name: str | None = None) -> Relation:
    """Загружает точный CSV/TSV-элемент ZIP; traversal запрещён."""
    requested = Path(member)
    if requested.is_absolute() or ".." in requested.parts:
        raise ValueError("Недопустимый путь элемента ZIP")
    with zipfile.ZipFile(path) as archive:
        if archive.namelist().count(requested.as_posix()) != 1:
            raise ValueError(f"Элемент {member!r} не найден однозначно")
        raw = archive.read(requested.as_posix())
    text = raw.decode("utf-8-sig")
    delimiter = "\t" if requested.suffix.lower() == ".tsv" else ","
    if requested.suffix.lower() == ".csv":
        try:
            delimiter = csv.Sniffer().sniff(text[:8192], delimiters=",;\t").delimiter
        except csv.Error:
            pass
    records = list(csv.reader(io.StringIO(text), delimiter=delimiter))
    if not records:
        raise ValueError("Таблица в ZIP пуста")
    return relation_from_rows(name or requested.stem, records[0], records[1:])


def load_xml_relation(path: str | Path, row_tag: str, name: str | None = None) -> Relation:
    """Читает XML-записи с дочерними элементами-полями."""
    if not row_tag or "/" in row_tag or ":" in row_tag:
        raise ValueError("row_tag должен быть локальным именем")
    root = ET.parse(path).getroot()
    nodes = [node for node in root.iter() if node.tag.rsplit("}", 1)[-1] == row_tag]
    if not nodes:
        raise ValueError(f"XML: записи {row_tag!r} не найдены")
    records: list[dict[str, str]] = []
    columns: list[str] = []
    for node in nodes:
        record = {child.tag.rsplit("}", 1)[-1]: (child.text or "").strip() for child in list(node)}
        for key in record:
            if key not in columns:
                columns.append(key)
        records.append(record)
    return relation_from_rows(name or Path(path).stem, columns,
                              ([record.get(key, "") for key in columns] for record in records))


def _validate(left: Relation, right: Relation, query: JoinQuery) -> None:
    if query.aggregate not in {"sum", "min", "max", "count"}:
        raise ValueError("Агрегат должен быть sum/min/max/count")
    for relation, column in ((left, query.left_key), (right, query.right_key),
                             (right, query.value_column)):
        if column not in relation.columns:
            raise ValueError(f"В таблице {relation.name!r} нет столбца {column!r}")
    for column in (query.group_column, query.filter_column):
        if column is not None and column not in right.columns:
            raise ValueError(f"В таблице {right.name!r} нет столбца {column!r}")


def solve_join_aggregate(left: Relation, right: Relation, query: JoinQuery) -> Solution:
    """Выполняет join по ключам, фильтр и агрегат по правой таблице."""
    _validate(left, right, query)
    index: dict[Any, list[dict[str, Any]]] = {}
    for row in right.rows:
        index.setdefault(row[query.right_key], []).append(row)
    joined: list[tuple[Any, Any]] = []
    for left_row in left.rows:
        for right_row in index.get(left_row[query.left_key], ()):
            if query.filter_column is not None and right_row[query.filter_column] != query.filter_value:
                continue
            value = right_row[query.value_column]
            if query.aggregate != "count" and (isinstance(value, bool) or not isinstance(value, (int, Fraction))):
                raise ValueError(f"Столбец {query.value_column!r} должен содержать целые/рациональные числа")
            group = right_row[query.group_column] if query.group_column else None
            joined.append((group, value))
    if not joined:
        return Solution(3, "relational_database", "join_aggregate", "needs_input",
                        missing=["Нет строк после соединения/фильтрации; проверьте ключи и условие."])
    groups: dict[Any, list[Any]] = {}
    for group, value in joined:
        groups.setdefault(group, []).append(value)
    def aggregate(values: list[Any]) -> Any:
        if query.aggregate == "count":
            return len(values)
        if query.aggregate == "sum":
            return sum(values)
        return min(values) if query.aggregate == "min" else max(values)
    result = {key: aggregate(values) for key, values in groups.items()}
    answer = result[None] if query.group_column is None else result
    code = (
        "from fractions import Fraction\n"
        f"left_rows = {list(left.rows)!r}\nright_rows = {list(right.rows)!r}\n"
        f"left_key = {query.left_key!r}\nright_key = {query.right_key!r}\n"
        f"value_column = {query.value_column!r}\naggregate = {query.aggregate!r}\n"
        f"group_column = {query.group_column!r}\nfilter_column = {query.filter_column!r}\n"
        f"filter_value = {query.filter_value!r}\n"
        "index = {}\nfor row in right_rows:\n    index.setdefault(row[right_key], []).append(row)\n"
        "groups = {}\nfor lrow in left_rows:\n    for rrow in index.get(lrow[left_key], []):\n"
        "        if filter_column is not None and rrow[filter_column] != filter_value:\n            continue\n"
        "        key = rrow[group_column] if group_column is not None else None\n"
        "        groups.setdefault(key, []).append(rrow[value_column])\n"
        "def aggregate_values(values):\n"
        "    if aggregate == 'count': return len(values)\n"
        "    if aggregate == 'sum': return sum(values)\n"
        "    if aggregate == 'min': return min(values)\n"
        "    return max(values)\n"
        "answer = {key: aggregate_values(values) for key, values in groups.items()}\n"
        "if group_column is None: answer = answer[None]\nprint(answer)"
    )
    return Solution(3, "relational_database", "join_aggregate", "solved", str(answer),
                    {"groups": result, "joined_rows": len(joined)},
                    ["Соединены таблицы по указанным ключам.",
                     "Применён явный фильтр, если он задан.",
                     f"Выполнена агрегация {query.aggregate}."],
                    [f"{left.name}.{query.left_key} = {right.name}.{query.right_key}",
                     f"{query.aggregate}({right.name}.{query.value_column})"],
                    code, ["Код автономно повторяет соединение и агрегацию."],
                    ["Схему, ключи и фильтр необходимо извлечь из условия и подтвердить."],
                    confidence=90, why_algorithm="Реляционное соединение с последующей агрегацией.")


def verify_join_aggregate_bruteforce(left: Relation, right: Relation,
                                     query: JoinQuery, expected: Any) -> bool:
    """Проверяет агрегат прямым двойным перебором без индекса join."""
    _validate(left, right, query)
    values = []
    for left_row in left.rows:
        for right_row in right.rows:
            if left_row[query.left_key] != right_row[query.right_key]:
                continue
            if query.filter_column is not None and right_row[query.filter_column] != query.filter_value:
                continue
            values.append(right_row[query.value_column])
    if not values:
        return False
    if query.aggregate == "count":
        actual = len(values)
    elif query.aggregate == "sum":
        actual = sum(values)
    elif query.aggregate == "min":
        actual = min(values)
    else:
        actual = max(values)
    return actual == expected
