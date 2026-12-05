"""Вычислительные решатели для задач ЕГЭ №1 (графы).

Модуль решает изоморфизм двух явно заданных неориентированных графов.
Преобразование рисунка/таблицы условия в матрицу смежности остаётся отдельным
этапом и не подменяется эвристическим чтением произвольного текста.
"""
from __future__ import annotations

from dataclasses import dataclass
from itertools import permutations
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
