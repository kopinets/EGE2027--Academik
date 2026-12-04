"""Вычислительные решатели для задач ЕГЭ №1 (графы).

Модуль решает изоморфизм двух явно заданных неориентированных графов.
Преобразование рисунка/таблицы условия в матрицу смежности остаётся отдельным
этапом и не подменяется эвристическим чтением произвольного текста.
"""
from __future__ import annotations

from itertools import permutations
from typing import Sequence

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
