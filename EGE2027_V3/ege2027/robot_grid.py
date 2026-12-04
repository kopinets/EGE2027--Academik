"""Динамика робота на прямоугольной таблице с запрещёнными клетками и переходами."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .model import Solution

Cell = tuple[int, int]
Edge = tuple[Cell, Cell]


@dataclass(frozen=True)
class RobotPathResult:
    """Минимум, максимум и число допустимых путей от старта к финишу."""

    minimum: int | None
    maximum: int | None
    path_count: int


def _normalize_edge(edge: Edge) -> Edge:
    return tuple(sorted(edge))  # type: ignore[return-value]


def robot_grid_dp(
    weights: Sequence[Sequence[int]],
    blocked_cells: set[Cell] | frozenset[Cell] = frozenset(),
    blocked_edges: set[Edge] | frozenset[Edge] = frozenset(),
) -> RobotPathResult:
    """Считает min/max сумму клеток для ходов только вправо и вниз."""
    rows = len(weights)
    if rows == 0 or not weights[0]:
        raise ValueError("Таблица должна быть непустой")
    columns = len(weights[0])
    if any(len(row) != columns for row in weights):
        raise ValueError("Таблица должна быть прямоугольной")
    if any(not isinstance(value, int) for row in weights for value in row):
        raise TypeError("Вес каждой клетки должен быть целым")
    if any(not (0 <= r < rows and 0 <= c < columns) for r, c in blocked_cells):
        raise ValueError("Запрещённая клетка вне таблицы")
    normalized_edges = {_normalize_edge(edge) for edge in blocked_edges}
    for left, right in normalized_edges:
        if not (0 <= left[0] < rows and 0 <= left[1] < columns
                and 0 <= right[0] < rows and 0 <= right[1] < columns):
            raise ValueError("Запрещённый переход выходит за таблицу")
        if abs(left[0] - right[0]) + abs(left[1] - right[1]) != 1:
            raise ValueError("Запрещённый переход должен соединять соседние клетки")

    minimum: list[list[int | None]] = [[None] * columns for _ in range(rows)]
    maximum: list[list[int | None]] = [[None] * columns for _ in range(rows)]
    counts = [[0] * columns for _ in range(rows)]
    if (0, 0) in blocked_cells or (rows - 1, columns - 1) in blocked_cells:
        return RobotPathResult(None, None, 0)

    minimum[0][0] = maximum[0][0] = weights[0][0]
    counts[0][0] = 1
    for r in range(rows):
        for c in range(columns):
            if (r, c) == (0, 0) or (r, c) in blocked_cells:
                continue
            candidates: list[tuple[int, int, int]] = []
            for previous in ((r - 1, c), (r, c - 1)):
                pr, pc = previous
                if pr < 0 or pc < 0 or minimum[pr][pc] is None:
                    continue
                if _normalize_edge((previous, (r, c))) in normalized_edges:
                    continue
                candidates.append((minimum[pr][pc], maximum[pr][pc], counts[pr][pc]))  # type: ignore[arg-type]
            if not candidates:
                continue
            minimum[r][c] = min(item[0] for item in candidates) + weights[r][c]
            maximum[r][c] = max(item[1] for item in candidates) + weights[r][c]
            counts[r][c] = sum(item[2] for item in candidates)

    return RobotPathResult(minimum[-1][-1], maximum[-1][-1], counts[-1][-1])


def verify_robot_paths_bruteforce(
    weights: Sequence[Sequence[int]],
    blocked_cells: set[Cell] | frozenset[Cell],
    blocked_edges: set[Edge] | frozenset[Edge],
    result: RobotPathResult,
) -> bool:
    """Независимо перечисляет все пути вправо/вниз на малой таблице."""
    rows, columns = len(weights), len(weights[0])
    blocked = set(blocked_cells)
    edges = {_normalize_edge(edge) for edge in blocked_edges}
    totals: list[int] = []

    def walk(cell: Cell, total: int) -> None:
        r, c = cell
        if cell in blocked:
            return
        total += weights[r][c]
        if cell == (rows - 1, columns - 1):
            totals.append(total)
            return
        for nxt in ((r, c + 1), (r + 1, c)):
            nr, nc = nxt
            if nr < rows and nc < columns and _normalize_edge((cell, nxt)) not in edges:
                walk(nxt, total)

    if rows and columns and (0, 0) not in blocked:
        walk((0, 0), 0)
    expected = RobotPathResult(
        min(totals) if totals else None,
        max(totals) if totals else None,
        len(totals),
    )
    return result == expected


def solve_task18_robot_grid(
    weights: Sequence[Sequence[int]],
    blocked_cells: set[Cell] | frozenset[Cell] = frozenset(),
    blocked_edges: set[Edge] | frozenset[Edge] = frozenset(),
) -> Solution:
    """Решает параметризованный подтип №18 по явной таблице весов и запретов."""
    result = robot_grid_dp(weights, blocked_cells, blocked_edges)
    if not verify_robot_paths_bruteforce(weights, blocked_cells, blocked_edges, result):
        raise RuntimeError("Независимая проверка путей робота не пройдена")
    code = (
        f"weights = {tuple(tuple(row) for row in weights)!r}\n"
        f"blocked_cells = {set(blocked_cells)!r}\n"
        f"blocked_edges = {set(blocked_edges)!r}\n"
        "rows, cols = len(weights), len(weights[0])\n"
        "dp_min = [[None] * cols for _ in range(rows)]\n"
        "dp_max = [[None] * cols for _ in range(rows)]\n"
        "if (0, 0) not in blocked_cells and (rows-1, cols-1) not in blocked_cells:\n"
        "    dp_min[0][0] = dp_max[0][0] = weights[0][0]\n"
        "for r in range(rows):\n"
        "    for c in range(cols):\n"
        "        if (r, c) == (0, 0) or (r, c) in blocked_cells: continue\n"
        "        candidates = []\n"
        "        for pr, pc in ((r-1,c),(r,c-1)):\n"
        "            if pr < 0 or pc < 0 or dp_min[pr][pc] is None: continue\n"
        "            if tuple(sorted(((pr,pc),(r,c)))) in {tuple(sorted(e)) for e in blocked_edges}: continue\n"
        "            candidates.append((dp_min[pr][pc], dp_max[pr][pc]))\n"
        "        if candidates:\n"
        "            dp_min[r][c] = min(x[0] for x in candidates) + weights[r][c]\n"
        "            dp_max[r][c] = max(x[1] for x in candidates) + weights[r][c]\n"
        "print(dp_min[-1][-1], dp_max[-1][-1])"
    )
    status = "solved" if result.path_count else "unsupported"
    return Solution(
        18, "robot_grid", "min_max_path_sum", status,
        result.maximum if result.path_count else None,
        {"minimum": result.minimum, "maximum": result.maximum,
         "path_count": result.path_count, "blocked_cells": sorted(blocked_cells),
         "blocked_edges": sorted(blocked_edges)},
        [f"Допустимых путей: {result.path_count}.",
         f"Минимальная сумма: {result.minimum}; максимальная сумма: {result.maximum}."],
        ["DP[r][c] = weight[r][c] + min/max допустимых предшественников.",
         "Переходы только вправо и вниз."],
        code,
        ["Проверены запреты клеток и внутренних переходов.",
         "Результат сверяется независимым перебором всех путей."],
        ["Таблица весов и запреты должны быть извлечены из файла/условия."],
        confidence=90 if result.path_count else 0,
        why_algorithm="Динамическое программирование с независимым перебором на малых таблицах.",
    )
