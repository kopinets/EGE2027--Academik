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


def chain_product_ratio(
    numerator_index: int,
    denominator_index: int,
    step: int,
    multiplier: Callable[[int], Scalar],
) -> Scalar:
    """Точно сокращает F(a)/F(b) для F(n)=m(n)*F(n-step), без больших F."""
    if step < 1:
        raise ValueError("Шаг цепочки должен быть положительным")
    if numerator_index < denominator_index:
        raise ValueError("Числитель должен иметь индекс не меньше знаменателя")
    if (numerator_index - denominator_index) % step:
        raise ValueError("Индексы должны принадлежать одному классу вычетов")
    result: Scalar = 1
    for index in range(numerator_index, denominator_index, -step):
        factor = multiplier(index)
        if isinstance(factor, bool) or not isinstance(factor, (int, Fraction)):
            raise TypeError("Множитель цепочки должен быть int или Fraction")
        result *= factor
    return result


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
    """Определение функции графа; bases может быть пустым для зависимых функций."""

    name: str
    bases: tuple[BaseCase, ...]
    recurrence: Recurrence
    dependencies: tuple[tuple[str, int], ...]
    start_n: int = 0
    analytic: Callable[[int], Scalar] | None = None

    def __post_init__(self) -> None:
        if not self.name:
            raise ValueError("Имя функции не может быть пустым")
        if self.start_n < 0:
            raise ValueError("Начальный аргумент не может быть отрицательным")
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




def topological_order(functions: Sequence[RecurrenceFunction]) -> tuple[RecurrenceFunction, ...]:
    """Стабильный порядок графа функций: поставщик вычисляется раньше потребителя."""
    ordered=tuple(functions)
    by_name={fn.name:fn for fn in ordered}
    if len(by_name)!=len(ordered): raise ValueError("Имена функций должны быть уникальны")
    index={fn.name:i for i,fn in enumerate(ordered)}
    consumers={fn.name:set() for fn in ordered}
    indegree={fn.name:0 for fn in ordered}
    for fn in ordered:
        for dependency,_ in fn.dependencies:
            if dependency not in by_name:
                raise ValueError(f"{fn.name}: неизвестная функция {dependency}")
            if dependency==fn.name or fn.name in consumers[dependency]: continue
            consumers[dependency].add(fn.name)
            indegree[fn.name]+=1
    ready=sorted((index[name],name) for name,degree in indegree.items() if degree==0)
    result=[]
    while ready:
        _,name=ready.pop(0)
        result.append(by_name[name])
        for consumer in sorted(consumers[name],key=index.__getitem__):
            indegree[consumer]-=1
            if indegree[consumer]==0:
                ready.append((index[consumer],consumer))
                ready.sort()
    if len(result)!=len(ordered):
        raise ValueError("Межфункциональные зависимости образуют цикл")
    return tuple(result)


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
        self.topological_functions = topological_order(self.functions)
        self.topological_names = tuple(fn.name for fn in self.topological_functions)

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
        """Вычисляет запрошенные значения стратегией full, window или analytic."""
        if strategy not in ("full", "window", "analytic"):
            raise ValueError("Стратегия должна быть full, window или analytic")
        if not targets:
            raise ValueError("Нужно запросить хотя бы одно значение")
        requested = set(targets)
        if any(name not in self.by_name or n < 0 for name, n in requested):
            raise ValueError("Неизвестная функция или отрицательный аргумент")
        max_n = max(n for _, n in requested)
        min_n = min(
            [function.start_n for function in self.functions]
            + [case.first for fn in self.functions for case in fn.bases],
            default=0,
        )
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
            for function in self.topological_functions:
                if current_n < function.start_n:
                    continue
                base = self._base_value(function, current_n)
                if base is not None:
                    value = base
                elif strategy == "analytic" and function.analytic is not None:
                    value = function.analytic(current_n)
                else:
                    value = function.recurrence(current_n, resolve)
                stores[function.name][current_n] = value

            if strategy == "window":
                for function in self.topological_functions:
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
        """Сверяет полную таблицу, скользящее окно и полные аналитические callbacks."""
        results = {
            "full": self.compute(targets, "full"),
            "window": self.compute(targets, "window"),
        }
        if all(function.analytic is not None for function in self.functions):
            results["analytic"] = self.compute(targets, "analytic")
        reference = results["full"].values
        if any(result.values != reference for result in results.values()):
            raise ArithmeticError("Стратегии вычисления рекуррентной системы расходятся")
        return results
