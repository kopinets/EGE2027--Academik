"""Извлечение явных списков рёбер графа из текстовых и CSV-представлений."""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from typing import Sequence

from .model import Solution
from .solvers_v4_tasks import solve_task1_graph_mapping


@dataclass(frozen=True)
class ParsedGraph:
    """Граф с детерминированным порядком подписанных вершин."""

    labels: tuple[str, ...]
    adjacency: tuple[tuple[int, ...], ...]


def _build_graph(edges: Sequence[tuple[str, str]]) -> ParsedGraph:
    labels: list[str] = []
    for left, right in edges:
        if not left or not right:
            raise ValueError("Метка вершины не может быть пустой")
        for label in (left, right):
            if label not in labels:
                labels.append(label)
    if not labels:
        raise ValueError("Список рёбер пуст")
    index = {label: position for position, label in enumerate(labels)}
    matrix = [[0] * len(labels) for _ in labels]
    for left, right in edges:
        if left == right:
            raise ValueError("Петли не поддерживаются")
        a, b = index[left], index[right]
        matrix[a][b] = matrix[b][a] = 1
    return ParsedGraph(tuple(labels), tuple(tuple(row) for row in matrix))


def parse_edge_list_text(text: str) -> ParsedGraph:
    """Разбирает строки формата «A B», «A-B» или «A,B»; пустые строки игнорируются."""
    edges: list[tuple[str, str]] = []
    for line_number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = [part.strip() for part in re.split(r"\s*(?:-|,|;)\s*|\s+", line) if part.strip()]
        if len(parts) != 2:
            raise ValueError(f"Строка {line_number}: ожидалась ровно одна пара вершин")
        edges.append((parts[0], parts[1]))
    return _build_graph(edges)


def parse_edge_list_csv(text: str, delimiter: str = ",") -> ParsedGraph:
    """Разбирает CSV с двумя колонками «from,to» и необязательной строкой заголовка."""
    rows = list(csv.reader(io.StringIO(text), delimiter=delimiter))
    edges: list[tuple[str, str]] = []
    for row_number, row in enumerate(rows, 1):
        if not row or all(not cell.strip() for cell in row):
            continue
        if len(row) != 2:
            raise ValueError(f"Строка CSV {row_number}: ожидаются две колонки")
        left, right = (cell.strip() for cell in row)
        if row_number == 1 and (left.lower(), right.lower()) in (
            ("from", "to"), ("source", "target"), ("начало", "конец")
        ):
            continue
        edges.append((left, right))
    return _build_graph(edges)


def solve_task1_from_edge_lists(source_text: str, target_text: str) -> Solution:
    """Строит матрицы по явным спискам рёбер и вызывает проверенное ядро №1."""
    source = parse_edge_list_text(source_text)
    target = parse_edge_list_text(target_text)
    return solve_task1_graph_mapping(
        source.adjacency, target.adjacency, source.labels, target.labels
    )
