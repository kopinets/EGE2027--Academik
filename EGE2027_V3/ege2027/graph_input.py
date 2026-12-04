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


def _header_key(value: str) -> str:
    """Нормализует заголовок таблицы рёбер."""
    return re.sub(r"[^a-zа-я0-9]+", "", value.lower().replace("ё", "е"))


def _find_graph_table(text: str) -> str | None:
    """Находит начало таблицы с графом, начальной и конечной вершинами."""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        normalized = _header_key(line)
        if (("graph" in normalized or "граф" in normalized)
                and any(key in normalized for key in ("from", "source", "откуда", "начало"))
                and any(key in normalized for key in ("to", "target", "куда", "конец"))):
            return "\n".join(lines[index:])
    return None


def parse_graph_pair_csv(text: str, delimiter: str | None = None) -> tuple[ParsedGraph, ParsedGraph]:
    """Извлекает два невзвешенных графа из таблицы graph/from/to."""
    nonempty = [line for line in text.splitlines() if line.strip()]
    if not nonempty:
        raise ValueError("CSV-таблица графов пуста")
    if delimiter is None:
        try:
            delimiter = csv.Sniffer().sniff("\n".join(nonempty[:12]), delimiters=",;\t|").delimiter
        except csv.Error:
            delimiter = max((",", ";", "\t", "|"), key=lambda item: nonempty[0].count(item))
    rows = csv.DictReader(io.StringIO(text), delimiter=delimiter)
    if not rows.fieldnames:
        raise ValueError("В таблице графов отсутствует строка заголовков")
    keys = {_header_key(name): name for name in rows.fieldnames if name}
    def column(*candidates: str) -> str | None:
        return next((keys[key] for key in candidates if key in keys), None)
    graph_col = column("graph", "граф", "scheme", "схема")
    left_col = column("from", "source", "начало", "откуда", "u", "vertex1", "вершина1")
    right_col = column("to", "target", "конец", "куда", "v", "vertex2", "вершина2")
    weight_col = column("weight", "вес", "весребра", "edgeweight")
    if graph_col is None or left_col is None or right_col is None:
        raise ValueError("Ожидаются колонки graph/from/to (или граф/начало/конец)")
    if weight_col is not None:
        raise ValueError("Взвешенные графы этим подтипом не поддерживаются; веса не будут отброшены")
    grouped: dict[str, list[tuple[str, str]]] = {}
    for row_number, row in enumerate(rows, 2):
        group = (row.get(graph_col) or "").strip()
        left = (row.get(left_col) or "").strip()
        right = (row.get(right_col) or "").strip()
        if not group or not left or not right:
            raise ValueError(f"Строка CSV {row_number}: граф и обе вершины обязательны")
        if None in row and row[None]:
            raise ValueError(f"Строка CSV {row_number}: обнаружены лишние колонки; проверьте разделитель")
        grouped.setdefault(group, []).append((left, right))
    if len(grouped) != 2:
        raise ValueError(f"Ожидались ровно два графа, получено: {len(grouped)}")
    graphs = tuple(_build_graph(edges) for edges in grouped.values())
    return graphs[0], graphs[1]


def parse_graph_pair_text(text: str) -> tuple[ParsedGraph, ParsedGraph]:
    """Разбирает два блока «Граф 1/2» или «Схема A/B» со списками рёбер."""
    header = re.compile(
        r"^\s*(?:граф|схема|graph)\s*([12ab])\s*[:.)]?\s*(.*)$",
        re.IGNORECASE,
    )
    blocks: dict[str, list[str]] = {"first": [], "second": []}
    active: str | None = None
    saw_header = False
    for line_number, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = header.match(line)
        if match:
            saw_header = True
            marker = match.group(1).lower()
            active = "first" if marker in ("1", "a") else "second"
            remainder = match.group(2).strip()
            if remainder:
                blocks[active].append(remainder)
            continue
        if active is None:
            continue
        if re.search(r"\b(?:вес|weight)\b", line, re.IGNORECASE):
            raise ValueError(f"Строка {line_number}: взвешенные графы не поддерживаются этим решателем")
        blocks[active].append(line)
    if not saw_header:
        raise ValueError("Не найдены заголовки двух графов («Граф 1/2» или «Схема A/B»)")
    if not blocks["first"] or not blocks["second"]:
        raise ValueError("Нужны непустые списки рёбер для обоих графов")
    return parse_edge_list_text("\n".join(blocks["first"])), parse_edge_list_text("\n".join(blocks["second"]))


def solve_task1_from_input(text: str, data_file: str | None = None) -> Solution:
    """Извлекает два невзвешенных графа из текста/CSV и проверяет сгенерированный код."""
    source = text
    delimiter: str | None = None
    if data_file:
        from pathlib import Path
        path = Path(data_file)
        if path.suffix.lower() not in (".csv", ".tsv", ".txt"):
            return Solution(1, "graph_input", "read_graph_pair", "unsupported",
                warnings=["Поддерживаются только текстовые списки рёбер и CSV/TSV; распознавание изображения и других форматов не выполняется."],
                missing=["CSV/TSV/TXT с двумя графами"], confidence=0)
        try:
            source = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError) as exc:
            return Solution(1, "graph_input", "read_graph_pair", "needs_input",
                warnings=[f"Не удалось прочитать файл графов: {exc}"],
                missing=["Доступный текстовый файл графов"], confidence=0)
        delimiter = "\t" if path.suffix.lower() == ".tsv" else None
    table = _find_graph_table(source)
    try:
        if table is not None:
            left, right = parse_graph_pair_csv(table, delimiter)
        else:
            left, right = parse_graph_pair_text(source)
    except ValueError as exc:
        message = str(exc)
        image_only = any(token in source.lower() for token in ("рисунк", "изображен", "схемы на рисунке"))
        weighted = any(token in message.lower() for token in ("взвеш", "вес"))
        status = "unsupported" if image_only or weighted else "needs_input"
        missing = ["Текстовое описание двух графов или таблица graph/from/to"]
        if weighted:
            missing = ["Отдельный алгоритм изоморфизма взвешенных графов"]
        if image_only:
            missing = ["Текстовое описание двух графов; OCR изображения намеренно не используется"]
        return Solution(1, "graph_input", "extract_two_edge_lists", status,
            warnings=[message], missing=missing, confidence=0)
    result = solve_task1_graph_mapping(
        left.adjacency, right.adjacency, left.labels, right.labels
    )
    from .core import verify_code
    mapping = result.parameters.get("mapping_indices")
    expected = str(tuple(mapping)) if mapping is not None else ""
    ok, detail = verify_code(result.code, expected)
    result.checks.append(f"Codegen-exec: {detail}")
    result.code_verified = ok
    if not ok:
        result.status = "error"
        result.warnings.append("Сгенерированный код не воспроизвёл найденное сопоставление; ответ не использовать.")
    result.parameters["source_labels"] = list(left.labels)
    result.parameters["target_labels"] = list(right.labels)
    result.parameters["input_mode"] = "csv" if table is not None else "text"
    return result

