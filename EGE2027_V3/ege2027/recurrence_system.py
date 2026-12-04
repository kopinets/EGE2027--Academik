"""Графовый движок систем рекуррентных функций.

Формулы задаются доверенными Python-callback из конфигурации решателя.
Все зависимости должны ссылаться на меньший аргумент; это позволяет выполнять
систему итеративно без глубокой рекурсии.
"""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from math import floor
from typing import Callable, Mapping, Sequence

Scalar = int | Fraction
Resolver = Callable[[str, int], Scalar]
Recurrence = Callable[[int, Resolver], Scalar]


@dataclass(frozen=True)
class BaseCase:
    """Базовое условие функции на целочисленном интервале."""

    first: int
    last: int
    value: Scalar

    def contains(self, n: int) -> bool:
        return self.first <= n <= self.last


@dataclass(frozen=True)
class RecurrenceFunction:
    """Определение функции графа рекуррентной системы."""

    name: str
    bases: tuple[BaseCase, ...]
    recurrence: Recurrence
    dependencies: tuple[tuple[str, int], ...]
    analytic: Callable[[int], Scalar] | None = None

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("Имя функции не может быть пустым")
        if not self.bases:
            raise ValueError(f"{self.name}: требуется хотя бы одно базовое условие")
        if any(case.first < 0 or case.last < case.first for case in self.bases):
            raise ValueError(f"{self.name}: некорректный диапазон базы")
        ordered = sorted(self.bases, key=lambda case: case.first)
        if any(left.last >= right.first for left, right in zip(ordered, ordered[1:])):
            raise ValueError(f"{self.name}: базовые интервалы пересекаются")
        if any(offset < 1 for _, offset in self.dependencies):
            raise ValueError("Все зависимости должны иметь строго меньший аргумент")


@dataclass(frozen=True)
class RecurrenceResult:
    """Набор запрошенных значений системы."""

    values: Mapping[tuple[str, int], Scalar]
    strategy: str
    retained_cells: int


class RecurrenceSystem:
    """Вычисляет граф функций в порядке возрастания аргумента."""

    def __init__(self, functions: Sequence[RecurrenceFunction]) -> None:
        self.functions = tuple(functions)
        self.by_name = {function.name: function for function in self.functions}
        if len(self.by_name) != len(self.functions):
            raise ValueError("Имена функций должны быть уникальны")
        for function in self.functions:
            for dependency, _ in function.dependencies:
                if dependency not in self.by_name:
                    raise ValueError(f"{function.name}: неизвестная функция {dependency}")

    @staticmethod
    def floor_value(value: Scalar) -> int:
        """Возвращает математический пол, в том числе для отрицательной дроби."""
        return floor(value)

    def _base_value(self, function: RecurrenceFunction, n: int) -> Scalar | None:
        for case in function.bases:
            if case.contains(n):
                return case.value
        return None

    def compute(
        self,
        targets: Sequence[tuple[str, int]],
        strategy: str = "window",
    ) -> RecurrenceResult:
        """Вычисляет все запрошенные значения стратегией full или window."""
        if strategy not in ("full", "window", "analytic"):
            raise ValueError("Стратегия должна быть full, window или analytic")
        if not targets:
            raise ValueError("Нужно запросить хотя бы одно значение")
        requested = set(targets)
        if any(name not in self.by_name or n < 0 for name, n in requested):
            raise ValueError("Неизвестная функция или отрицательный аргумент")
        max_n = max(n for _, n in requested)
        min_n = min(case.first for fn in self.functions for case in fn.bases)
        stores: dict[str, dict[int, Scalar]] = {fn.name: {} for fn in self.functions}
        max_backstep = {
            fn.name: max(
                (offset for consumer in self.functions
                 for dep_name, offset in consumer.dependencies if dep_name == fn.name),
                default=1,
            )
            for fn in self.functions
        }

        def resolve(name: str, n: int) -> Scalar:
            if n >= current_n:
                raise ValueError(
                    f"Немонотонная зависимость {name}({n}) при вычислении аргумента {current_n}"
                )
            try:
                return stores[name][n]
            except KeyError as exc:
                raise ValueError(f"Значение {name}({n}) не сохранено или не вычислено") from exc

        current_n = min_n
        for current_n in range(min_n, max_n + 1):
            for function in self.functions:
                base = self._base_value(function, current_n)
                if base is not None:
                    value = base
                elif strategy == "analytic" and function.analytic is not None:
                    value = function.analytic(current_n)
                else:
                    value = function.recurrence(current_n, resolve)
                stores[function.name][current_n] = value

            if strategy == "window":
                for function in self.functions:
                    keep_from = current_n - max_backstep[function.name]
                    for old_n in tuple(stores[function.name]):
                        if old_n < keep_from and (function.name, old_n) not in requested:
                            del stores[function.name][old_n]

        result_values: dict[tuple[str, int], Scalar] = {}
        for key in requested:
            name, n = key
            if n not in stores[name]:
                raise ValueError(f"Запрошенное значение {name}({n}) не сохранено")
            result_values[key] = stores[name][n]
        return RecurrenceResult(
            result_values, strategy, sum(len(values) for values in stores.values())
        )

    def cross_check(
        self,
        targets: Sequence[tuple[str, int]],
    ) -> dict[str, RecurrenceResult]:
        """Сверяет полную таблицу, скользящее окно и аналитические формулы."""
        results = {
            "full": self.compute(targets, "full"),
            "window": self.compute(targets, "window"),
        }
        analytic_ready = all(
            function.analytic is not None
            or all(self._base_value(function, n) is not None for n in range(
                min(case.first for case in function.bases),
                max(n for _, n in targets) + 1
            ))
            for function in self.functions
        )
        if analytic_ready:
            results["analytic"] = self.compute(targets, "analytic")
        reference = results["full"].values
        if any(result.values != reference for result in results.values()):
            raise ArithmeticError("Стратегии вычисления рекуррентной системы расходятся")
        return results
