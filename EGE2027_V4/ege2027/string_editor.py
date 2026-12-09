"""Строковый исполнитель «Редактор» для задания №12 ЕГЭ."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Sequence

from .model import Solution


@dataclass(frozen=True)
class EditorRule:
    """Одна команда замены внутри цикла «ПОКА нашлось»."""

    needle: str
    replacement: str

    def __post_init__(self) -> None:
        if not self.needle:
            raise ValueError("Искомая строка не может быть пустой")


@dataclass(frozen=True)
class EditorRun:
    """Результат выполнения последовательности циклов редактора."""

    value: str
    replacements: int
    trace: tuple[tuple[int, str, str], ...]


def parse_editor_program(text: str) -> tuple[EditorRule, ...]:
    """Извлекает пары аргументов из команд ЗАМЕНИТЬ(needle,replacement)."""
    rules: list[EditorRule] = []
    pattern = re.compile(
        r"заменить\s*\(\s*(['\"]?)(.*?)\1\s*,\s*(['\"]?)(.*?)\3\s*\)",
        re.IGNORECASE,
    )
    for match in pattern.finditer(text):
        needle = match.group(2).strip()
        replacement = match.group(4).strip()
        if not needle:
            raise ValueError("Команда ЗАМЕНИТЬ содержит пустой шаблон")
        rules.append(EditorRule(needle, replacement))
    if not rules:
        raise ValueError("В тексте не найдены команды ЗАМЕНИТЬ")
    return tuple(rules)


def run_editor(
    initial: str,
    rules: Sequence[EditorRule],
    max_replacements: int = 1_000_000,
    max_length: int = 1_000_000,
) -> EditorRun:
    """Для каждой команды до отсутствия needle заменяет первое вхождение."""
    if max_replacements < 0 or max_length < 0:
        raise ValueError("Лимиты не могут быть отрицательными")
    value = initial
    trace: list[tuple[int, str, str]] = []
    for rule_index, rule in enumerate(rules):
        while True:
            position = value.find(rule.needle)
            if position < 0:
                break
            if len(trace) >= max_replacements:
                raise TimeoutError("Превышен лимит замен редактора")
            value = value[:position] + rule.replacement + value[position + len(rule.needle):]
            if len(value) > max_length:
                raise OverflowError("Превышен лимит длины строки редактора")
            trace.append((rule_index, rule.needle, rule.replacement))
    return EditorRun(value, len(trace), tuple(trace))


def verify_editor_run(
    initial: str,
    rules: Sequence[EditorRule],
    result: EditorRun,
) -> bool:
    """Независимо проверяет трассу, вручную находя первое совпадение."""
    value = initial
    trace_index = 0
    for rule_index, rule in enumerate(rules):
        while True:
            position = -1
            for index in range(len(value) - len(rule.needle) + 1):
                if value[index:index + len(rule.needle)] == rule.needle:
                    position = index
                    break
            if position < 0:
                break
            if trace_index >= len(result.trace):
                return False
            if result.trace[trace_index] != (rule_index, rule.needle, rule.replacement):
                return False
            value = value[:position] + rule.replacement + value[position + len(rule.needle):]
            trace_index += 1
    return (trace_index == len(result.trace) and result.replacements == trace_index
            and result.value == value)


def solve_task12_editor(
    initial: str,
    rules: Sequence[EditorRule],
    max_replacements: int = 1_000_000,
) -> Solution:
    """Решает строковый подтип №12 по исходной строке и явным правилам."""
    result = run_editor(initial, rules, max_replacements=max_replacements)
    if not verify_editor_run(initial, rules, result):
        raise RuntimeError("Независимая проверка редактора не пройдена")
    rule_data = [(rule.needle, rule.replacement) for rule in rules]
    code = (
        f"line = {initial!r}\n"
        f"rules = {rule_data!r}\n"
        "replacements = 0\n"
        "for needle, replacement in rules:\n"
        "    while needle in line:\n"
        "        position = line.find(needle)\n"
        "        line = line[:position] + replacement + line[position + len(needle):]\n"
        "        replacements += 1\n"
        "print(line)"
    )
    return Solution(
        12, "string_editor", "ordered_first_occurrence_replacement", "solved",
        result.value,
        {"initial": initial, "rules": rule_data, "replacements": result.replacements},
        [f"Исходная строка: {initial}.",
         f"Выполнено замен: {result.replacements}.",
         f"Результат: {result.value}."],
        ["Каждая команда выполняется в указанном порядке.",
         "Внутри цикла заменяется первое вхождение искомой подстроки."],
        code,
        ["Трасса каждой замены проверена независимым посимвольным поиском."],
        ["Правила и начальная строка должны быть извлечены из условия."],
        confidence=94,
        why_algorithm="Детерминированная симуляция упорядоченных циклов строкового редактора.",
        code_verified=True,
    )
