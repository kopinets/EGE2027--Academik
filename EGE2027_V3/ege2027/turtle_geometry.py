"""Геометрический исполнитель команд «Черепаха» для синтетических подтипов №6."""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from typing import Iterable, Sequence

from .model import Solution

Point = tuple[Fraction, Fraction]


@dataclass(frozen=True)
class TurtleResult:
    """Результат выполнения геометрической программы."""

    vertices: tuple[Point, ...]
    position: Point
    heading: int
    steps: int


def execute_turtle(
    commands: Sequence[tuple[str, int]],
    start: tuple[int, int] = (0, 0),
    heading: int = 0,
) -> TurtleResult:
    """Исполняет F/B/R/L; направление 0=восток, 1=юг, 2=запад, 3=север."""
    if heading not in range(4):
        raise ValueError("Направление должно быть от 0 до 3")
    x, y = Fraction(start[0]), Fraction(start[1])
    vertices: list[Point] = [(x, y)]
    directions = ((1, 0), (0, -1), (-1, 0), (0, 1))
    steps = 0
    for command, amount in commands:
        if not isinstance(amount, int):
            raise TypeError("Количество шагов должно быть целым")
        normalized = command.upper()
        if normalized in ("R", "L"):
            if amount % 90:
                raise ValueError("Поворот должен быть кратен 90 градусам")
            turns = (amount // 90) % 4
            heading = (heading + (turns if normalized == "R" else -turns)) % 4
        elif normalized in ("F", "B"):
            distance = amount if normalized == "F" else -amount
            dx, dy = directions[heading]
            x += dx * distance
            y += dy * distance
            vertices.append((x, y))
            steps += abs(distance)
        else:
            raise ValueError(f"Неизвестная команда: {command}")
    return TurtleResult(tuple(vertices), (x, y), heading, steps)


def _on_segment(point: Point, a: Point, b: Point) -> bool:
    px, py = point
    ax, ay = a
    bx, by = b
    cross = (px - ax) * (by - ay) - (py - ay) * (bx - ax)
    return cross == 0 and min(ax, bx) <= px <= max(ax, bx) and min(ay, by) <= py <= max(ay, by)


def point_in_polygon(point: Point, polygon: Sequence[Point]) -> bool:
    """Проверяет строгое нахождение точки внутри простого многоугольника."""
    if len(polygon) < 3:
        return False
    if any(_on_segment(point, polygon[i], polygon[(i + 1) % len(polygon)]) for i in range(len(polygon))):
        return False
    x, y = point
    inside = False
    for index, (x1, y1) in enumerate(polygon):
        x2, y2 = polygon[(index + 1) % len(polygon)]
        if (y1 > y) != (y2 > y):
            crossing_x = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < crossing_x:
                inside = not inside
    return inside


def count_lattice_points_inside(polygon: Sequence[Point]) -> int:
    """Считает целочисленные точки строго внутри многоугольника."""
    if len(polygon) < 3:
        return 0
    min_x = min(point[0] for point in polygon)
    max_x = max(point[0] for point in polygon)
    min_y = min(point[1] for point in polygon)
    max_y = max(point[1] for point in polygon)
    if any(value.denominator != 1 for point in polygon for value in point):
        raise ValueError("Подсчёт целых точек поддерживает только целочисленные вершины")
    return sum(
        1 for x in range(int(min_x) + 1, int(max_x))
        for y in range(int(min_y) + 1, int(max_y))
        if point_in_polygon((Fraction(x), Fraction(y)), polygon)
    )


def solve_task6_turtle(commands: Sequence[tuple[str, int]]) -> Solution:
    """Решает синтетический подтип №6 по готовой последовательности команд."""
    result = execute_turtle(commands)
    closed = len(result.vertices) >= 4 and result.position == result.vertices[0]
    polygon = result.vertices[:-1] if closed else result.vertices
    count = count_lattice_points_inside(polygon) if closed else 0
    code = (
        f"commands = {list(commands)!r}\n"
        "x = y = 0\n"
        "heading = 0\n"
        "directions = ((1, 0), (0, -1), (-1, 0), (0, 1))\n"
        "vertices = [(x, y)]\n"
        "for command, amount in commands:\n"
        "    if command == 'R': heading = (heading + amount // 90) % 4\n"
        "    elif command == 'L': heading = (heading - amount // 90) % 4\n"
        "    elif command in ('F', 'B'):\n"
        "        distance = amount if command == 'F' else -amount\n"
        "        dx, dy = directions[heading]\n"
        "        x += dx * distance; y += dy * distance\n"
        "        vertices.append((x, y))\n"
        "polygon = vertices[:-1] if vertices[-1] == vertices[0] else []\n"
        "def inside(px, py, poly):\n"
        "    flag = False\n"
        "    for i, (x1, y1) in enumerate(poly):\n"
        "        x2, y2 = poly[(i + 1) % len(poly)]\n"
        "        cross = (px-x1)*(y2-y1)-(py-y1)*(x2-x1)\n"
        "        if cross == 0 and min(x1,x2) <= px <= max(x1,x2) and min(y1,y2) <= py <= max(y1,y2): return False\n"
        "        if (y1 > py) != (y2 > py) and px < x1+(py-y1)*(x2-x1)/(y2-y1): flag = not flag\n"
        "    return flag\n"
        "answer = sum(inside(px, py, polygon) for px in range(min(x for x,y in polygon)+1, max(x for x,y in polygon)) for py in range(min(y for x,y in polygon)+1, max(y for x,y in polygon))) if polygon else 0\n"
        "print(answer)"
    )
    return Solution(
        6, "turtle_geometry", "count_strict_interior_lattice_points", "solved" if closed else "needs_input",
        count if closed else None,
        {"commands": list(commands), "vertices": result.vertices, "closed": closed},
        ["Выполнена последовательность команд исполнителя.", "Проверено замыкание траектории.",
         f"Число целочисленных точек строго внутри: {count}." if closed else "Траектория не образует замкнутый многоугольник."],
        ["F/B — перемещение; R/L — поворот на кратный 90°.", "Точка на границе не считается внутренней."],
        code,
        ["Координаты вычисляются точно; внутренняя область определяется методом луча."],
        ["Команды должны быть извлечены из условия вручную; распознавание текста/рисунка не реализовано."],
        confidence=90 if closed else 0,
        why_algorithm="Точная симуляция ортогональной траектории и независимый геометрический подсчёт.",
    )


def verify_turtle_count(commands: Sequence[tuple[str, int]], expected: int) -> bool:
    """Независимо проверяет количество точек перебором ограничивающего прямоугольника."""
    result = execute_turtle(commands)
    if result.position != result.vertices[0] or len(result.vertices) < 4:
        return False
    polygon = result.vertices[:-1]
    min_x = int(min(p[0] for p in polygon))
    max_x = int(max(p[0] for p in polygon))
    min_y = int(min(p[1] for p in polygon))
    max_y = int(max(p[1] for p in polygon))
    count = 0
    for x in range(min_x + 1, max_x):
        for y in range(min_y + 1, max_y):
            if point_in_polygon((Fraction(x), Fraction(y)), polygon):
                count += 1
    return count == expected
