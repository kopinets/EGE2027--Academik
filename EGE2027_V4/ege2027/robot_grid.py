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
    start: Cell = (0, 0),
    end: Cell | None = None,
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

    finish = end if end is not None else (rows - 1, columns - 1)
    sr, sc = start
    er, ec = finish
    if not (0 <= sr < rows and 0 <= sc < columns
            and 0 <= er < rows and 0 <= ec < columns):
        raise ValueError("Начало или конец вне таблицы")
    if sr > er or sc > ec:
        raise ValueError("При ходах вправо/вниз конец должен быть не выше и не левее старта")

    minimum: list[list[int | None]] = [[None] * columns for _ in range(rows)]
    maximum: list[list[int | None]] = [[None] * columns for _ in range(rows)]
    counts = [[0] * columns for _ in range(rows)]
    if start in blocked_cells or finish in blocked_cells:
        return RobotPathResult(None, None, 0)

    minimum[sr][sc] = maximum[sr][sc] = weights[sr][sc]
    counts[sr][sc] = 1
    for r in range(sr, er + 1):
        for c in range(sc, ec + 1):
            if (r, c) == start or (r, c) in blocked_cells:
                continue
            candidates: list[tuple[int, int, int]] = []
            for previous in ((r - 1, c), (r, c - 1)):
                pr, pc = previous
                if pr < sr or pc < sc or minimum[pr][pc] is None:
                    continue
                if _normalize_edge((previous, (r, c))) in normalized_edges:
                    continue
                candidates.append((minimum[pr][pc], maximum[pr][pc], counts[pr][pc]))  # type: ignore[arg-type]
            if not candidates:
                continue
            minimum[r][c] = min(item[0] for item in candidates) + weights[r][c]
            maximum[r][c] = max(item[1] for item in candidates) + weights[r][c]
            counts[r][c] = sum(item[2] for item in candidates)

    return RobotPathResult(minimum[er][ec], maximum[er][ec], counts[er][ec])


def verify_robot_paths_bruteforce(
    weights: Sequence[Sequence[int]],
    blocked_cells: set[Cell] | frozenset[Cell],
    blocked_edges: set[Edge] | frozenset[Edge],
    result: RobotPathResult,
    start: Cell = (0, 0),
    end: Cell | None = None,
) -> bool:
    """Независимо перечисляет все пути вправо/вниз на малой таблице."""
    rows, columns = len(weights), len(weights[0])
    finish = end if end is not None else (rows - 1, columns - 1)
    sr, sc = start
    er, ec = finish
    blocked = set(blocked_cells)
    edges = {_normalize_edge(edge) for edge in blocked_edges}
    totals: list[int] = []

    def walk(cell: Cell, total: int) -> None:
        r, c = cell
        if cell in blocked:
            return
        total += weights[r][c]
        if cell == finish:
            totals.append(total)
            return
        for nxt in ((r, c + 1), (r + 1, c)):
            nr, nc = nxt
            if nr <= er and nc <= ec and _normalize_edge((cell, nxt)) not in edges:
                walk(nxt, total)

    if sr <= er and sc <= ec and start not in blocked:
        walk(start, 0)
    expected = RobotPathResult(
        min(totals) if totals else None,
        max(totals) if totals else None,
        len(totals),
    )
    return result == expected


def verify_robot_paths_reverse_dp(
    weights: Sequence[Sequence[int]],
    blocked_cells: set[Cell] | frozenset[Cell],
    blocked_edges: set[Edge] | frozenset[Edge],
    result: RobotPathResult,
    start: Cell,
    end: Cell | None = None,
) -> bool:
    """Независимо проверяет DP обратным проходом от финиша к старту."""
    rows, columns = len(weights), len(weights[0])
    finish = end if end is not None else (rows - 1, columns - 1)
    sr, sc = start
    er, ec = finish
    if start in blocked_cells or finish in blocked_cells:
        return result == RobotPathResult(None, None, 0)
    edges = {_normalize_edge(edge) for edge in blocked_edges}
    dp_min: list[list[int | None]] = [[None] * columns for _ in range(rows)]
    dp_max: list[list[int | None]] = [[None] * columns for _ in range(rows)]
    ways = [[0] * columns for _ in range(rows)]
    for r in range(er, sr - 1, -1):
        for c in range(ec, sc - 1, -1):
            cell = (r, c)
            if cell in blocked_cells:
                continue
            if cell == finish:
                dp_min[r][c] = dp_max[r][c] = weights[r][c]
                ways[r][c] = 1
                continue
            candidates = []
            for nxt in ((r, c + 1), (r + 1, c)):
                nr, nc = nxt
                if nr > er or nc > ec or dp_min[nr][nc] is None:
                    continue
                if _normalize_edge((cell, nxt)) in edges:
                    continue
                candidates.append((dp_min[nr][nc], dp_max[nr][nc], ways[nr][nc]))
            if candidates:
                dp_min[r][c] = weights[r][c] + min(item[0] for item in candidates)
                dp_max[r][c] = weights[r][c] + max(item[1] for item in candidates)
                ways[r][c] = sum(item[2] for item in candidates)
    expected = RobotPathResult(dp_min[sr][sc], dp_max[sr][sc], ways[sr][sc])
    return result == expected



@dataclass(frozen=True)
class RobotTerminalPathResult:
    """Global extrema over all paths from one start to any terminal corner."""

    minimum: int | None
    maximum: int | None
    path_count: int
    terminal_cells: tuple[tuple[Cell, int, int, int], ...]


def robot_grid_dp_to_terminal_corners(
    weights: Sequence[Sequence[int]],
    blocked_edges: set[Edge] | frozenset[Edge],
    start: Cell,
) -> RobotTerminalPathResult:
    """Finds min/max sums from start to every reachable cell blocked right and down."""
    rows = len(weights)
    if rows == 0 or not weights[0]:
        raise ValueError("Таблица должна быть непустой")
    columns = len(weights[0])
    if rows != columns or any(len(row) != columns for row in weights):
        raise ValueError("Ожидалась квадратная таблица N×N")
    if any(isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 100
           for row in weights for value in row):
        raise ValueError("Монеты должны быть целыми числами от 1 до 100")

    sr, sc = start
    if not (0 <= sr < rows and 0 <= sc < columns):
        raise ValueError(f"Стартовая клетка {start!r} вне таблицы")

    edges = {_normalize_edge(edge) for edge in blocked_edges}
    for left, right in edges:
        if not (0 <= left[0] < rows and 0 <= left[1] < columns
                and 0 <= right[0] < rows and 0 <= right[1] < columns):
            raise ValueError("Запрещённый переход выходит за таблицу")
        if abs(left[0] - right[0]) + abs(left[1] - right[1]) != 1:
            raise ValueError("Запрещённый переход должен соединять соседние клетки")

    def right_closed(r: int, c: int) -> bool:
        return c == columns - 1 or _normalize_edge(((r, c), (r, c + 1))) in edges

    def down_closed(r: int, c: int) -> bool:
        return r == rows - 1 or _normalize_edge(((r, c), (r + 1, c))) in edges

    def terminal(r: int, c: int) -> bool:
        return right_closed(r, c) and down_closed(r, c)

    # Forward DP: all path sums from the selected start to each reachable cell.
    f_min: list[list[int | None]] = [[None] * columns for _ in range(rows)]
    f_max: list[list[int | None]] = [[None] * columns for _ in range(rows)]
    f_count = [[0] * columns for _ in range(rows)]
    f_min[sr][sc] = f_max[sr][sc] = weights[sr][sc]
    f_count[sr][sc] = 1

    for r in range(sr, rows):
        for c in range(sc, columns):
            if (r, c) == start:
                continue
            candidates: list[tuple[int, int, int]] = []
            for previous in ((r - 1, c), (r, c - 1)):
                pr, pc = previous
                if pr < sr or pc < sc or f_min[pr][pc] is None:
                    continue
                if _normalize_edge((previous, (r, c))) in edges:
                    continue
                candidates.append((
                    f_min[pr][pc],  # type: ignore[arg-type]
                    f_max[pr][pc],  # type: ignore[arg-type]
                    f_count[pr][pc],
                ))
            if candidates:
                f_min[r][c] = min(item[0] for item in candidates) + weights[r][c]
                f_max[r][c] = max(item[1] for item in candidates) + weights[r][c]
                f_count[r][c] = sum(item[2] for item in candidates)

    terminals = tuple(
        ((r, c), f_min[r][c], f_max[r][c], f_count[r][c])
        for r in range(sr, rows)
        for c in range(sc, columns)
        if terminal(r, c) and f_min[r][c] is not None
    )
    if not terminals:
        return RobotTerminalPathResult(None, None, 0, ())

    minimum = min(item[1] for item in terminals)
    maximum = max(item[2] for item in terminals)
    total_paths = sum(item[3] for item in terminals)

    # Independent reverse DP: seed every reachable terminal and move up/left.
    b_min: list[list[int | None]] = [[None] * columns for _ in range(rows)]
    b_max: list[list[int | None]] = [[None] * columns for _ in range(rows)]
    b_count = [[0] * columns for _ in range(rows)]
    for r in range(rows - 1, sr - 1, -1):
        for c in range(columns - 1, sc - 1, -1):
            if terminal(r, c):
                if f_count[r][c]:
                    b_min[r][c] = b_max[r][c] = weights[r][c]
                    b_count[r][c] = 1
                continue
            candidates: list[tuple[int, int, int]] = []
            for nxt in ((r, c + 1), (r + 1, c)):
                nr, nc = nxt
                if nr >= rows or nc >= columns or b_min[nr][nc] is None:
                    continue
                if _normalize_edge(((r, c), nxt)) in edges:
                    continue
                candidates.append((
                    b_min[nr][nc],  # type: ignore[arg-type]
                    b_max[nr][nc],  # type: ignore[arg-type]
                    b_count[nr][nc],
                ))
            if candidates:
                b_min[r][c] = weights[r][c] + min(item[0] for item in candidates)
                b_max[r][c] = weights[r][c] + max(item[1] for item in candidates)
                b_count[r][c] = sum(item[2] for item in candidates)

    reverse_result = (b_min[sr][sc], b_max[sr][sc], b_count[sr][sc])
    if reverse_result != (minimum, maximum, total_paths):
        raise RuntimeError(
            "Независимая обратная DP-проверка не совпала: "
            f"forward={(minimum, maximum, total_paths)}, reverse={reverse_result}"
        )
    return RobotTerminalPathResult(minimum, maximum, total_paths, terminals)


def solve_task18_robot_grid_to_terminal_corners(
    weights: Sequence[Sequence[int]],
    blocked_edges: set[Edge] | frozenset[Edge],
    start: Cell,
    wall_mode: str = "walls",
) -> Solution:
    """Solves the 2027 multi-terminal Robot variant from a specified start cell."""
    result = robot_grid_dp_to_terminal_corners(weights, blocked_edges, start)
    if not result.path_count or result.minimum is None or result.maximum is None:
        return Solution(
            18, "robot_grid", "single_start_to_terminal_corners", "needs_input",
            warnings=["Из стартовой клетки не достигается ни одна конечная угловая клетка."],
            parameters={
                "start": list(start),
                "blocked_edges_count": len(blocked_edges),
                "wall_mode": wall_mode,
            },
            missing=["Проверьте координаты стартовой клетки и стены на поле"],
            confidence=30,
        )

    answer = f"{result.maximum} {result.minimum}"
    weights_literal = repr(tuple(tuple(row) for row in weights))
    edges_literal = repr({_normalize_edge(edge) for edge in blocked_edges})
    sr, sc = start
    code = f'''WEIGHTS = {weights_literal}
BLOCKED_EDGES = {edges_literal}
START = {(sr, sc)}
N = len(WEIGHTS)

def edge_blocked(a, b):
    return tuple(sorted((a, b))) in BLOCKED_EDGES

def is_terminal(r, c):
    right = c == N - 1 or edge_blocked((r, c), (r, c + 1))
    down = r == N - 1 or edge_blocked((r, c), (r + 1, c))
    return right and down

dp_min = [[None] * N for _ in range(N)]
dp_max = [[None] * N for _ in range(N)]
sr, sc = START
dp_min[sr][sc] = dp_max[sr][sc] = WEIGHTS[sr][sc]
for r in range(sr, N):
    for c in range(sc, N):
        if (r, c) == START:
            continue
        candidates = []
        for pr, pc in ((r - 1, c), (r, c - 1)):
            if pr < sr or pc < sc or dp_min[pr][pc] is None:
                continue
            if edge_blocked((pr, pc), (r, c)):
                continue
            candidates.append((dp_min[pr][pc], dp_max[pr][pc]))
        if candidates:
            dp_min[r][c] = min(item[0] for item in candidates) + WEIGHTS[r][c]
            dp_max[r][c] = max(item[1] for item in candidates) + WEIGHTS[r][c]
terminals = [
    (r, c) for r in range(sr, N) for c in range(sc, N)
    if is_terminal(r, c) and dp_min[r][c] is not None
]
print(max(dp_max[r][c] for r, c in terminals),
      min(dp_min[r][c] for r, c in terminals))'''
    from .core import verify_code
    code_ok, code_detail = verify_code(code, answer)
    terminal_details = [
        {
            "cell_1_based": [cell[0] + 1, cell[1] + 1],
            "minimum": path_min,
            "maximum": path_max,
            "path_count": count,
        }
        for cell, path_min, path_max, count in result.terminal_cells
    ]
    return Solution(
        18,
        "robot_grid",
        "single_start_to_terminal_corners",
        "solved" if code_ok else "error",
        answer if code_ok else None,
        parameters={
            "grid_size": len(weights),
            "start_0_based": list(start),
            "start_1_based": [start[0] + 1, start[1] + 1],
            "start_coin": weights[start[0]][start[1]],
            "wall_mode": wall_mode,
            "blocked_edges_count": len(blocked_edges),
            "terminal_cells": terminal_details,
            "terminal_cell_count": len(terminal_details),
            "total_paths_to_terminals": result.path_count,
            "maximum": result.maximum,
            "minimum": result.minimum,
        },
        steps=[
            f"Загружена таблица {len(weights)}×{len(weights)} и {len(blocked_edges)} внутренних стен.",
            f"Начальная клетка с монетой {weights[start[0]][start[1]]}: строка {start[0] + 1}, столбец {start[1] + 1}.",
            "Построены минимальные и максимальные суммы DP от стартовой клетки по ходам вправо и вниз.",
            "Конечными считаются клетки, у которых справа и снизу стена или граница поля.",
            f"Из старта достижимы конечные клетки: {len(terminal_details)}; допустимых маршрутов: {result.path_count}.",
            f"Максимальная итоговая сумма: {result.maximum}; минимальная: {result.minimum}.",
        ],
        formulas=[
            "DPmin[r][c] = coin[r][c] + min(DPmin[допустимых предшественников])",
            "DPmax[r][c] = coin[r][c] + max(DPmax[допустимых предшественников])",
            "Конечная клетка: (стена справа или край) AND (стена снизу или край)",
        ],
        code=code,
        code_explanations=[
            "Извлекаем стену как запрещённое ребро между соседними клетками.",
            "Заполняем DP только от клетки с монетой 43, не переходя сквозь стены.",
            "Среди всех достижимых конечных клеток выбираем глобальные максимум и минимум.",
        ],
        checks=[
            f"Прямая DP: {result.path_count} путей к {len(terminal_details)} конечным клеткам.",
            "Независимая обратная DP совпала по минимуму, максимуму и количеству путей.",
            f"Codegen-exec: {code_detail}",
        ],
        warnings=[] if code_ok else ["Сгенерированный код не воспроизвёл вычисление."],
        confidence=98 if code_ok else 0,
        why_algorithm="Двухпроходная DP (вперёд и назад) по монотонному DAG; каждый переход проверяется по стенам.",
        code_verified=code_ok,
    )


def solve_task18_robot_grid_five_launches(
    weights: Sequence[Sequence[int]],
    starts: Sequence[Cell],
    blocked_cells: set[Cell] | frozenset[Cell] = frozenset(),
    blocked_edges: set[Edge] | frozenset[Edge] = frozenset(),
    launches: int = 5,
) -> Solution:
    """Выбирает пять различных стартов и оптимизирует сумму пяти запусков."""
    if isinstance(launches, bool) or not isinstance(launches, int) or launches < 1:
        raise ValueError("Число запусков должно быть положительным целым")
    unique_starts = tuple(dict.fromkeys(tuple(cell) for cell in starts))
    if len(unique_starts) < launches:
        return Solution(
            18, "robot_grid", "five_distinct_starts_to_bottom_right", "needs_input",
            missing=[f"Требуется не менее {launches} разных стартовых клеток; найдено {len(unique_starts)}."],
            confidence=20,
        )

    runs: list[tuple[Cell, int, int, int]] = []
    for start in unique_starts:
        current = robot_grid_dp(weights, blocked_cells, blocked_edges, start=start)
        if not verify_robot_paths_reverse_dp(
            weights, blocked_cells, blocked_edges, current, start=start
        ):
            raise RuntimeError(f"Обратная DP-проверка не пройдена для старта {start}")
        if current.path_count and current.minimum is not None and current.maximum is not None:
            runs.append((start, current.minimum, current.maximum, current.path_count))

    if len(runs) < launches:
        return Solution(
            18, "robot_grid", "five_distinct_starts_to_bottom_right", "needs_input",
            parameters={"candidate_starts": [list(x) for x in unique_starts], "reachable_starts": len(runs)},
            warnings=["Не все допустимые стартовые клетки имеют путь к правой нижней клетке."],
            missing=[f"Нужно {launches} достижимых стартов; доступно {len(runs)}."],
            confidence=30,
        )

    best_max = sorted(runs, key=lambda item: item[2], reverse=True)[:launches]
    best_min = sorted(runs, key=lambda item: item[1])[:launches]
    maximum_total = sum(item[2] for item in best_max)
    minimum_total = sum(item[1] for item in best_min)
    answer = f"{maximum_total} {minimum_total}"

    weights_literal = repr(tuple(tuple(row) for row in weights))
    starts_literal = repr(tuple(start for start, _, _, _ in runs))
    cells_literal = repr(set(blocked_cells))
    edges_literal = repr({_normalize_edge(edge) for edge in blocked_edges})
    code = f'''WEIGHTS = {weights_literal}
STARTS = {starts_literal}
BLOCKED_CELLS = {cells_literal}
BLOCKED_EDGES = {edges_literal}
N = len(WEIGHTS)

def run_from(sr, sc):
    if (sr, sc) in BLOCKED_CELLS or (N - 1, N - 1) in BLOCKED_CELLS:
        return None
    dp_min = [[None] * N for _ in range(N)]
    dp_max = [[None] * N for _ in range(N)]
    dp_min[sr][sc] = dp_max[sr][sc] = WEIGHTS[sr][sc]
    for r in range(sr, N):
        for c in range(sc, N):
            if (r, c) == (sr, sc) or (r, c) in BLOCKED_CELLS:
                continue
            candidates = []
            for pr, pc in ((r - 1, c), (r, c - 1)):
                if pr < sr or pc < sc or dp_min[pr][pc] is None:
                    continue
                if tuple(sorted(((pr, pc), (r, c)))) in BLOCKED_EDGES:
                    continue
                candidates.append((dp_min[pr][pc], dp_max[pr][pc]))
            if candidates:
                dp_min[r][c] = min(x[0] for x in candidates) + WEIGHTS[r][c]
                dp_max[r][c] = max(x[1] for x in candidates) + WEIGHTS[r][c]
    if dp_min[N - 1][N - 1] is None:
        return None
    return dp_min[N - 1][N - 1], dp_max[N - 1][N - 1]

results = []
for start in STARTS:
    item = run_from(*start)
    if item is not None:
        results.append(item)
max_total = sum(sorted((item[1] for item in results), reverse=True)[:5])
min_total = sum(sorted(item[0] for item in results)[:5])
print(max_total, min_total)'''
    code = code.replace("[:5]", f"[:{launches}]")
    from .core import verify_code
    code_ok, code_detail = verify_code(code, answer)
    checks = [
        f"Стартовых кандидатов: {len(unique_starts)}; достижимых: {len(runs)}.",
        "Для каждого старта выполнена обратная DP-сверка минимума, максимума и числа путей.",
        f"Максимум и минимум выбраны по {launches} различным стартовым клеткам.",
        f"Codegen-exec: {'PASS' if code_ok else 'FAIL: ' + code_detail}.",
    ]
    return Solution(
        18, "robot_grid", "five_distinct_starts_to_bottom_right",
        "solved" if code_ok else "error", answer if code_ok else None,
        {
            "launches": launches,
            "starts": [list(item[0]) for item in runs],
            "per_start": [
                {"start": list(start), "minimum": minimum, "maximum": maximum,
                 "path_count": count}
                for start, minimum, maximum, count in runs
            ],
            "max_selected": [{"start": list(item[0]), "maximum": item[2]} for item in best_max],
            "min_selected": [{"start": list(item[0]), "minimum": item[1]} for item in best_min],
            "maximum_total": maximum_total,
            "minimum_total": minimum_total,
            "blocked_edges_count": len(edges_literal),
        },
        [
            f"Построены оптимальные маршруты для {len(runs)} достижимых стартовых клеток.",
            f"Пять наибольших индивидуальных максимумов дают {maximum_total}.",
            f"Пять наименьших индивидуальных минимумов дают {minimum_total}.",
        ],
        [
            "Каждый запуск начинается в уникальной клетке, ограниченной стенами сверху и слева.",
            "Монеты начальной и конечной клеток учитываются.",
            "Ходы разрешены только вправо и вниз; внутренние стены запрещают переход.",
        ],
        code,
        ["Сгенерированный код независимо выполняет DP для каждого старта и выбирает пять экстремальных значений."],
        checks,
        warnings=[] if code_ok else [code_detail],
        confidence=100 if code_ok else 0,
        why_algorithm="DP min/max на каждом старте, обратная DP-проверка и выбор пяти различных стартов.",
        code_verified=code_ok,
    )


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
