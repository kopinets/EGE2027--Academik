"""Стратегии точных рекуррентных вычислений без глубокой рекурсии."""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from typing import TypeAlias

ExactValue: TypeAlias = int | Fraction
Lookup: TypeAlias = Callable[[int], Fraction]
Transition: TypeAlias = Callable[[int, Lookup], ExactValue]
Factor: TypeAlias = Callable[[int], ExactValue]


def _as_fraction(value: ExactValue) -> Fraction:
    """Проверяет и нормализует целое/рациональное значение без float."""
    if isinstance(value, bool) or not isinstance(value, (int, Fraction)):
        raise TypeError("Рекуррентные значения должны быть int или Fraction; float запрещён")
    return Fraction(value)


@dataclass(frozen=True)
class StrategyComparison:
    """Итог перекрёстной проверки двух независимых способов вычисления."""

    target: int
    bottom_up: Fraction
    warmed_cache: Fraction

    @property
    def agrees(self) -> bool:
        """Показывает совпадение результатов стратегий."""
        return self.bottom_up == self.warmed_cache


def compute_bottom_up_window(
    initial: Mapping[int, ExactValue],
    target: int,
    transition: Transition,
    *,
    window_size: int,
) -> Fraction:
    """Вычисляет рекуррентность циклом, храня только заданное скользящее окно.

    Переход получает lookup(k), который разрешает читать только уже вычисленные
    значения. window_size обязан быть не меньше максимального лага формулы.
    """
    if not initial:
        raise ValueError("Для рекуррентности требуется хотя бы одно базовое значение")
    if window_size < 1:
        raise ValueError("Размер скользящего окна должен быть положительным")
    if any(not isinstance(index, int) or isinstance(index, bool) for index in initial):
        raise TypeError("Индексы базовых значений должны быть целыми")
    start = min(initial)
    if target < start:
        raise ValueError("Целевой аргумент меньше минимального базового аргумента")
    base = {index: _as_fraction(value) for index, value in initial.items()}
    if any(index > target for index in base):
        raise ValueError("Базовый аргумент выходит за целевой диапазон")
    values = dict(base)

    def lookup(argument: int) -> Fraction:
        if argument not in values:
            raise ValueError(
                f"F({argument}) отсутствует в базовых значениях и текущем окне; "
                "увеличьте окно или проверьте формулу"
            )
        return values[argument]

    for argument in range(start, target + 1):
        if argument in values:
            continue
        values[argument] = _as_fraction(transition(argument, lookup))
        cutoff = argument - window_size
        for old_argument in tuple(values):
            if old_argument < cutoff and old_argument not in base:
                del values[old_argument]

    return lookup(target)


def compute_lru_warmed(
    initial: Mapping[int, ExactValue],
    target: int,
    transition: Transition,
) -> Fraction:
    """Вычисляет рекуррентность с lru_cache и обязательным циклическим прогревом.

    Цикл прогревает значения от базового аргумента к целевому. Для обычной
    рекуррентности с обращениями только к меньшим аргументам это не создаёт
    глубокую цепочку рекурсивных вызовов: предыдущие значения уже лежат в кэше.
    """
    if not initial:
        raise ValueError("Для рекуррентности требуется хотя бы одно базовое значение")
    base = {index: _as_fraction(value) for index, value in initial.items()}
    start = min(base)
    if target < start:
        raise ValueError("Целевой аргумент меньше минимального базового аргумента")
    if any(index > target for index in base):
        raise ValueError("Базовый аргумент выходит за целевой диапазон")

    @lru_cache(maxsize=None)
    def evaluate(argument: int) -> Fraction:
        if argument in base:
            return base[argument]
        if argument < start or argument > target:
            raise ValueError(f"Рекурсия запросила F({argument}) вне вычисляемого диапазона")
        return _as_fraction(transition(argument, evaluate))

    for argument in range(start, target + 1):
        evaluate(argument)
    return evaluate(target)


def analytical_multiplicative_ratio(
    numerator_index: int,
    denominator_index: int,
    step: int,
    factor: Factor,
) -> Fraction:
    """Сокращает отношение F(a)/F(b) для F(n)=factor(n)*F(n-step).

    Отношение вычисляется произведением только тех множителей, которые
    остаются после сокращения общей части рекуррентных произведений.
    Аргументы обязаны принадлежать одному классу вычетов по модулю step.
    """
    if step <= 0:
        raise ValueError("Шаг рекуррентности должен быть положительным")
    if (numerator_index - denominator_index) % step:
        raise ValueError("Аргументы отношения принадлежат разным классам вычетов")
    if numerator_index == denominator_index:
        return Fraction(1)
    if numerator_index < denominator_index:
        denominator = analytical_multiplicative_ratio(
            denominator_index, numerator_index, step, factor
        )
        if denominator == 0:
            raise ZeroDivisionError("Нельзя обратить нулевое произведение")
        return Fraction(1, 1) / denominator

    result = Fraction(1)
    for argument in range(denominator_index + step, numerator_index + 1, step):
        multiplier = _as_fraction(factor(argument))
        if multiplier == 0:
            raise ZeroDivisionError(f"Нулевой множитель factor({argument})")
        result *= multiplier
    return result


def compare_recurrence_strategies(
    initial: Mapping[int, ExactValue],
    target: int,
    transition: Transition,
    *,
    window_size: int,
) -> StrategyComparison:
    """Сверяет оконную динамику и lru_cache; расхождение поднимает ArithmeticError."""
    window_value = compute_bottom_up_window(
        initial, target, transition, window_size=window_size
    )
    cached_value = compute_lru_warmed(initial, target, transition)
    comparison = StrategyComparison(target, window_value, cached_value)
    if not comparison.agrees:
        raise ArithmeticError(
            "Стратегии рекуррентного вычисления разошлись: "
            f"F({target}) window={window_value}, lru_cache={cached_value}"
        )
    return comparison
