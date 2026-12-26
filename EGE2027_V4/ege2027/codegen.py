"""Нормализация и проверка собственных шаблонов учебного кода."""
from __future__ import annotations

import ast
import re
import textwrap

from .core import _validate_generated_code, verify_code


_NUMBER_PREFIX = re.compile(r"^\s*\d{1,3}\s*(?:[.)]|[|])\s+")


def sanitize_generated_code(source: str) -> str:
    """Нормализует форматирование и проверяет AST собственного codegen-артефакта.

    Функция не предназначена для произвольного пользовательского кода.
    Она не удаляет импорты и конструкции автоматически: неподдерживаемый
    код отклоняется, чтобы sanitizer не менял семантику программы.
    """
    if not isinstance(source, str) or not source.strip():
        raise ValueError("Учебный код пуст")
    normalized = source.replace("\r\n", "\n").replace("\r", "\n")
    lines = normalized.splitlines()
    nonblank = [line for line in lines if line.strip()]
    if nonblank and all(_NUMBER_PREFIX.match(line) for line in nonblank):
        lines = [_NUMBER_PREFIX.sub("", line, count=1) if line.strip() else ""
                 for line in lines]
    normalized = textwrap.dedent("\n".join(lines)).strip() + "\n"
    try:
        tree = ast.parse(normalized, mode="exec")
        compile(tree, "<ege2027-generated>", "exec")
    except (SyntaxError, ValueError, TypeError) as exc:
        raise ValueError(f"Синтаксически некорректный учебный код: {exc}") from exc
    valid, message = _validate_generated_code(normalized)
    if not valid:
        raise ValueError(f"Учебный код не прошёл AST allowlist: {message}")
    return normalized


def verify_generated_artifact(source: str, expected: str | int) -> tuple[bool, str]:
    """Проверяет только нормализованный собственный codegen-код через verify_code."""
    try:
        code = sanitize_generated_code(source)
    except ValueError as exc:
        return False, str(exc)
    return verify_code(code, expected)
