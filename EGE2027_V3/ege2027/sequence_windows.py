"""Потоковый вычислитель окон числовой последовательности для helper-подтипов №17."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator, Sequence

from .model import Solution


@dataclass(frozen=True)
class WindowCondition:
    """Условие на сумму окна фиксированной длины."""

    size: int
    divisor: int
    remainder: int = 0

    def __post_init__(self) -> None:
        if self.size not in (2, 3):
            raise ValueError("Поддерживаются пары и тройки")
        if self.divisor < 1 or not 0 <= self.remainder < self.divisor:
            raise ValueError("Некорректное условие делимости")


@dataclass(frozen=True)
class WindowStats:
    """Статистика подходящих соседних окон."""

    count: int
    maximum_sum: int | None
    minimum_sum: int | None


def iter_integers(path: str | Path, encoding: str = "utf-8-sig") -> Iterator[int]:
    """Потоково читает целые числа, разделённые пробельными символами."""
    with open(path, "r", encoding=encoding) as stream:
        for line_number, line in enumerate(stream, 1):
            for token in line.split():
                try:
                    yield int(token)
                except ValueError as exc:
                    raise ValueError(
                        f"Строка {line_number}: ожидалось целое число, получено {token!r}"
                    ) from exc


def analyze_windows(values: Iterable[int], condition: WindowCondition) -> WindowStats:
    """Однопроходно анализирует соседние пары/тройки с O(window_size) памяти."""
    window: deque[int] = deque(maxlen=condition.size)
    count = 0
    maximum: int | None = None
    minimum: int | None = None
    for value in values:
        if not isinstance(value, int):
            raise TypeError("Последовательность должна содержать только целые числа")
        window.append(value)
        if len(window) != condition.size:
            continue
        total = sum(window)
        if total % condition.divisor != condition.remainder:
            continue
        count += 1
        maximum = total if maximum is None else max(maximum, total)
        minimum = total if minimum is None else min(minimum, total)
    return WindowStats(count, maximum, minimum)


def verify_windows_bruteforce(values: Sequence[int], condition: WindowCondition) -> WindowStats:
    """Независимо проверяет результат прямым срезовым перебором малой последовательности."""
    totals = [
        sum(values[index:index + condition.size])
        for index in range(len(values) - condition.size + 1)
        if sum(values[index:index + condition.size]) % condition.divisor == condition.remainder
    ]
    return WindowStats(len(totals), max(totals) if totals else None, min(totals) if totals else None)


def solve_task17_sequence_file(
    path: str | Path,
    condition: WindowCondition,
    encoding: str = "utf-8-sig",
) -> Solution:
    """Решает параметризованный файловый подтип №17 с условием на сумму соседнего окна."""
    stats = analyze_windows(iter_integers(path, encoding), condition)
    code = (
        f"path = {str(path)!r}\n"
        f"size = {condition.size}\n"
        f"divisor = {condition.divisor}\n"
        f"remainder = {condition.remainder}\n"
        "from collections import deque\n"
        "window = deque(maxlen=size)\n"
        "count = 0\n"
        "maximum = minimum = None\n"
        "with open(path, encoding='utf-8-sig') as source:\n"
        "    for line in source:\n"
        "        for token in line.split():\n"
        "            window.append(int(token))\n"
        "            if len(window) == size:\n"
        "                total = sum(window)\n"
        "                if total % divisor == remainder:\n"
        "                    count += 1\n"
        "                    maximum = total if maximum is None else max(maximum, total)\n"
        "                    minimum = total if minimum is None else min(minimum, total)\n"
        "print(count, maximum, minimum)"
    )
    return Solution(
        17, "sequence_file", "adjacent_window_sum_filter", "solved",
        stats.count,
        {"window_size": condition.size, "divisor": condition.divisor,
         "remainder": condition.remainder, "maximum_sum": stats.maximum_sum,
         "minimum_sum": stats.minimum_sum},
        [f"Потоково обработаны соседние окна длины {condition.size}.",
         f"Подходящих окон: {stats.count}.",
         f"Максимальная сумма: {stats.maximum_sum}; минимальная сумма: {stats.minimum_sum}."],
        ["sum(window) % divisor = remainder", "O(N) времени, O(window_size) памяти"],
        code,
        ["Файл читается последовательно; вся последовательность не загружается в память."],
        ["Размер окна и условие делимости должны быть извлечены из текста задания.",
         "Это параметризованный helper, не универсальный решатель №17."],
        confidence=85,
        why_algorithm="Скользящее окно позволяет обрабатывать соседние пары/тройки в один проход.",
    )
