"""Точная геометрия на целочисленной решётке и рациональных координатах."""
from __future__ import annotations

from fractions import Fraction
from math import gcd
from typing import Sequence

LatticePoint = tuple[int, int]


def _ring(vertices: Sequence[LatticePoint]) -> tuple[LatticePoint, ...]:
    raw = tuple(tuple(point) for point in vertices)
    if any(len(point) != 2 or any(type(value) is not int for value in point) for point in raw):
        raise TypeError("Координаты решётки должны быть целыми парами")
    points = tuple((point[0], point[1]) for point in raw)
    if len(points) > 1 and points[0] == points[-1]:
        points = points[:-1]
    if len(points) < 3 or len(set(points)) < 3:
        raise ValueError("Многоугольник должен содержать не менее трёх различных вершин")
    return points


def signed_area_twice(vertices: Sequence[LatticePoint]) -> int:
    """Удвоенная знаковая площадь по формуле Гаусса (shoelace)."""
    points = _ring(vertices)
    return sum(
        points[i][0] * points[(i + 1) % len(points)][1]
        - points[(i + 1) % len(points)][0] * points[i][1]
        for i in range(len(points))
    )


def boundary_lattice_points(vertices: Sequence[LatticePoint]) -> int:
    """Число граничных решёточных точек; рёбра учитываются без двойного счёта."""
    points = _ring(vertices)
    return sum(
        gcd(abs(points[(i + 1) % len(points)][0] - points[i][0]),
            abs(points[(i + 1) % len(points)][1] - points[i][1]))
        for i in range(len(points))
    )


def _orientation(a: LatticePoint, b: LatticePoint, c: LatticePoint) -> int:
    value = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return (value > 0) - (value < 0)


def _on_segment(a: LatticePoint, b: LatticePoint, p: LatticePoint) -> bool:
    return (
        _orientation(a, b, p) == 0
        and min(a[0], b[0]) <= p[0] <= max(a[0], b[0])
        and min(a[1], b[1]) <= p[1] <= max(a[1], b[1])
    )


def _segments_intersect(a: LatticePoint, b: LatticePoint,
                        c: LatticePoint, d: LatticePoint) -> bool:
    o1, o2 = _orientation(a, b, c), _orientation(a, b, d)
    o3, o4 = _orientation(c, d, a), _orientation(c, d, b)
    if o1 != o2 and o3 != o4:
        return True
    return (
        (o1 == 0 and _on_segment(a, b, c))
        or (o2 == 0 and _on_segment(a, b, d))
        or (o3 == 0 and _on_segment(c, d, a))
        or (o4 == 0 and _on_segment(c, d, b))
    )


def validate_simple_polygon(vertices: Sequence[LatticePoint]) -> tuple[LatticePoint, ...]:
    points = _ring(vertices)
    count = len(points)
    for i in range(count):
        a, b = points[i], points[(i + 1) % count]
        if a == b:
            raise ValueError("Нулевое ребро многоугольника запрещено")
        for j in range(i + 1, count):
            if j == (i + 1) % count or i == (j + 1) % count:
                continue
            c, d = points[j], points[(j + 1) % count]
            if _segments_intersect(a, b, c, d):
                raise ValueError("Самопересечение или касание несоседних рёбер")
    if signed_area_twice(points) == 0:
        raise ValueError("Площадь многоугольника равна нулю")
    return points


def interior_lattice_points(vertices: Sequence[LatticePoint]) -> int:
    """Число внутренних решёточных точек по теореме Пика."""
    points = validate_simple_polygon(vertices)
    area_twice = abs(signed_area_twice(points))
    boundary = boundary_lattice_points(points)
    numerator = area_twice - boundary + 2
    if numerator < 0 or numerator % 2:
        raise ValueError("Проверка теоремы Пика не дала целое неотрицательное число")
    return numerator // 2


def in_fraction_bounds(
    point: tuple[Fraction, Fraction],
    bounds: tuple[Fraction, Fraction, Fraction, Fraction],
) -> bool:
    """Проверяет включение (x,y) в прямоугольник xmin,ymin,xmax,ymax."""
    x, y = point
    xmin, ymin, xmax, ymax = bounds
    if xmin > xmax or ymin > ymax:
        raise ValueError("Границы прямоугольника заданы в обратном порядке")
    return xmin <= x <= xmax and ymin <= y <= ymax


def lattice_segment_boundary_points(a: LatticePoint, b: LatticePoint) -> int:
    """Количество решёточных точек на отрезке, включая оба конца."""
    if any(type(value) is not int for value in (*a, *b)):
        raise TypeError("Координаты отрезка должны быть целыми")
    return gcd(abs(b[0] - a[0]), abs(b[1] - a[1])) + 1
