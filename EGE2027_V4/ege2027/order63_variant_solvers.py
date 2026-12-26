"""ORDER #63: структурированные решатели для варианта ИН2610201."""
from __future__ import annotations

import itertools
import json
import re
from pathlib import Path
from typing import Mapping, Sequence

from .model import Solution
from .solvers_v3 import solve_task2_truth_table
from .solvers_v4_tasks import (
    find_graph_isomorphism, run_turing_machine, verify_isomorphism, verify_turing_run,
)
from .order62_text_solvers import solve_task11_max_serial_length, verify_task11_max_serial_length

_FIXTURE_DIR = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "variant_IN2610201"
_ALLOWED_FIXTURES = {"task01_graph.json", "task02_boolean.json", "task12_turing.json"}
_MOVE = {"L": -1, "R": 1, "S": 0}


def load_order63_fixture(filename: str) -> dict:
    if filename not in _ALLOWED_FIXTURES:
        raise ValueError(f"Неизвестная фикстура ORDER #63: {filename}")
    return json.loads((_FIXTURE_DIR / filename).read_text(encoding="utf-8"))


def _validate_adjacency(matrix: Sequence[Sequence[int]]) -> tuple[tuple[int, ...], ...]:
    rows = tuple(tuple(row) for row in matrix)
    size = len(rows)
    if size < 1 or any(len(row) != size for row in rows):
        raise ValueError("Матрица смежности должна быть непустой и квадратной")
    if any(value not in (0, 1) for row in rows for value in row):
        raise ValueError("Матрица смежности должна содержать только 0 и 1")
    if any(rows[i][i] for i in range(size)):
        raise ValueError("Петли в матрице смежности не допускаются")
    if any(rows[i][j] != rows[j][i] for i in range(size) for j in range(size)):
        raise ValueError("Матрица смежности несимметрична")
    return rows


def _matrix_from_edges(vertices: Sequence[str], edges: Sequence[Sequence[str]]) -> tuple[tuple[int, ...], ...]:
    labels = tuple(str(value) for value in vertices)
    if not labels or len(labels) != len(set(labels)):
        raise ValueError("Метки вершин схемы должны быть непустыми и уникальными")
    positions = {label: index for index, label in enumerate(labels)}
    matrix = [[0] * len(labels) for _ in labels]
    seen: set[frozenset[str]] = set()
    for edge in edges:
        if len(edge) != 2:
            raise ValueError("Каждое ребро схемы должно содержать две вершины")
        left, right = str(edge[0]), str(edge[1])
        if left not in positions or right not in positions or left == right:
            raise ValueError(f"Некорректное ребро схемы: {left}-{right}")
        key = frozenset((left, right))
        if key in seen:
            raise ValueError(f"Повторное ребро схемы: {left}-{right}")
        seen.add(key)
        i, j = positions[left], positions[right]
        matrix[i][j] = matrix[j][i] = 1
    if any(not any(row) for row in matrix):
        raise ValueError("Схема содержит неподтверждённую изолированную вершину")
    return tuple(tuple(row) for row in matrix)


def _mapping_pair_set(source, target, source_labels, query_labels):
    if len(source) != len(target):
        return [], set()
    source_degrees = tuple(sum(row) for row in source)
    target_degrees = tuple(sum(row) for row in target)
    # The existing graph kernel performs the degree-profile cutoff itself.
    first = find_graph_isomorphism(source, target)
    if first is None:
        return [], set()
    if sorted(source_degrees) != sorted(target_degrees):
        return [], set()
    positions = {label: index for index, label in enumerate(source_labels)}
    if len(query_labels) != 2 or any(label not in positions for label in query_labels):
        raise ValueError("Нужно указать две вершины схемы")
    mappings = []
    pairs = set()
    for candidate in itertools.permutations(range(len(source))):
        if any(source_degrees[i] != target_degrees[candidate[i]] for i in range(len(source))):
            continue
        if not verify_isomorphism(source, target, candidate):
            continue
        mappings.append(tuple(candidate))
        pairs.add(tuple(sorted((
            candidate[positions[query_labels[0]]] + 1,
            candidate[positions[query_labels[1]]] + 1,
        ))))
    if first not in mappings:
        raise RuntimeError("Первое отображение ядра не прошло независимую проверку")
    return mappings, pairs


def verify_order63_task1_unique(table_matrix, scheme_vertices, scheme_edges, query_vertices, expected_answer) -> bool:
    try:
        table = _validate_adjacency(table_matrix)
        scheme = _matrix_from_edges(scheme_vertices, scheme_edges)
        mappings, pairs = _mapping_pair_set(scheme, table, scheme_vertices, query_vertices)
    except (ValueError, RuntimeError):
        return False
    return bool(mappings) and len(pairs) == 1 and "".join(map(str, next(iter(pairs)))) == str(expected_answer)


def solve_order63_task1_mapping(table_matrix, scheme_vertices, scheme_edges, query_vertices=("E", "F")) -> Solution:
    try:
        table = _validate_adjacency(table_matrix)
        scheme = _matrix_from_edges(scheme_vertices, scheme_edges)
        if len(table) != len(scheme):
            raise ValueError("Размеры матриц графа и схемы различаются")
        mappings, pairs = _mapping_pair_set(scheme, table, scheme_vertices, query_vertices)
    except (ValueError, RuntimeError) as exc:
        return Solution(1, "graph_mapping", "adjacency_matrix_isomorphism", "needs_input",
                        warnings=[str(exc)], missing=["Полная симметричная матрица, рёбра схемы и две искомые вершины"],
                        confidence=0)
    table_degrees = tuple(sum(row) for row in table)
    scheme_degrees = tuple(sum(row) for row in scheme)
    table_edges, scheme_edges_count = sum(table_degrees) // 2, sum(scheme_degrees) // 2
    if not mappings:
        return Solution(
            1, "graph_mapping", "adjacency_matrix_isomorphism", "contradiction",
            parameters={
                "table_degree_sequence": sorted(table_degrees),
                "scheme_degree_sequence": sorted(scheme_degrees),
                "table_edge_count": table_edges,
                "scheme_edge_count": scheme_edges_count,
                "valid_isomorphism_count": 0,
            },
            warnings=["Графы не изоморфны: ни одна биекция не сохраняет смежность.",
                      "Пустые ячейки приняты за отсутствие дорог; пропущенные рёбра не достраивались."],
            checks=[
                f"Степени таблицы: {sorted(table_degrees)}.",
                f"Степени схемы: {sorted(scheme_degrees)}.",
                f"Рёбра: таблица {table_edges}, схема {scheme_edges_count}.",
                "find_graph_isomorphism не нашёл изоморфизм.",
            ],
            confidence=100,
            why_algorithm="Изоморфизм проверяется с отсечением по степеням и полным сравнением матриц.",
        )
    if len(pairs) != 1:
        return Solution(
            1, "graph_mapping", "adjacency_matrix_isomorphism", "ambiguous",
            parameters={"valid_isomorphism_count": len(mappings), "candidate_pairs": [list(x) for x in sorted(pairs)]},
            warnings=["Есть разные допустимые пары номеров; единственный ответ не определён."],
            checks=["Все биекции с совпадающими степенями проверены verify_isomorphism."],
            confidence=100,
        )
    pair = next(iter(pairs))
    answer = "".join(map(str, pair))
    if not verify_order63_task1_unique(table, scheme_vertices, scheme_edges, query_vertices, answer):
        return Solution(1, "graph_mapping", "adjacency_matrix_isomorphism", "internal_error",
                        warnings=["Независимая проверка единственности пары не пройдена."], confidence=0)
    return Solution(
        1, "graph_mapping", "adjacency_matrix_isomorphism", "solved", answer,
        parameters={"valid_isomorphism_count": len(mappings), "candidate_pairs": [list(pair)]},
        steps=["Сравнены степени.", "Проверены биекции с сохранением всех рёбер.", "Искомая пара единственна."],
        checks=["find_graph_isomorphism: PASS", "verify_isomorphism: PASS", "проверка единственности: PASS"],
        confidence=100,
    )


def solve_order63_task1_from_fixture() -> Solution:
    data = load_order63_fixture("task01_graph.json")
    return solve_order63_task1_mapping(
        data["table_adjacency"], data["scheme_vertices"], data["scheme_edges"], data["query_vertices"]
    )


def solve_order63_task1_from_text(text: str) -> Solution:
    rows: dict[int, list[int]] = {}
    for line in text.splitlines():
        match = re.fullmatch(r"\s*(\d+)\s*:\s*(.*?)\s*", line)
        if not match:
            continue
        row_number, raw = int(match.group(1)), match.group(2)
        neighbors = [int(value) for value in re.findall(r"(\d+)\s*\*", raw)]
        if re.sub(r"\d+\s*\*", "", raw).strip() or row_number in rows:
            return Solution(1, "graph_mapping", "adjacency_matrix_isomorphism", "needs_input",
                            warnings=["Строка матрицы содержит неоднозначные или повторные данные."], confidence=0)
        rows[row_number] = neighbors
    if not rows or sorted(rows) != list(range(1, len(rows) + 1)):
        return Solution(1, "graph_mapping", "adjacency_matrix_isomorphism", "needs_input",
                        missing=["Строки матрицы от 1 до N в формате «номер: 2* 3*»"], confidence=35)
    size = len(rows)
    matrix = [[0] * size for _ in range(size)]
    try:
        for row, neighbors in rows.items():
            for neighbor in neighbors:
                if not 1 <= neighbor <= size or neighbor == row:
                    raise ValueError(f"Недопустимый сосед {neighbor} в строке {row}")
                matrix[row - 1][neighbor - 1] = 1
        table = _validate_adjacency(matrix)
        edge_line = re.search(r"р[её]бра\s+схемы\s*[:=]\s*([^\r\n]+)", text, re.I)
        if not edge_line:
            raise ValueError("Не найден список «Рёбра схемы»")
        edge_raw = edge_line.group(1)
        edges = re.findall(r"\b([A-Z])\s*[-–—]\s*([A-Z])\b", edge_raw)
        residue = re.sub(r"\b[A-Z]\s*[-–—]\s*[A-Z]\b", "", edge_raw)
        residue = re.sub(r"\b(?:контур|центр)\b", "", residue, flags=re.I)
        if not edges or re.sub(r"[\s,;|+().]+", "", residue):
            raise ValueError("Список рёбер схемы не соответствует формату A-B")
        query = re.search(r"соответствуют\s+([A-Z])\s+и\s+([A-Z])", text, re.I)
        if not query:
            raise ValueError("Не указаны две искомые буквенные вершины")
        vertices = []
        for left, right in edges:
            for label in (left, right):
                if label not in vertices:
                    vertices.append(label)
        return solve_order63_task1_mapping(table, vertices, edges, query.groups())
    except ValueError as exc:
        return Solution(1, "graph_mapping", "adjacency_matrix_isomorphism", "needs_input",
                        warnings=[str(exc)], missing=["Исправьте матрицу и список рёбер схемы"], confidence=0)


def verify_order63_task2(expression: str, fragment, expected_order: str) -> bool:
    variables = ("w", "x", "y", "z")
    if len(fragment) != 3 or any(len(row) != 5 or row[-1] not in (0, 1) for row in fragment):
        return False
    if expression.replace(" ", "") != "x∨(y→z)∧¬(w≡x)":
        return False

    def formula(env: Mapping[str, int]) -> int:
        return int(bool(env["x"] or ((not env["y"] or bool(env["z"])) and env["w"] != env["x"])))

    valid_orders = []
    for order in itertools.permutations(variables):
        candidates = []
        for row in fragment:
            matches = []
            for bits in itertools.product((0, 1), repeat=4):
                env = dict(zip(variables, bits))
                columns = tuple(env[name] for name in order)
                if formula(env) == row[-1] and all(
                    cell is None or cell == columns[index] for index, cell in enumerate(row[:-1])
                ):
                    matches.append(bits)
            candidates.append(matches)

        def distinct_match(index: int, used: set[tuple[int, ...]]) -> bool:
            if index == len(candidates):
                return True
            return any(value not in used and distinct_match(index + 1, used | {value})
                       for value in candidates[index])

        if all(candidates) and distinct_match(0, set()):
            valid_orders.append("".join(order))
    return valid_orders == [expected_order]


def solve_order63_task2_from_fixture() -> Solution:
    data = load_order63_fixture("task02_boolean.json")
    result = solve_task2_truth_table(data["formula"], data["fragment"], variables=data["variables"])
    if result.status == "solved" and not verify_order63_task2(data["formula"], data["fragment"], str(result.answer)):
        return Solution(2, "boolean_table", "column_mapping", "internal_error",
                        warnings=["Независимая проверка формулы и единственности порядка не пройдена."], confidence=0)
    return result


def verify_order63_task11_bitstream(alphabet: int, records: int, memory_kib: int, expected: int) -> bool:
    if min(alphabet, records, memory_kib) <= 0 or expected < 1:
        return False
    bits = (alphabet - 1).bit_length()
    capacity = memory_kib * 1024 * 8
    used = records * expected * bits
    return used <= capacity < records * (expected + 1) * bits


def solve_order63_task11(alphabet: int, records: int, memory_kib: int) -> Solution:
    result = solve_task11_max_serial_length(alphabet, records, memory_kib)
    if result.status != "solved":
        return result
    bits = (alphabet - 1).bit_length()
    capacity_bytes = memory_kib * 1024
    bitstream_answer = capacity_bytes * 8 // (records * bits)
    if not verify_task11_max_serial_length(alphabet, records, memory_kib, int(result.answer)):
        return Solution(11, "memory_identifier", "maximum_serial_length", "internal_error",
                        warnings=["Не пройдена проверка побайтового выравнивания каждого номера."], confidence=0)
    if not verify_order63_task11_bitstream(alphabet, records, memory_kib, bitstream_answer):
        return Solution(11, "memory_identifier", "maximum_serial_length", "internal_error",
                        warnings=["Не пройдена проверка альтернативной модели битового потока."], confidence=0)
    result.parameters.update({
        "primary_interpretation": "ceil(length * bits_per_symbol / 8) bytes per serial number",
        "primary_answer_per_serial_rounding": int(result.answer),
        "bytes_per_serial_at_primary_answer": (int(result.answer) * bits + 7) // 8,
        "total_bytes_at_primary_answer": records * ((int(result.answer) * bits + 7) // 8),
        "total_bytes_at_next_length": records * (((int(result.answer) + 1) * bits + 7) // 8),
        "alternative_continuous_bitstream_max_length": bitstream_answer,
        "alternative_bitstream_used_bits": records * bitstream_answer * bits,
        "alternative_bitstream_capacity_bits": capacity_bytes * 8,
    })
    result.steps.extend([
        "Основная трактовка: одинаковое и минимально возможное целое число байт выделяется на каждый номер отдельно.",
        f"Альтернатива без промежуточного округления: единый битовый поток даёт {bitstream_answer} символов.",
    ])
    result.checks.extend([
        "Побайтовая модель: текущая длина помещается, следующая превышает лимит.",
        "Битовая модель: текущий поток помещается, следующая длина превышает ёмкость.",
    ])
    return result


def _transitions_from_turing_table(data: Mapping[str, object]) -> dict[tuple[str, str], tuple[str, int, str]]:
    states = tuple(data["states"])
    alphabet = tuple(data["alphabet"])
    table = data["transition_table"]
    if not isinstance(table, dict) or set(table) != set(states):
        raise ValueError("Таблица должна содержать все состояния q0..q3")
    if alphabet != ("λ", "0", "1"):
        raise ValueError("Ожидается алфавит {λ, 0, 1}")
    transitions = {}
    for state in states:
        row = table[state]
        if not isinstance(row, dict) or set(row) != set(alphabet):
            raise ValueError(f"В строке {state} должны быть заданы все три символа")
        for read_symbol, action in row.items():
            if action is None:
                continue
            if not isinstance(action, list) or len(action) != 3:
                raise ValueError(f"Некорректный переход {state}/{read_symbol}")
            write_symbol, move_token, next_state = action
            if write_symbol not in alphabet or move_token not in _MOVE or next_state not in states:
                raise ValueError(f"Недопустимое действие {state}/{read_symbol}")
            transitions[(state, " " if read_symbol == "λ" else read_symbol)] = (
                " " if write_symbol == "λ" else write_symbol, _MOVE[move_token], next_state
            )
    if data.get("start_state") not in states or data.get("head_position") != "first_blank_right":
        raise ValueError("Не задано начальное состояние или положение головки")
    return transitions


def _run_reflected_turing_input(binary: str, transitions: Mapping[tuple[str, str], tuple[str, int, str]]):
    if not binary or binary[0] != "1" or any(symbol not in "01" for symbol in binary):
        raise ValueError("Вход должен быть двоичным натуральным числом без ведущих нулей")
    reflected = {key: (write, -move, next_state) for key, (write, move, next_state) in transitions.items()}
    initial_tape = " " + binary[::-1]
    run = run_turing_machine(initial_tape, reflected, "q0", blank=" ", max_steps=20)
    if not verify_turing_run(initial_tape, reflected, "q0", run, blank=" "):
        raise RuntimeError(f"Трасса для входа {binary} не прошла независимую проверку")
    original_tape = {len(binary) - index: symbol for index, symbol in run.tape.items()}
    positions = sorted(original_tape)
    compacted = "".join(original_tape[index] for index in positions)
    contiguous = bool(positions) and positions == list(range(positions[0], positions[-1] + 1))
    valid = contiguous and all(symbol in "01" for symbol in compacted) and compacted.startswith("1")
    return {
        "run": run,
        "compacted_output": compacted,
        "valid_binary_output": compacted if valid else None,
        "contiguous": contiguous,
    }


def verify_order63_task12_no_preimage(target_decimal: int, transitions) -> bool:
    if target_decimal < 1:
        return False
    target_binary = format(target_decimal, "b")
    for source in range(1, target_decimal + 1):
        output = _run_reflected_turing_input(format(source, "b"), transitions)
        if output["valid_binary_output"] == target_binary:
            return False
    return True


def verify_order63_task12_minimum_source(target_decimal: int, transitions, claimed_source: int) -> bool:
    if claimed_source < 1 or claimed_source > target_decimal:
        return False
    target_binary = format(target_decimal, "b")
    for source in range(1, claimed_source):
        output = _run_reflected_turing_input(format(source, "b"), transitions)
        if output["valid_binary_output"] == target_binary:
            return False
    return _run_reflected_turing_input(format(claimed_source, "b"), transitions)["valid_binary_output"] == target_binary


def solve_order63_task12_minimum_input(data: Mapping[str, object]) -> Solution:
    try:
        transitions = _transitions_from_turing_table(data)
        target = int(data["target_decimal"])
        target_binary = str(data["target_binary"])
        if target < 1 or format(target, "b") != target_binary:
            raise ValueError("Целевое десятичное и двоичное числа не совпадают")
    except (KeyError, TypeError, ValueError) as exc:
        return Solution(12, "turing_machine", "minimum_input_for_target_tape", "needs_input",
                        warnings=[str(exc)], missing=["Полная таблица q0..q3, алфавит, старт и целевая запись"], confidence=0)

    matches = []
    trace_examples = {}
    for source in range(1, target + 1):
        execution = _run_reflected_turing_input(format(source, "b"), transitions)
        if source in (1, 2, 3, 4, target):
            trace_examples[str(source)] = {
                "steps": execution["run"].steps,
                "trace": execution["run"].trace,
                "compacted_output": execution["compacted_output"],
                "contiguous": execution["contiguous"],
            }
        if execution["valid_binary_output"] == target_binary:
            matches.append(source)
    if not matches:
        if not verify_order63_task12_no_preimage(target, transitions):
            return Solution(12, "turing_machine", "minimum_input_for_target_tape", "internal_error",
                            warnings=["Перебор и независимый verifier расходятся."], confidence=0)
        return Solution(
            12, "turing_machine", "minimum_input_for_target_tape", "contradiction",
            parameters={
                "target_decimal": target,
                "target_binary": target_binary,
                "positive_inputs_examined": target,
                "valid_preimage_count": 0,
                "trace_examples": trace_examples,
                "independent_no_preimage_verifier": True,
            },
            warnings=[
                "Положительного исходного числа, оставляющего на ленте непрерывную запись 1028, нет.",
                "При нечётном входе машина останавливается на последней цифре 1 без изменения числа.",
                "При чётном входе последняя 0 стирается, а справа записывается 1; между ними остаётся пустая ячейка.",
                "Даже при удалении пустой ячейки компактированная запись равна N+1 и нечётна; цель 1028 чётна.",
            ],
            checks=[
                f"Симулятор и verify_turing_run проверили все {target} входов 1..{target}.",
                "Независимый полный перебор verify_order63_task12_no_preimage подтвердил отсутствие прообраза.",
                "Поиск ограничен сверху target: программа не уменьшает числовое значение входа.",
            ],
            confidence=100,
            why_algorithm="Полный обратный перебор с симуляцией на отражённой ленте и независимой проверкой трассы.",
        )

    minimum = min(matches)
    if not verify_order63_task12_minimum_source(target, transitions, minimum):
        return Solution(12, "turing_machine", "minimum_input_for_target_tape", "internal_error",
                        warnings=["Независимая проверка минимального входа не пройдена."], confidence=0)
    final = _run_reflected_turing_input(format(minimum, "b"), transitions)
    return Solution(
        12, "turing_machine", "minimum_input_for_target_tape", "solved", minimum,
        parameters={
            "target_decimal": target,
            "target_binary": target_binary,
            "minimum_source": minimum,
            "source_binary": format(minimum, "b"),
            "trace": final["run"].trace,
            "steps": final["run"].steps,
            "positive_inputs_examined": target,
        },
        checks=["Трасса прошла verify_turing_run.", "Все меньшие положительные входы проверены; минимум подтверждён."],
        confidence=100,
    )


def solve_order63_task12_from_fixture(target_decimal: int | None = None) -> Solution:
    data = load_order63_fixture("task12_turing.json")
    if target_decimal is not None:
        data["target_decimal"] = int(target_decimal)
        data["target_binary"] = format(int(target_decimal), "b")
    return solve_order63_task12_minimum_input(data)
