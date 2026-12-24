"""Вычислительные решатели для задач ЕГЭ №1 (графы).

Модуль решает изоморфизм двух явно заданных неориентированных графов.
Преобразование рисунка/таблицы условия в матрицу смежности остаётся отдельным
этапом и не подменяется эвристическим чтением произвольного текста.
"""
from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import itertools
import re
from typing import Mapping, Sequence

from .model import Solution


Matrix = Sequence[Sequence[int]]


def _validate_matrix(matrix: Matrix, name: str) -> tuple[tuple[int, ...], ...]:
    """Проверяет квадратную симметричную бинарную матрицу без петель."""
    raw_rows = tuple(tuple(row) for row in matrix)
    if any(value not in (0, 1) for row in raw_rows for value in row):
        raise ValueError(f"{name}: допустимы только целые значения 0 и 1")
    rows = tuple(tuple(value for value in row) for row in raw_rows)
    size = len(rows)
    if size == 0 or any(len(row) != size for row in rows):
        raise ValueError(f"{name}: матрица должна быть непустой и квадратной")
    if any(rows[i][i] for i in range(size)):
        raise ValueError(f"{name}: петли не поддерживаются")
    if any(rows[i][j] != rows[j][i] for i in range(size) for j in range(size)):
        raise ValueError(f"{name}: ожидается неориентированный граф")
    return rows


def verify_isomorphism(source: Matrix, target: Matrix, mapping: Sequence[int]) -> bool:
    """Независимо проверяет биекцию и сохранение всех рёбер."""
    left = _validate_matrix(source, "Исходный граф")
    right = _validate_matrix(target, "Целевой граф")
    size = len(left)
    if len(right) != size or len(mapping) != size:
        return False
    if sorted(mapping) != list(range(size)):
        return False
    return all(left[i][j] == right[mapping[i]][mapping[j]]
               for i in range(size) for j in range(size))


def find_graph_isomorphism(source: Matrix, target: Matrix) -> tuple[int, ...] | None:
    """Находит детерминированное отображение вершин или возвращает None."""
    left = _validate_matrix(source, "Исходный граф")
    right = _validate_matrix(target, "Целевой граф")
    size = len(left)
    if len(right) != size:
        return None

    left_degree = tuple(sum(row) for row in left)
    right_degree = tuple(sum(row) for row in right)
    left_profile = tuple(sorted(left_degree))
    right_profile = tuple(sorted(right_degree))
    if left_profile != right_profile:
        return None

    candidates = {
        vertex: tuple(target_vertex for target_vertex in range(size)
                      if right_degree[target_vertex] == left_degree[vertex])
        for vertex in range(size)
    }
    order = tuple(sorted(range(size), key=lambda vertex: (len(candidates[vertex]), -left_degree[vertex], vertex)))
    mapping = [-1] * size
    used: set[int] = set()

    def search(depth: int) -> bool:
        if depth == size:
            return True
        vertex = order[depth]
        for target_vertex in candidates[vertex]:
            if target_vertex in used:
                continue
            if any(mapping[other] != -1 and
                   left[vertex][other] != right[target_vertex][mapping[other]]
                   for other in range(size)):
                continue
            mapping[vertex] = target_vertex
            used.add(target_vertex)
            if search(depth + 1):
                return True
            used.remove(target_vertex)
            mapping[vertex] = -1
        return False

    if not search(0):
        return None
    result = tuple(mapping)
    if not verify_isomorphism(left, right, result):
        raise RuntimeError("Внутренняя проверка найденного изоморфизма не пройдена")
    return result


def solve_task1_graph_mapping(
    source: Matrix,
    target: Matrix,
    source_labels: Sequence[str] | None = None,
    target_labels: Sequence[str] | None = None,
) -> Solution:
    """Решает подтип №1 для двух заданных матриц смежности."""
    left = _validate_matrix(source, "Исходный граф")
    right = _validate_matrix(target, "Целевой граф")
    size = len(left)
    if source_labels is not None and len(source_labels) != size:
        raise ValueError("Число меток исходного графа не совпадает с числом вершин")
    if target_labels is not None and len(target_labels) != size:
        raise ValueError("Число меток целевого графа не совпадает с числом вершин")

    mapping = find_graph_isomorphism(left, right)
    if mapping is None:
        return Solution(
            1, "graph_mapping", "adjacency_matrix_isomorphism", "unsupported",
            warnings=["Графы не изоморфны: взаимно-однозначное сопоставление не существует."],
            confidence=96,
        )

    left_names = tuple(source_labels or (str(i + 1) for i in range(size)))
    right_names = tuple(target_labels or (str(i + 1) for i in range(size)))
    pairs = tuple((left_names[i], right_names[mapping[i]]) for i in range(size))
    answer = "; ".join(f"{a}→{b}" for a, b in pairs)
    code = (
        "from itertools import permutations\n"
        f"source = {left!r}\n"
        f"target = {right!r}\n"
        "answer = None\n"
        "for candidate in permutations(range(len(source))):\n"
        "    if all(source[i][j] == target[candidate[i]][candidate[j]] "
        "for i in range(len(source)) for j in range(len(source))):\n"
        "        answer = candidate\n"
        "        break\n"
        "print(answer)"
    )
    return Solution(
        1, "graph_mapping", "adjacency_matrix_isomorphism", "solved", answer,
        {"mapping_indices": mapping, "mapping_labels": pairs},
        [
            "Сравнены степени вершин двух графов.",
            "Найдено взаимно-однозначное отображение, сохраняющее смежность.",
            "Независимая проверка подтвердила все пары вершин.",
        ],
        ["deg(u) = deg(f(u))", "A[u][v] = B[f(u)][f(v)]"],
        code,
        ["Код перебирает биекции вершин и проверяет сохранение каждой пары смежности."],
        ["Решатель принимает уже извлечённые матрицы смежности.", "Автоматическое чтение рисунка условия не реализовано."],
        confidence=96,
        why_algorithm="Изоморфизм графов проверяется биекцией вершин с сохранением смежности.",
        code_verified=None,
    )


Task1DistanceMatrix = Sequence[Sequence[object]]


def parse_task1_question(question: str, size: int) -> tuple[tuple[str, str], ...]:
    """Extracts one or two requested labelled roads from common EGE phrasings."""
    normalized = question.lower().replace("ё", "е")
    verbs = re.compile(
        r"\b(?:найти|найдите|найди|определить|определите|определи|"
        r"вычислить|вычислите|вычисли|указать|укажите|укажи)\b"
    )
    if not verbs.search(normalized):
        raise ValueError("Вопрос должен содержать глагол действия: найти, найдите, определите, вычислите или укажите.")
    matches = re.findall(r"(?<![A-Z])([A-Z])\s*[-–—]\s*([A-Z])(?![A-Z])", question.upper())
    if not matches:
        raise ValueError("В вопросе не найдены пары вершин вида A-B.")
    if len(matches) > 2:
        raise ValueError("Для задания №1 поддерживается запрос одной дороги или суммы двух дорог.")
    labels = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:size]
    normalized_pairs: list[tuple[str, str]] = []
    seen: set[frozenset[str]] = set()
    for left, right in matches:
        if left not in labels or right not in labels:
            raise ValueError(f"Вершина {left if left not in labels else right} отсутствует: доступны {', '.join(labels)}.")
        if left == right:
            raise ValueError("В запросе указана петля; дорога должна соединять разные вершины.")
        key = frozenset((left, right))
        if key in seen:
            raise ValueError(f"Ребро {left}-{right} указано повторно.")
        seen.add(key)
        normalized_pairs.append((left, right))
    return tuple(normalized_pairs)


def _normalise_task1_distance_matrix(matrix: Task1DistanceMatrix) -> tuple[tuple[Decimal | None, ...], ...]:
    """Validates and converts the weighted undirected distance matrix."""
    rows = [list(row) for row in matrix]
    size = len(rows)
    if not 2 <= size <= 12 or any(len(row) != size for row in rows):
        raise ValueError("Матрица расстояний должна быть квадратной, размером от 2 до 12.")
    parsed: list[list[Decimal | None]] = []
    for row_index, row in enumerate(rows):
        parsed_row: list[Decimal | None] = []
        for column_index, raw in enumerate(row):
            text = "" if raw is None else str(raw).strip().replace(",", ".")
            if row_index == column_index:
                if text not in {"", "-", "—", "–"}:
                    raise ValueError(f"Диагональная ячейка П{row_index + 1} должна быть '-'.")
                parsed_row.append(None)
                continue
            if text in {"", "-", "—", "–"}:
                parsed_row.append(None)
                continue
            try:
                value = Decimal(text)
            except InvalidOperation as exc:
                raise ValueError(
                    f"Ячейка П{row_index + 1}–П{column_index + 1}: ожидалось число или '-'."
                ) from exc
            if not value.is_finite() or value < 0:
                raise ValueError("Длина дороги должна быть конечным неотрицательным числом.")
            parsed_row.append(value)
        parsed.append(parsed_row)
    for row_index in range(size):
        for column_index in range(row_index + 1, size):
            if parsed[row_index][column_index] != parsed[column_index][row_index]:
                raise ValueError(
                    f"Матрица расстояний несимметрична: П{row_index + 1}–П{column_index + 1}."
                )
    return tuple(tuple(row) for row in parsed)


def _normalise_task1_degrees(degrees: Sequence[object] | Mapping[str, object], size: int) -> tuple[int, ...]:
    """Converts the A..N degree vector and checks the handshake invariant."""
    labels = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:size]
    raw_values = [degrees.get(label) for label in labels] if isinstance(degrees, Mapping) else list(degrees)
    if len(raw_values) != size:
        raise ValueError("Количество степеней должно совпадать с количеством пунктов матрицы.")
    values: list[int] = []
    for index, raw in enumerate(raw_values):
        if raw is None or str(raw).strip() == "":
            raise ValueError(f"Не заполнена степень вершины {labels[index]}.")
        if isinstance(raw, bool) or not str(raw).strip().isdigit():
            raise ValueError(f"Степень вершины {labels[index]} должна быть целым неотрицательным числом.")
        degree = int(raw)
        if not 0 <= degree < size:
            raise ValueError(f"Степень вершины {labels[index]} должна быть в диапазоне 0..{size - 1}.")
        values.append(degree)
    if sum(values) % 2:
        raise ValueError("Сумма степеней вершин нечётная; такой граф невозможен.")
    return tuple(values)


def _task1_matrix_degrees(matrix: tuple[tuple[Decimal | None, ...], ...]) -> tuple[int, ...]:
    return tuple(sum(value is not None for value in row) for row in matrix)


def _format_task1_decimal(value: Decimal) -> str:
    if value == 0:
        return "0"
    return format(value.normalize(), "f")


def _task1_mapping_is_valid(
    matrix: tuple[tuple[Decimal | None, ...], ...],
    degrees: tuple[int, ...],
    requested: tuple[tuple[str, str], ...],
    mapping: Sequence[int],
) -> bool:
    size = len(matrix)
    if len(mapping) != size or sorted(mapping) != list(range(size)):
        return False
    table_degrees = _task1_matrix_degrees(matrix)
    if any(degrees[index] != table_degrees[mapping[index]] for index in range(size)):
        return False
    positions = {letter: index for index, letter in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:size])}
    return all(
        matrix[mapping[positions[left]]][mapping[positions[right]]] is not None
        for left, right in requested
    )


def verify_task1_uniqueness(
    matrix: Task1DistanceMatrix,
    degrees: Sequence[object] | Mapping[str, object],
    question: str,
    mapping: Sequence[int],
    expected_answer: str | int,
) -> bool:
    """Independently verifies the mapping and that exactly one valid bijection exists.

    Graphs of up to six vertices use a full permutation oracle. Larger inputs use
    a natural-order search independent from the solver's degree-first search order.
    """
    try:
        weights = _normalise_task1_distance_matrix(matrix)
        degree_values = _normalise_task1_degrees(degrees, len(weights))
        requested = parse_task1_question(question, len(weights))
    except (ValueError, InvalidOperation):
        return False
    size = len(weights)
    expected_mapping = tuple(mapping)
    if not _task1_mapping_is_valid(weights, degree_values, requested, expected_mapping):
        return False
    positions = {letter: index for index, letter in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:size])}
    selected_weights = [
        weights[expected_mapping[positions[left]]][expected_mapping[positions[right]]]
        for left, right in requested
    ]
    if any(value is None for value in selected_weights):
        return False
    calculated = sum((value for value in selected_weights if value is not None), Decimal(0))
    if _format_task1_decimal(calculated) != str(expected_answer):
        return False

    count = 0
    only_mapping: tuple[int, ...] | None = None
    if size <= 6:
        candidates = itertools.permutations(range(size))
        for candidate in candidates:
            if _task1_mapping_is_valid(weights, degree_values, requested, candidate):
                count += 1
                only_mapping = tuple(candidate)
                if count > 1:
                    return False
    else:
        matrix_degrees = _task1_matrix_degrees(weights)
        assigned = [-1] * size
        used: set[int] = set()

        def visit(letter_index: int) -> None:
            nonlocal count, only_mapping
            if count > 1:
                return
            if letter_index == size:
                candidate = tuple(assigned)
                if _task1_mapping_is_valid(weights, degree_values, requested, candidate):
                    count += 1
                    only_mapping = candidate
                return
            for point_index in range(size):
                if point_index in used or matrix_degrees[point_index] != degree_values[letter_index]:
                    continue
                assigned[letter_index] = point_index
                used.add(point_index)
                visit(letter_index + 1)
                used.remove(point_index)
                assigned[letter_index] = -1
                if count > 1:
                    return

        visit(0)
    return count == 1 and only_mapping == expected_mapping


def solve_task1_graph(
    matrix: Task1DistanceMatrix,
    degrees: Sequence[object] | Mapping[str, object],
    question: str,
) -> Solution:
    """Maps lettered graph vertices to numbered points and verifies uniqueness."""
    try:
        weights = _normalise_task1_distance_matrix(matrix)
        degree_values = _normalise_task1_degrees(degrees, len(weights))
        requested = parse_task1_question(question, len(weights))
    except (ValueError, InvalidOperation) as exc:
        return Solution(
            1, "weighted_graph_mapping", "degree_constrained_weight_mapping", "needs_input",
            warnings=[str(exc)], confidence=0,
        )

    size = len(weights)
    table_degrees = _task1_matrix_degrees(weights)
    if sorted(degree_values) != sorted(table_degrees):
        return Solution(
            1, "weighted_graph_mapping", "degree_constrained_weight_mapping", "contradiction",
            parameters={"letter_degrees": degree_values, "table_degrees": table_degrees},
            warnings=["Степени вершин на рисунке не совпадают с числом дорог в строках таблицы."],
            confidence=100,
        )

    labels = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:size]
    positions = {letter: index for index, letter in enumerate(labels)}
    candidates = {
        index: tuple(point for point, degree in enumerate(table_degrees) if degree == degree_values[index])
        for index in range(size)
    }
    order = tuple(sorted(range(size), key=lambda index: (len(candidates[index]), -degree_values[index], index)))
    assigned = [-1] * size
    used: set[int] = set()
    mappings: list[tuple[int, ...]] = []
    visited_nodes = 0

    def visit(depth: int) -> None:
        nonlocal visited_nodes
        if len(mappings) >= 2:
            return
        visited_nodes += 1
        if depth == size:
            candidate = tuple(assigned)
            if _task1_mapping_is_valid(weights, degree_values, requested, candidate):
                mappings.append(candidate)
            return
        letter_index = order[depth]
        for point_index in candidates[letter_index]:
            if point_index in used:
                continue
            valid = True
            for left, right in requested:
                left_index, right_index = positions[left], positions[right]
                if left_index == letter_index and assigned[right_index] != -1:
                    valid = weights[point_index][assigned[right_index]] is not None
                elif right_index == letter_index and assigned[left_index] != -1:
                    valid = weights[assigned[left_index]][point_index] is not None
                if not valid:
                    break
            if not valid:
                continue
            assigned[letter_index] = point_index
            used.add(point_index)
            visit(depth + 1)
            used.remove(point_index)
            assigned[letter_index] = -1
            if len(mappings) >= 2:
                return

    visit(0)
    if not mappings:
        return Solution(
            1, "weighted_graph_mapping", "degree_constrained_weight_mapping", "contradiction",
            parameters={"letter_degrees": degree_values, "table_degrees": table_degrees},
            warnings=["Не существует биекции, совместимой со степенями вершин и запрошенными дорогами."],
            checks=[f"Перебрано узлов поиска: {visited_nodes}."],
            confidence=100,
        )

    if len(mappings) > 1:
        first, second = mappings[0], mappings[1]
        ambiguous_letters = [
            f"{labels[index]}: П{first[index] + 1} или П{second[index] + 1}"
            for index in range(size) if first[index] != second[index]
        ]
        examples = [
            {labels[index]: f"П{candidate[index] + 1}" for index in range(size)}
            for candidate in (first, second)
        ]
        return Solution(
            1, "weighted_graph_mapping", "degree_constrained_weight_mapping", "ambiguous",
            parameters={
                "candidate_mappings": examples,
                "indistinguishable_pairs": ambiguous_letters,
                "valid_mapping_count": "не менее 2",
            },
            warnings=["Найдено как минимум две допустимые биекции. Для единственного ответа нужны дополнительные данные рисунка."],
            checks=[f"Поиск остановлен после обнаружения второй биекции; узлов посещено: {visited_nodes}."],
            confidence=100,
        )

    mapping = mappings[0]
    selected_weights = [
        weights[mapping[positions[left]]][mapping[positions[right]]]
        for left, right in requested
    ]
    if any(value is None for value in selected_weights):
        return Solution(
            1, "weighted_graph_mapping", "degree_constrained_weight_mapping", "contradiction",
            warnings=["Запрошенная дорога отсутствует в таблице расстояний."], confidence=100,
        )
    total = sum((value for value in selected_weights if value is not None), Decimal(0))
    answer = _format_task1_decimal(total)
    if not verify_task1_uniqueness(matrix, degrees, question, mapping, answer):
        return Solution(
            1, "weighted_graph_mapping", "degree_constrained_weight_mapping", "internal_error",
            warnings=["Независимая проверка биекции, ответа или единственности не пройдена."],
            confidence=0,
        )
    mapping_labels = {labels[index]: f"П{mapping[index] + 1}" for index in range(size)}
    edge_details = [
        {
            "edge": f"{left}-{right}",
            "points": [mapping_labels[left], mapping_labels[right]],
            "weight": _format_task1_decimal(weight),
        }
        for (left, right), weight in zip(requested, selected_weights)
        if weight is not None
    ]
    return Solution(
        1, "weighted_graph_mapping", "degree_constrained_weight_mapping", "solved",
        answer,
        {
            "mapping": mapping_labels,
            "mapping_indices": mapping,
            "requested_edges": edge_details,
            "valid_mapping_count": 1,
            "road_lengths": [_format_task1_decimal(value) for value in selected_weights if value is not None],
        },
        [
            "Степени вершин сопоставлены со степенями строк матрицы расстояний.",
            "Перебраны все биекции, совместимые с запрошенными дорогами.",
            "Найдена ровно одна допустимая биекция.",
        ],
        [
            "deg(letter) = deg(point)",
            "Каждая запрошенная дорога должна соответствовать непустой ячейке матрицы.",
            "Ответ — сумма длин запрошенных дорог.",
        ],
        "",
        [],
        ["Независимый verifier перебрал отображения и подтвердил единственность.", "Матрица проверена на симметрию."],
        confidence=100,
        why_algorithm="Биекция ищется по ограничениям степеней и факту существования запрошенных дорог; единственность повторно проверяется независимым алгоритмом.",
        code_verified=True,
    )


@dataclass(frozen=True)
class TuringRun:
    """Неизменяемый результат исполнения машины Тьюринга."""

    tape: dict[int, str]
    state: str
    head: int
    steps: int
    trace: tuple[tuple[str, int, str, str, int, str], ...]
    halted: bool


def run_turing_machine(
    initial_tape: str,
    transitions: Mapping[tuple[str, str], tuple[str, int, str]],
    start_state: str,
    halt_states: Sequence[str] = (),
    blank: str = " ",
    max_steps: int = 100_000,
) -> TuringRun:
    """Исполняет детерминированную машину на разреженной бесконечной ленте."""
    if len(blank) != 1:
        raise ValueError("Пустой символ должен состоять из одного знака")
    if max_steps < 1:
        raise ValueError("Лимит шагов должен быть положительным")
    rules = dict(transitions)
    for key, rule in rules.items():
        if len(key) != 2 or len(rule) != 3:
            raise ValueError("Переход должен иметь формат (состояние, символ) → (запись, сдвиг, состояние)")
        write, move, _ = rule
        if len(key[1]) != 1 or len(write) != 1 or move not in (-1, 0, 1):
            raise ValueError("Символы должны быть односимвольными, сдвиг — -1, 0 или 1")

    tape = {index: symbol for index, symbol in enumerate(initial_tape) if symbol != blank}
    state = start_state
    head = 0
    trace: list[tuple[str, int, str, str, int, str]] = []
    halted = state in halt_states

    while not halted and len(trace) < max_steps:
        read = tape.get(head, blank)
        rule = rules.get((state, read))
        if rule is None:
            halted = True
            break
        write, move, next_state = rule
        trace.append((state, head, read, write, move, next_state))
        if write == blank:
            tape.pop(head, None)
        else:
            tape[head] = write
        head += move
        state = next_state
        halted = state in halt_states

    if not halted:
        raise TimeoutError(f"Машина не остановилась за {max_steps} шагов")
    return TuringRun(dict(tape), state, head, len(trace), tuple(trace), True)


def verify_turing_run(
    initial_tape: str,
    transitions: Mapping[tuple[str, str], tuple[str, int, str]],
    start_state: str,
    result: TuringRun,
    halt_states: Sequence[str] = (),
    blank: str = " ",
) -> bool:
    """Проверяет трассу переход за переходом без повторного запуска решателя."""
    tape = {index: symbol for index, symbol in enumerate(initial_tape) if symbol != blank}
    state = start_state
    head = 0
    if state in halt_states and result.trace:
        return False
    for old_state, old_head, read, write, move, next_state in result.trace:
        if state != old_state or head != old_head or tape.get(head, blank) != read:
            return False
        rule = transitions.get((state, read))
        if rule != (write, move, next_state) or move not in (-1, 0, 1):
            return False
        if write == blank:
            tape.pop(head, None)
        else:
            tape[head] = write
        head += move
        state = next_state
    if state not in halt_states and (state, tape.get(head, blank)) in transitions:
        return False
    return (result.halted and result.steps == len(result.trace)
            and result.state == state and result.head == head and result.tape == tape)


def solve_task12_turing(
    initial_tape: str,
    transitions: Mapping[tuple[str, str], tuple[str, int, str]],
    start_state: str,
    halt_states: Sequence[str] = (),
    blank: str = " ",
    max_steps: int = 100_000,
) -> Solution:
    """Решает вычислительный подтип №12 по явной таблице переходов."""
    result = run_turing_machine(initial_tape, transitions, start_state, halt_states, blank, max_steps)
    if not verify_turing_run(initial_tape, transitions, start_state, result, halt_states, blank):
        raise RuntimeError("Независимая проверка трассы машины Тьюринга не пройдена")
    if result.tape:
        left, right = min(result.tape), max(result.tape)
        output = "".join(result.tape.get(index, blank) for index in range(left, right + 1))
    else:
        output = ""
    code = (
        f"initial_tape = {initial_tape!r}\n"
        f"transitions = {dict(transitions)!r}\n"
        f"blank = {blank!r}\n"
        f"halt_states = {tuple(halt_states)!r}\n"
        f"state = {start_state!r}\n"
        "head = 0\n"
        "tape = {i: ch for i, ch in enumerate(initial_tape) if ch != blank}\n"
        f"max_steps = {max_steps}\n"
        "for _ in range(max_steps):\n"
        "    if state in halt_states:\n"
        "        break\n"
        "    read = tape.get(head, blank)\n"
        "    rule = transitions.get((state, read))\n"
        "    if rule is None:\n"
        "        break\n"
        "    write, move, next_state = rule\n"
        "    if write == blank:\n"
        "        tape.pop(head, None)\n"
        "    else:\n"
        "        tape[head] = write\n"
        "    head += move\n"
        "    state = next_state\n"
        "else:\n"
        "    raise RuntimeError('Машина не остановилась за max_steps')\n"
        "if tape:\n"
        "    left, right = min(tape), max(tape)\n"
        "    answer = ''.join(tape.get(i, blank) for i in range(left, right + 1))\n"
        "else:\n"
        "    answer = ''\n"
        "print(answer)"
    )
    return Solution(
        12, "turing_machine", "execute_transition_table", "solved", output,
        {"steps": result.steps, "final_state": result.state, "head_position": result.head,
         "tape": dict(result.tape)},
        [f"Исполнено переходов: {result.steps}.", f"Конечное состояние: {result.state}.",
         f"Содержимое ленты: {output!r}.", "Трасса независимо проверена по таблице переходов."],
        ["(state, symbol) → (write, move, next_state)", "move ∈ {-1, 0, 1}"],
        code,
        ["Лента бесконечна в обе стороны; не записанные ячейки содержат пустой символ.",
         "Исполнение ограничено заданным max_steps."],
        ["Требуется вручную передать таблицу переходов; разбор табличного рисунка условия не реализован."],
        confidence=96,
        why_algorithm="Детерминированная симуляция конечного числа переходов с независимой проверкой трассы.",
    )
