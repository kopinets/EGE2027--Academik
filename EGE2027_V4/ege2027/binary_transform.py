"""Обобщённый исполнитель двоичной записи для синтетических подтипов №5.

Это параметризуемое вычислительное ядро: правила должны быть извлечены из условия.
Оно не утверждает поддержку всех формулировок задания №5.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Sequence

from .model import Solution


@dataclass(frozen=True)
class BinaryRule:
    """Условие и действие одного шага над двоичной записью числа."""

    divisor: int
    remainder: int
    suffix: str

    def __post_init__(self) -> None:
        if self.divisor < 1:
            raise ValueError("Делитель должен быть положительным")
        if not 0 <= self.remainder < self.divisor:
            raise ValueError("Остаток должен лежать в диапазоне делителя")
        if not self.suffix or any(bit not in "01" for bit in self.suffix):
            raise ValueError("Дописываемый суффикс должен содержать двоичные цифры")


def apply_binary_rules(value: int, rules: Sequence[BinaryRule], rounds: int = 1) -> int:
    """Применяет первое подходящее правило в каждом раунде."""
    if value < 0 or rounds < 0:
        raise ValueError("Число и число раундов не могут быть отрицательными")
    current = value
    for _ in range(rounds):
        rule = next((item for item in rules if current % item.divisor == item.remainder), None)
        if rule is None:
            break
        current = int(format(current, "b") + rule.suffix, 2)
    return current


def verify_binary_transform(
    source: int, rules: Sequence[BinaryRule], rounds: int, expected: int
) -> bool:
    """Независимо проверяет результат прямым пошаговым применением правил."""
    if source < 0 or rounds < 0 or expected < 0:
        return False
    current = source
    for _ in range(rounds):
        selected = None
        for divisor, remainder, suffix in (
            (rule.divisor, rule.remainder, rule.suffix) for rule in rules
        ):
            if divisor > 0 and 0 <= remainder < divisor and current % divisor == remainder:
                if suffix and all(bit in "01" for bit in suffix):
                    selected = suffix
                    break
        if selected is None:
            break
        current = int(bin(current)[2:] + selected, 2)
    return current == expected


def find_binary_preimages(
    target: int,
    rules: Sequence[BinaryRule],
    rounds: int,
    minimum: int,
    maximum: int,
) -> list[int]:
    """Перебирает ограниченный диапазон и возвращает все прообразы target."""
    if minimum < 0 or maximum < minimum or target < 0:
        raise ValueError("Некорректный диапазон поиска")
    return [
        candidate for candidate in range(minimum, maximum + 1)
        if apply_binary_rules(candidate, rules, rounds) == target
    ]


def solve_task5_binary_transform(
    source: int,
    rules: Sequence[BinaryRule],
    rounds: int = 1,
) -> Solution:
    """Решает прямой подтип №5 по явно заданным правилам преобразования."""
    answer = apply_binary_rules(source, rules, rounds)
    rule_data = [(item.divisor, item.remainder, item.suffix) for item in rules]
    code = (
        f"source = {source!r}\n"
        f"rules = {rule_data!r}\n"
        f"rounds = {rounds!r}\n"
        "current = source\n"
        "for _ in range(rounds):\n"
        "    selected = None\n"
        "    for divisor, remainder, suffix in rules:\n"
        "        if current % divisor == remainder:\n"
        "            selected = suffix\n"
        "            break\n"
        "    if selected is None:\n"
        "        break\n"
        "    current = int(format(current, 'b') + selected, 2)\n"
        "print(current)"
    )
    verified = verify_binary_transform(source, rules, rounds, answer)
    if not verified:
        raise RuntimeError("Независимая проверка преобразования двоичной записи не пройдена")
    return Solution(
        5, "binary_transform", "conditional_suffix_append", "solved", answer,
        {"source": source, "rules": rule_data, "rounds": rounds},
        [
            f"Исходное число: {source} ({format(source, 'b')}).",
            f"Число раундов: {rounds}.",
            f"Результат: {answer} ({format(answer, 'b')}).",
        ],
        ["N mod divisor = remainder", "new_binary = old_binary + suffix"],
        code,
        ["На каждом раунде применяется первое подходящее правило."],
        ["Правила и число раундов должны быть извлечены из условия задачи."],
        confidence=90,
        why_algorithm="Точное целочисленное моделирование условных преобразований двоичной строки.",
        code_verified=True,
    )
