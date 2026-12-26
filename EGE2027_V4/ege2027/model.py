"""Модель результата вычислительного решателя ЕГЭ-2027."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class SolutionStatus(str, Enum):
    """Нормализованные статусы конвейера решения."""

    SOLVED = "solved"
    AMBIGUOUS = "ambiguous"
    DIAGNOSTIC = "diagnostic"
    CONTRADICTION = "contradiction"
    NEEDS_INPUT = "needs_input"
    UNSUPPORTED = "unsupported"
    INTERNAL_ERROR = "internal_error"
    ERROR = "error"
    SEMANTIC_MISMATCH = "semantic_mismatch"

    def __str__(self) -> str:
        """Возвращает стабильное строковое значение для CLI и JSON."""
        return self.value


@dataclass
class Solution:
    """Результат разбора и решения конкретного подтипа задания."""

    task: int | None
    family: str
    operation: str
    status: SolutionStatus | str
    answer: str | int | None = None
    parameters: dict[str, Any] = field(default_factory=dict)
    steps: list[str] = field(default_factory=list)
    formulas: list[str] = field(default_factory=list)
    code: str = ""
    code_explanations: list[str] = field(default_factory=list)
    checks: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    confidence: int = 0
    why_algorithm: str = ""
    code_verified: bool | None = None
    provenance: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Приводит известные статусы к enum, сохраняя неизвестные для совместимости."""
        if isinstance(self.status, str):
            try:
                self.status = SolutionStatus(self.status)
            except ValueError:
                pass
