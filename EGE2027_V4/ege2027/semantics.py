"""Semantic contract checks between source wording and extracted solver slots."""
from __future__ import annotations

from typing import Any, Mapping

from .model import Solution, SolutionStatus


def semantic_mismatches(
    expected: Mapping[str, Any],
    extracted: Mapping[str, Any],
) -> list[str]:
    """Return fields whose independently extracted and consumed values disagree."""
    issues: list[str] = []
    for field, expected_value in expected.items():
        if field not in extracted:
            issues.append(f"Поле {field!r} не извлечено")
        elif extracted[field] != expected_value:
            issues.append(
                f"Поле {field!r}: из условия извлечено {expected_value!r}, "
                f"в решатель передано {extracted[field]!r}"
            )
    return issues


def semantic_mismatch_solution(
    task: int,
    family: str,
    operation: str,
    *,
    expected: Mapping[str, Any],
    extracted: Mapping[str, Any],
) -> Solution:
    """Build a non-solved result when source wording and solver inputs disagree."""
    issues = semantic_mismatches(expected, extracted)
    if not issues:
        raise ValueError("semantic_mismatch_solution called without a mismatch")
    return Solution(
        task,
        family,
        operation,
        SolutionStatus.SEMANTIC_MISMATCH,
        parameters={
            "expected_semantics": dict(expected),
            "extracted_semantics": dict(extracted),
        },
        warnings=issues,
        confidence=0,
    )


def enforce_semantic_result(
    solution: Solution,
    expected: Mapping[str, Any],
) -> Solution:
    """Fail closed if a solved result does not preserve the source contract.

    The expected mapping must be extracted from the task wording before calling
    the solver. This postcondition validates the values actually retained by
    the solver result, rather than only the parser's intended arguments.
    """
    if solution.status != SolutionStatus.SOLVED:
        return solution

    issues = semantic_mismatches(expected, solution.parameters)
    if issues:
        rejected = semantic_mismatch_solution(
            solution.task,
            solution.family,
            solution.operation,
            expected=expected,
            extracted=solution.parameters,
        )
        rejected.provenance["semantic_contract"] = {
            "stage": "solver_result",
            "verified": False,
            "fields": list(expected),
        }
        return rejected

    solution.provenance["semantic_contract"] = {
        "stage": "solver_result",
        "verified": True,
        "fields": list(expected),
    }
    return solution
