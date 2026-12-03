from dataclasses import dataclass, field
from typing import Any

@dataclass
class Solution:
    task: int | None
    family: str
    operation: str
    status: str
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
