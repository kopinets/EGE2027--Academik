"""Полный набор синтетических Golden T1–T6 для систем рекуррентных функций №16."""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
from fractions import Fraction
from math import floor
from typing import Callable, Mapping

from .model import Solution
from .recurrence_system import (
    BaseCase, RecurrenceFunction, RecurrenceResult, RecurrenceSystem, Scalar,
)


@dataclass(frozen=True)
class GoldenEvaluation:
    """Результат сверки всех вычислительных стратегий и двух стилей кода."""

    name: str
    expected: int
    values: Mapping[str, Scalar]
    status: str
    details: tuple[str, ...]
    code_styles: tuple[str, str]


@dataclass(frozen=True)
class _Spec:
    system: RecurrenceSystem
    targets: tuple[tuple[str, int], ...]
    query: Callable[[Mapping[tuple[str, int], Scalar]], Scalar]
    analytic_reduction: Callable[[], Scalar]
    expected: int
    styles: tuple[str, str]


def _g1(n: int) -> int:
    """Аналитически сокращает рекурсию G(n)=G(n-3)+1 до диапазона базы."""
    if n <= 20:
        return n + 2
    steps = (n - 20 + 2) // 3
    terminal = n - 3 * steps
    return terminal + 2 + steps


def _fib_pair(n: int) -> tuple[int, int]:
    """Точное удвоение для независимой проверки числа Фибоначчи."""
    if n == 0:
        return 0, 1
    a, b = _fib_pair(n // 2)
    c, d = a * (2 * b - a), a * a + b * b
    return (d, c + d) if n & 1 else (c, d)


def _product_step_three(n: int) -> int:
    """Закрытая форма через произведение множителей одной остаточной цепочки."""
    value = 1
    while n >= 10:
        value *= n + 3
        n -= 3
    return value


def _product_step_five(n: int) -> int:
    """Закрытая форма через произведение множителей с шагом пять."""
    value = 3
    while n >= 10:
        value *= n + 4
        n -= 5
    return value


def _factorial(n: int) -> int:
    """Независимый итеративный factorial без float."""
    value = 1
    for factor in range(2, n + 1):
        value *= factor
    return value


def _lru_warmed(
    system: RecurrenceSystem,
    targets: tuple[tuple[str, int], ...],
) -> RecurrenceResult:
    """Прогревает bounded LRU по возрастанию аргумента, исключая глубокий стек."""
    requested = set(targets)
    if not requested:
        raise ValueError("Нужно запросить хотя бы одно значение")
    functions = system.functions
    by_name = system.by_name
    max_n = max(n for _, n in requested)
    min_n = min(
        [fn.start_n for fn in functions]
        + [case.first for fn in functions for case in fn.bases],
        default=0,
    )
    max_backstep = {
        fn.name: max(
            (offset for consumer in functions
             for dep_name, offset in consumer.dependencies if dep_name == fn.name),
            default=1,
        )
        for fn in functions
    }
    active_n: int | None = None
    caches: dict[str, Callable[[int], Scalar]] = {}
    requested_values: dict[tuple[str, int], Scalar] = {}

    def resolve(name: str, n: int) -> Scalar:
        if active_n is None or n >= active_n:
            raise ValueError(
                f"Немонотонная зависимость {name}({n}) при вычислении аргумента {active_n}"
            )
        return caches[name](n)

    def make_evaluator(function: RecurrenceFunction) -> Callable[[int], Scalar]:
        @lru_cache(maxsize=max_backstep[function.name] + 1)
        def evaluate(n: int) -> Scalar:
            nonlocal active_n
            if n < function.start_n:
                raise ValueError(f"{function.name}({n}) ниже start_n={function.start_n}")
            base = system._base_value(function, n)
            if base is not None:
                return base
            previous_n = active_n
            active_n = n
            try:
                value = function.recurrence(n, resolve)
            finally:
                active_n = previous_n
            if isinstance(value, bool) or not isinstance(value, (int, Fraction)):
                raise TypeError(f"{function.name}({n}): ожидался int или Fraction")
            return value
        return evaluate

    for function in functions:
        caches[function.name] = make_evaluator(function)

    for n in range(min_n, max_n + 1):
        for function in functions:
            if n < function.start_n:
                continue
            value = caches[function.name](n)
            if (function.name, n) in requested:
                requested_values[(function.name, n)] = value

    for key in requested:
        if key not in requested_values:
            raise ValueError(f"Запрошенное значение {key[0]}({key[1]}) не вычислено")
    retained = sum(cache.cache_info().currsize for cache in caches.values())
    return RecurrenceResult(requested_values, "lru_warm", retained)


def _specs() -> dict[str, _Spec]:
    # T1: G has the only base interval; F depends on G(n-3).
    g_bases = tuple(BaseCase(n, n, n + 2) for n in range(0, 21))
    g = RecurrenceFunction(
        "G", g_bases, lambda n, get: get("G", n - 3) + 1,
        (("G", 3),), start_n=0,
    )
    f = RecurrenceFunction(
        "F", (), lambda n, get: 3 * get("G", n - 3) + 7,
        (("G", 3),), start_n=3,
    )
    n1 = 37811
    t1a = """def G(n):
    steps = 0
    while n > 20:
        n -= 3
        steps += 1
    return n + 2 + steps
print(3 * G(37808) + 7)"""
    t1b = """from functools import lru_cache
@lru_cache(maxsize=4)
def G(n):
    if n <= 20:
        return n + 2
    return G(n - 3) + 1
for value in range(0, 37809):
    G(value)
print(3 * G(37808) + 7)"""

    # T2: F(n)=1 for n<10; otherwise (n+3)*F(n-3).
    n2 = 247563
    s2 = RecurrenceSystem((
        RecurrenceFunction("F", (BaseCase(0, 9, 1),),
            lambda n, get: (n + 3) * get("F", n - 3),
            (("F", 3),), start_n=0),
    ))
    def q2(v):
        return (Fraction(v[("F", n2)], 519) - 477 * v[("F", n2 - 3)]) / v[("F", n2 - 6)]
    def a2():
        return n2 * (Fraction(n2 + 3, 519) - 477)
    t2a = """from fractions import Fraction
n = 247563
targets = {n, n - 3, n - 6}
values = {k: 1 for k in range(10)}
for k in range(10, n + 1):
    values[k] = (k + 3) * values[k - 3]
    cutoff = k - 3
    for old in tuple(values):
        if old < cutoff and old not in targets:
            del values[old]
print((Fraction(values[n], 519) - 477 * values[n - 3]) / values[n - 6])"""
    t2b = """from fractions import Fraction
from functools import lru_cache
n = 247563
@lru_cache(maxsize=8)
def F(k):
    if k < 10:
        return 1
    return (k + 3) * F(k - 3)
for k in range(10, n + 1):
    F(k)
print((Fraction(F(n), 519) - 477 * F(n - 3)) / F(n - 6))"""

    # T3: F(n)=3 for n<10; otherwise (n+4)*F(n-5).
    n3 = 257487
    s3 = RecurrenceSystem((
        RecurrenceFunction("F", (BaseCase(0, 9, 3),),
            lambda n, get: (n + 4) * get("F", n - 5),
            (("F", 5),), start_n=0),
    ))
    def q3(v):
        return floor(
            (Fraction(v[("F", n3)], 683) + 67 * v[("F", n3 - 10)])
            / v[("F", n3 - 15)]
        )
    def a3():
        exact = Fraction((n3 + 4) * (n3 - 1) * (n3 - 6), 683) + 67 * (n3 - 6)
        return floor(exact)
    t3a = """from fractions import Fraction
from math import floor
n = 257487
targets = {n, n - 10, n - 15}
values = {k: 3 for k in range(10)}
for k in range(10, n + 1):
    values[k] = (k + 4) * values[k - 5]
    cutoff = k - 5
    for old in tuple(values):
        if old < cutoff and old not in targets:
            del values[old]
print(floor((Fraction(values[n], 683) + 67 * values[n - 10]) / values[n - 15]))"""
    t3b = """from fractions import Fraction
from functools import lru_cache
from math import floor
n = 257487
@lru_cache(maxsize=10)
def F(k):
    if k < 10:
        return 3
    return (k + 4) * F(k - 5)
for k in range(10, n + 1):
    F(k)
print(floor((Fraction(F(n), 683) + 67 * F(n - 10)) / F(n - 15)))"""

    # T4: factorial recurrence F(1)=1, F(n)=n*F(n-1).
    n4 = 3038
    s4 = RecurrenceSystem((
        RecurrenceFunction("F", (BaseCase(1, 1, 1),),
            lambda n, get: n * get("F", n - 1),
            (("F", 1),), start_n=1),
    ))
    def q4(v):
        return (Fraction(v[("F", n4)], 1) + 5 * v[("F", n4 - 1)]) / v[("F", n4 - 2)]
    def a4():
        return n4 * (n4 - 1) + 5 * (n4 - 1)
    t4a = """from fractions import Fraction
targets = {3038, 3037, 3036}
values = {1: 1}
for k in range(2, 3039):
    values[k] = k * values[k - 1]
    for old in tuple(values):
        if old < k - 1 and old not in targets:
            del values[old]
print((Fraction(values[3038], 1) + 5 * values[3037]) / values[3036])"""
    t4b = """from fractions import Fraction
from functools import lru_cache
@lru_cache(maxsize=4)
def F(n):
    if n == 1:
        return 1
    return n * F(n - 1)
for k in range(1, 3039):
    F(k)
print((Fraction(F(3038), 1) + 5 * F(3037)) / F(3036))"""

    # T5: Fibonacci F(1)=F(2)=1, F(40)=102334155.
    s5 = RecurrenceSystem((
        RecurrenceFunction("F", (BaseCase(1, 1, 1), BaseCase(2, 2, 1)),
            lambda n, get: get("F", n - 1) + get("F", n - 2),
            (("F", 1), ("F", 2)), start_n=1),
    ))
    def q5(v):
        return v[("F", 40)]
    def a5():
        a, b = 0, 1
        for _ in range(40):
            a, b = b, a + b
        return a
    t5a = """a, b = 1, 1
for _ in range(3, 41):
    a, b = b, a + b
print(b)"""
    t5b = """from functools import lru_cache
@lru_cache(maxsize=3)
def F(n):
    if n <= 2:
        return 1
    return F(n - 1) + F(n - 2)
for k in range(1, 41):
    F(k)
print(F(40))"""

    # T6: synthetic function graph F -> G -> H; only H has a base.
    h = RecurrenceFunction("H", (BaseCase(0, 0, 2),),
        lambda n, get: get("H", n - 1) + 1, (("H", 1),), start_n=0)
    g6 = RecurrenceFunction("G", (),
        lambda n, get: 2 * get("H", n - 1), (("H", 1),), start_n=1)
    f6 = RecurrenceFunction("F", (),
        lambda n, get: get("G", n - 1) + get("H", n - 1),
        (("G", 1), ("H", 1)), start_n=2)
    t6a = """H = {0: 2}
G = {}
F = {}
for n in range(0, 5):
    if n > 0:
        H[n] = H[n - 1] + 1
        G[n] = 2 * H[n - 1]
    if n > 1:
        F[n] = G[n - 1] + H[n - 1]
print(F[4])"""
    t6b = """from functools import lru_cache
@lru_cache(maxsize=4)
def H(n):
    if n == 0:
        return 2
    return H(n - 1) + 1
@lru_cache(maxsize=4)
def G(n):
    return 2 * H(n - 1)
@lru_cache(maxsize=4)
def F(n):
    return G(n - 1) + H(n - 1)
for n in range(0, 5):
    H(n)
for n in range(1, 5):
    G(n)
for n in range(2, 5):
    F(n)
print(F(4))"""

    return {
        "T1": _Spec(RecurrenceSystem((g, f)), (("F", n1),),
            lambda v: v[("F", n1)], lambda: 3 * _g1(n1 - 3) + 7,
            37861, (t1a, t1b)),
        "T2": _Spec(s2, (("F", n2), ("F", n2 - 3), ("F", n2 - 6)),
            q2, a2, 1431, (t2a, t2b)),
        "T3": _Spec(s3, (("F", n3), ("F", n3 - 10), ("F", n3 - 15)),
            q3, a3, 24994270044009, (t3a, t3b)),
        "T4": _Spec(s4, (("F", n4), ("F", n4 - 1), ("F", n4 - 2)),
            q4, a4, 9241591, (t4a, t4b)),
        "T5": _Spec(s5, (("F", 40),), q5, a5, 102334155, (t5a, t5b)),
        "T6": _Spec(RecurrenceSystem((h, g6, f6)), (("F", 4),),
            lambda v: v[("F", 4)], lambda: 13, 13, (t6a, t6b)),
    }


def run_golden_anchor(name: str) -> GoldenEvaluation:
    """Сверяет ограниченное окно, bounded LRU-прогрев и аналитическое сокращение."""
    specs = _specs()
    if name not in specs:
        raise ValueError(f"Неизвестный golden-якорь: {name}")
    spec = specs[name]
    window = spec.system.compute(spec.targets, "window")
    lru = _lru_warmed(spec.system, spec.targets)
    answers = {
        "window": spec.query(window.values),
        "lru_warm": spec.query(lru.values),
        "analytic_reduction": spec.analytic_reduction(),
    }
    details = tuple(
        f"{strategy}: получено {value!r}, ожидалось {spec.expected}"
        for strategy, value in answers.items()
    )
    status = "pass" if all(value == spec.expected for value in answers.values()) else "error"
    return GoldenEvaluation(name, spec.expected, answers, status, details, spec.styles)


def solve_golden_anchor(name: str) -> Solution:
    """Возвращает нормализованный Solution; расхождение стратегий даёт status=error."""
    result = run_golden_anchor(name)
    status = "solved" if result.status == "pass" else "error"
    return Solution(
        16, "recurrence_system", f"golden_{name}", status, result.expected,
        {"strategy_values": dict(result.values), "anchor": name},
        list(result.details),
        ["F/G/H dependency graph", "int/Fraction only", "floor is mathematical floor"],
        result.code_styles[0],
        ["Два самостоятельных учебных стиля доступны в GoldenEvaluation.code_styles."],
        list(result.details),
        warnings=[] if status == "solved" else list(result.details),
        confidence=100 if status == "solved" else 0,
        why_algorithm="Сверка rolling window, bounded LRU warm-up и независимого аналитического сокращения.",
        code_verified=None,
    )


def golden_anchor_names() -> tuple[str, ...]:
    """Возвращает стабильный порядок golden-якорей."""
    return ("T1", "T2", "T3", "T4", "T5", "T6")
