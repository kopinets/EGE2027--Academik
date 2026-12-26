"""Structured weighted-graph mapping for EGE2027 Task 1.

Input is deliberately text/table based. This module does not interpret images.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import re
from typing import Sequence

from .context import ExtractionContext
from .model import Solution

_LABEL = r"(?:[A-Za-zА-Яа-яЁё][A-Za-zА-яёЁ0-9_]*|[0-9]+)"
_EDGE_RE = re.compile(
    rf"(?<![\w])({_LABEL})\s*[-–—]\s*({_LABEL})(?![\w])",
    re.IGNORECASE,
)
_EDGE_HEADER = re.compile(
    r"(?im)^\s*(?:(?:задани[ея]|задач[аеи])\s*(?:№|номер)?\s*\d{1,2}\s*[.)]?\s*)?"
    r"(?:список\s+р[её]бер|р[её]бра(?:\s+графа)?|топология)\s*[:=]\s*"
)
_MATRIX_HEADER = re.compile(
    r"(?im)^\s*(?:(?:задани[ея]|задач[аеи])\s*(?:№|номер)?\s*\d{1,2}\s*[.)]?\s*)?"
    r"(?:матрица\s+расстояний|таблица\s+расстояний|distance\s+matrix)\s*[:=]\s*"
)
_REQUEST_HEADER = re.compile(
    r"(?im)^\s*(?:(?:задани[ея]|задач[аеи])\s*(?:№|номер)?\s*\d{1,2}\s*[.)]?\s*)?"
    r"(?:запрошенные\s+р[её]бра|искомые\s+р[её]бра|requested\s+edges)\s*[:=]\s*"
)
_MATRIX_END = re.compile(
    r"(?im)^\s*(?:запрошенные\s+р[её]бра|искомые\s+р[её]бра|requested\s+edges|"
    r"найдите|определите|вычислите|найти|определить|вычислить)\b"
)
_MISSING_CELLS = {"", "-", "—", "–", "нет", "x", "n/a", "na"}


@dataclass(frozen=True)
class WeightedGraphInput:
    source_labels: tuple[str, ...]
    topology: tuple[tuple[int, ...], ...]
    table_labels: tuple[str, ...]
    distances: tuple[tuple[Decimal | None, ...], ...]
    requested_edges: tuple[tuple[str, str], tuple[str, str]]
    provenance: dict[str, dict[str, object]]


def _needs_input(message: str, *, recognized: str | None = None) -> Solution:
    warnings = [message] if message else []
    if recognized and any(marker in recognized.lower() for marker in ("рисунк", "изображ", "фотограф")):
        warnings.append(
            "Обнаружена ссылка на изображение. Извлечение графа из картинки/OCR не выполняется."
        )
    return Solution(
        1, "weighted_graph_mapping", "map_topology_to_distance_matrix", "needs_input",
        warnings=warnings,
        missing=[
            "Структурированный список рёбер графа, симметричная матрица расстояний и два запрошенных ребра.",
            "Пример:\n"
            "Рёбра: A-B, B-C, C-D\n"
            "Матрица расстояний:\n"
            "; 1; 2; 3; 4\n"
            "1; -; 12; ; \n"
            "2; 12; -; 7; \n"
            "3; ; 7; -; 5\n"
            "4; ; ; 5; -\n"
            "Запрошенные рёбра: A-B; C-D",
        ],
        confidence=15,
    )


def _extract_section(text: str, header: re.Pattern[str], end: re.Pattern[str] | None = None):
    match = header.search(text)
    if match is None:
        return None
    start = match.end()
    tail = text[start:]
    stop = end.search(tail) if end else None
    finish = start + stop.start() if stop else len(text)
    raw = text[start:finish]
    leading = len(raw) - len(raw.lstrip())
    value = raw.strip()
    aligned_start = start + leading
    return value, aligned_start, aligned_start + len(value)


def _parse_edge_pairs(raw: str) -> tuple[tuple[str, str], ...]:
    matches = list(_EDGE_RE.finditer(raw))
    if not matches:
        raise ValueError("Список рёбер пуст или не соответствует формату A-B")
    residue = _EDGE_RE.sub("", raw)
    residue = re.sub(r"(?i)\b(?:и|and)\b", "", residue)
    if re.sub(r"[\s,;|()]+", "", residue):
        raise ValueError("В списке рёбер есть лишний текст; используйте пары A-B, B-C")
    result: list[tuple[str, str]] = []
    seen: set[frozenset[str]] = set()
    for match in matches:
        left, right = match.group(1), match.group(2)
        if left == right:
            raise ValueError(f"Петля {left}-{right} не поддерживается")
        key = frozenset((left, right))
        if key in seen:
            raise ValueError(f"Ребро {left}-{right} указано повторно")
        seen.add(key)
        result.append((left, right))
    return tuple(result)


def _decimal_cell(raw: str, row: str, column: str) -> Decimal | None:
    value = raw.strip().replace("\u00a0", "").replace(" ", "")
    if value.lower() in _MISSING_CELLS:
        return None
    if "," in value and "." not in value:
        value = value.replace(",", ".")
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError(f"Ячейка {row}/{column}: ожидалось число или пустая ячейка") from exc
    if not number.is_finite() or number < 0:
        raise ValueError(f"Ячейка {row}/{column}: расстояние должно быть конечным и неотрицательным")
    return number


def _split_table_row(line: str) -> list[str]:
    value = line.strip()
    if "|" in value:
        # A lone trailing pipe denotes an empty final cell; remove outer pipes
        # only for Markdown rows that have both delimiters.
        if value.startswith("|") and value.endswith("|"):
            value = value[1:-1]
        cells = [part.strip() for part in value.split("|")]
    elif ";" in value:
        cells = [part.strip() for part in value.split(";")]
    elif "\t" in value:
        cells = [part.strip() for part in value.split("\t")]
    else:
        cells = [part.strip() for part in value.split(",")]
    return cells


def _parse_distance_matrix(raw: str) -> tuple[tuple[str, ...], tuple[tuple[Decimal | None, ...], ...]]:
    lines = [
        line.strip() for line in raw.splitlines()
        if line.strip() and not re.fullmatch(r"[\s|:;-]+", line)
    ]
    if len(lines) < 2:
        raise ValueError("Матрица расстояний должна содержать заголовок и строки")
    header = _split_table_row(lines[0])
    if header and (not header[0] or header[0].lower() in {"вершина", "узел", "node", "vertex"}):
        header = header[1:]
    labels = tuple(header)
    if not labels or len(set(labels)) != len(labels):
        raise ValueError("Заголовки матрицы должны содержать уникальные метки вершин")
    if len(labels) > 12:
        raise ValueError("Поддерживается не более 12 вершин в таблице расстояний")

    row_values: dict[str, list[str]] = {}
    for number, line in enumerate(lines[1:], 2):
        cells = _split_table_row(line)
        if len(cells) != len(labels) + 1:
            raise ValueError(
                f"Строка матрицы {number}: нужны метка строки и {len(labels)} значений"
            )
        row_label = cells[0]
        if row_label not in labels:
            raise ValueError(f"Строка матрицы {number}: неизвестная вершина {row_label!r}")
        if row_label in row_values:
            raise ValueError(f"Строка матрицы: повторная вершина {row_label!r}")
        row_values[row_label] = cells[1:]
    if set(row_values) != set(labels):
        absent = sorted(set(labels) - set(row_values))
        raise ValueError("В матрице отсутствуют строки: " + ", ".join(absent))

    parsed: list[list[Decimal | None]] = []
    for row_label in labels:
        parsed.append([
            _decimal_cell(value, row_label, labels[index])
            for index, value in enumerate(row_values[row_label])
        ])
    size = len(labels)
    for i in range(size):
        if parsed[i][i] not in (None, Decimal(0)):
            raise ValueError(f"Диагональная ячейка {labels[i]}/{labels[i]} должна быть пустой или нулевой")
        parsed[i][i] = None
        for j in range(i + 1, size):
            if parsed[i][j] != parsed[j][i]:
                raise ValueError(
                    f"Матрица несимметрична в ячейках {labels[i]}/{labels[j]} и {labels[j]}/{labels[i]}"
                )
    return labels, tuple(tuple(row) for row in parsed)


def _requested_edges(text: str, matrix_finish: int, request_section) -> tuple[tuple[str, str], tuple[str, str]]:
    raw = request_section[0] if request_section is not None else text[matrix_finish:]
    if request_section is not None:
        pairs = _parse_edge_pairs(raw)
    else:
        try:
            pairs = _parse_edge_pairs(raw)
        except ValueError:
            pairs = ()
        if len(pairs) != 2:
            natural = re.findall(
                rf"(?i)\bмежду\s+({_LABEL})\s+(?:и|с)\s+({_LABEL})",
                raw,
            )
            pairs = tuple((left, right) for left, right in natural)
        if len(pairs) != 2:
            matches = list(_EDGE_RE.finditer(raw))
            if len(matches) == 2 and re.search(r"(?i)(найдите|определите|вычислите|сумм|расстояни)", raw):
                pairs = tuple((match.group(1), match.group(2)) for match in matches)
    if len(pairs) != 2:
        raise ValueError("Нужно явно указать ровно два ребра, например: A-B; C-D")
    return pairs[0], pairs[1]


def _build_topology(
    edges: Sequence[tuple[str, str]],
) -> tuple[tuple[str, ...], tuple[tuple[int, ...], ...]]:
    labels: list[str] = []
    for left, right in edges:
        for label in (left, right):
            if label not in labels:
                labels.append(label)
    if not labels:
        raise ValueError("Список рёбер не содержит вершин")
    if len(labels) > 12:
        raise ValueError("Поддерживается не более 12 вершин в графе")
    positions = {label: index for index, label in enumerate(labels)}
    matrix = [[0] * len(labels) for _ in labels]
    for left, right in edges:
        a, b = positions[left], positions[right]
        matrix[a][b] = matrix[b][a] = 1
    return tuple(labels), tuple(tuple(row) for row in matrix)


def _format_decimal(value: Decimal) -> str:
    result = format(value, "f")
    if "." in result:
        result = result.rstrip("0").rstrip(".")
    return result or "0"


def verify_weighted_mapping(
    source_labels: Sequence[str],
    topology: Sequence[Sequence[int]],
    table_labels: Sequence[str],
    distances: Sequence[Sequence[Decimal | None]],
    requested_edges: Sequence[tuple[str, str]],
    mapping: Sequence[int],
    claimed_total: Decimal,
) -> bool:
    """Independent post-check: bijection, every adjacency cell, queried edges and total."""
    size = len(source_labels)
    if len(table_labels) != size or len(mapping) != size:
        return False
    if sorted(mapping) != list(range(size)):
        return False
    if len(distances) != size or any(len(row) != size for row in distances):
        return False
    source_index = {label: index for index, label in enumerate(source_labels)}
    if len(requested_edges) != 2:
        return False
    for i in range(size):
        for j in range(size):
            expected = bool(topology[i][j])
            actual = distances[mapping[i]][mapping[j]] is not None
            if expected != actual:
                return False
    queried: list[Decimal] = []
    for left, right in requested_edges:
        if left not in source_index or right not in source_index:
            return False
        i, j = source_index[left], source_index[right]
        if not topology[i][j]:
            return False
        weight = distances[mapping[i]][mapping[j]]
        if weight is None:
            return False
        queried.append(weight)
    return queried[0] + queried[1] == claimed_total


def _search_mappings(
    source_labels: tuple[str, ...],
    topology: tuple[tuple[int, ...], ...],
    table_labels: tuple[str, ...],
    distances: tuple[tuple[Decimal | None, ...], ...],
    requested_edges: tuple[tuple[str, str], tuple[str, str]],
    *,
    max_nodes: int = 100_000,
) -> tuple[int, dict[Decimal, tuple[int, ...]], bool]:
    size = len(source_labels)
    source_degree = [sum(row) for row in topology]
    table_degree = [sum(weight is not None for weight in row) for row in distances]
    candidates = {
        index: tuple(target for target in range(size) if table_degree[target] == source_degree[index])
        for index in range(size)
    }
    order = tuple(sorted(range(size), key=lambda index: (len(candidates[index]), -source_degree[index], index)))
    source_position = {label: index for index, label in enumerate(source_labels)}
    requested_indices = tuple(
        (source_position[left], source_position[right]) for left, right in requested_edges
    )
    mapping = [-1] * size
    used: set[int] = set()
    examples: dict[Decimal, tuple[int, ...]] = {}
    nodes = 0
    count = 0
    exhausted = True

    def visit(depth: int) -> None:
        nonlocal nodes, count, exhausted
        if not exhausted:
            return
        nodes += 1
        if nodes > max_nodes:
            exhausted = False
            return
        if depth == size:
            count += 1
            pair_weights: list[Decimal] = []
            for left, right in requested_indices:
                weight = distances[mapping[left]][mapping[right]]
                if weight is None:
                    return
                pair_weights.append(weight)
            total = pair_weights[0] + pair_weights[1]
            examples.setdefault(total, tuple(mapping))
            if len(examples) > 1:
                return
            return
        source = order[depth]
        for target in candidates[source]:
            if target in used:
                continue
            valid = True
            for other in range(size):
                if mapping[other] == -1:
                    continue
                source_edge = bool(topology[source][other])
                target_edge = distances[target][mapping[other]] is not None
                if source_edge != target_edge:
                    valid = False
                    break
            if not valid:
                continue
            mapping[source] = target
            used.add(target)
            visit(depth + 1)
            used.remove(target)
            mapping[source] = -1
            if len(examples) > 1 or not exhausted:
                return

    visit(0)
    return count, examples, exhausted


def _code_for_sum(weights: tuple[Decimal, Decimal]) -> str:
    places = max(0, -min(weight.as_tuple().exponent for weight in weights))
    scale = 10 ** places
    units = tuple(int(weight * scale) for weight in weights)
    return (
        f"weights = {units!r}\n"
        f"scale = {scale}\n"
        "total_units = sum(weights)\n"
        "whole, fractional = divmod(total_units, scale)\n"
        f"digits = str(fractional).zfill({places}).rstrip('0')\n"
        "answer = str(whole) + ('.' + digits if digits else '')\n"
        "print(answer)"
    )


def solve_weighted_graph_from_text(text: str, data_file: str | None = None) -> Solution:
    """Extracts a labelled topology and a distance matrix, then verifies their mapping."""
    if data_file:
        return _needs_input(
            "Для этого решателя таблица должна быть передана в структурированном текстовом блоке; "
            "путь к файлу пока не подключён к weighted extraction.",
            recognized=text,
        )
    edge_section = _extract_section(text, _EDGE_HEADER, re.compile(
        r"(?im)^\s*(?:матрица\s+расстояний|таблица\s+расстояний|distance\s+matrix|"
        r"запрошенные\s+р[её]бра|искомые\s+р[её]бра|requested\s+edges)\s*[:=]"
    ))
    matrix_section = _extract_section(text, _MATRIX_HEADER, _MATRIX_END)
    request_section = _extract_section(text, _REQUEST_HEADER)
    if edge_section is None or matrix_section is None:
        return _needs_input(
            "Не найдены оба структурированных блока «Рёбра» и «Матрица расстояний».",
            recognized=text,
        )
    try:
        edge_raw, edge_start, edge_finish = edge_section
        matrix_raw, matrix_start, matrix_finish = matrix_section
        source_edges = _parse_edge_pairs(edge_raw)
        source_labels, topology = _build_topology(source_edges)
        table_labels, distances = _parse_distance_matrix(matrix_raw)
        if len(source_labels) != len(table_labels):
            raise ValueError(
                f"Число вершин не совпадает: в списке рёбер {len(source_labels)}, в матрице {len(table_labels)}"
            )
        requested = _requested_edges(text, matrix_finish, request_section)
        for left, right in requested:
            if left not in source_labels or right not in source_labels:
                raise ValueError(f"Запрошенное ребро {left}-{right} содержит неизвестную вершину")
            index = {label: i for i, label in enumerate(source_labels)}
            if topology[index[left]][index[right]] == 0:
                raise ValueError(f"Запрошенное ребро {left}-{right} отсутствует в списке рёбер")
    except (ValueError, InvalidOperation) as exc:
        return _needs_input(str(exc), recognized=text)

    context = ExtractionContext(text, "condition_text")
    context.add_text("topology_edges", source_edges, edge_start, edge_finish)
    context.add_text("distance_matrix", [
        [_format_decimal(value) if value is not None else None for value in row]
        for row in distances
    ], matrix_start, matrix_finish)
    request_raw = request_section[0] if request_section else text[matrix_finish:]
    request_start = request_section[1] if request_section else matrix_finish
    context.add_text("requested_edges", requested, request_start, request_start + len(request_raw))
    context.validate_complete()

    count, totals, exhausted = _search_mappings(
        source_labels, topology, table_labels, distances, requested
    )
    if not exhausted:
        return Solution(
            1, "weighted_graph_mapping", "map_topology_to_distance_matrix", "needs_input",
            warnings=["Поиск превышает защитный лимит; программа не делает предположение о сопоставлении."],
            missing=["Добавьте различающие вершины или предоставьте более ограничивающие данные."],
            provenance=context.provenance_dict(), confidence=35,
        )
    if not totals:
        return Solution(
            1, "weighted_graph_mapping", "map_topology_to_distance_matrix", "needs_input",
            warnings=["Топология списка рёбер не совпадает с топологией непустых ячеек матрицы расстояний."],
            missing=["Проверьте список рёбер, заголовки и пустые ячейки матрицы."],
            provenance=context.provenance_dict(), confidence=45,
        )
    if len(totals) > 1:
        alternatives = sorted(_format_decimal(value) for value in totals)
        return Solution(
            1, "weighted_graph_mapping", "map_topology_to_distance_matrix", "needs_input",
            parameters={"candidate_sums": alternatives, "valid_mapping_examples": count},
            warnings=["Допустимы несколько топологических биекций с разными суммами; единственный ответ не определяется."],
            missing=["Укажите дополнительную особенность схемы, однозначно различающую вершины."],
            provenance=context.provenance_dict(), confidence=60,
        )

    total, mapping = next(iter(totals.items()))
    if not verify_weighted_mapping(
        source_labels, topology, table_labels, distances, requested, mapping, total
    ):
        return Solution(
            1, "weighted_graph_mapping", "map_topology_to_distance_matrix", "error",
            warnings=["Независимая проверка биекции, топологии или суммы не пройдена."],
            provenance=context.provenance_dict(), confidence=0,
        )
    index = {label: i for i, label in enumerate(source_labels)}
    mapped_edges: list[tuple[str, str, Decimal]] = []
    for left, right in requested:
        weight = distances[mapping[index[left]]][mapping[index[right]]]
        assert weight is not None
        mapped_edges.append((left, right, weight))
    code = _code_for_sum((mapped_edges[0][2], mapped_edges[1][2]))
    from .core import verify_code
    answer = _format_decimal(total)
    code_ok, code_detail = verify_code(code, answer)
    result = Solution(
        1, "weighted_graph_mapping", "map_topology_to_distance_matrix",
        "solved" if code_ok else "error",
        answer if code_ok else None,
        {
            "mapping": {
                source_labels[i]: table_labels[mapping[i]]
                for i in range(len(source_labels))
            },
            "requested_edges": [
                {"source": [left, right], "distance": _format_decimal(weight)}
                for left, right, weight in mapped_edges
            ],
            "valid_mapping_count": count,
        },
        [
            "Построена топология неориентированного графа по явному списку рёбер.",
            "Перебраны биекции с сохранением смежности и степеней вершин.",
            f"Для {requested[0][0]}-{requested[0][1]} получено расстояние {_format_decimal(mapped_edges[0][2])}.",
            f"Для {requested[1][0]}-{requested[1][1]} получено расстояние {_format_decimal(mapped_edges[1][2])}.",
            f"Сумма расстояний равна {answer}.",
        ],
        [
            "A[u][v] = 1 тогда и только тогда, когда расстояние d[f(u)][f(v)] задано.",
            f"S = {_format_decimal(mapped_edges[0][2])} + {_format_decimal(mapped_edges[1][2])} = {answer}",
        ],
        code,
        ["Generated code использует целочисленное масштабирование, без float."],
        [f"Codegen-exec: {code_detail}"],
        confidence=92 if code_ok else 0,
        why_algorithm="Точный перебор биекций с отсечением по степеням и уже сопоставленным рёбрам.",
        code_verified=code_ok,
        provenance=context.provenance_dict(),
    )
    return result
