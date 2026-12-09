"""Инвентаризация реально собираемых unittest/pytest test_* определений."""
from __future__ import annotations

import argparse
import ast
from pathlib import Path


def _is_test_case_class(node: ast.ClassDef) -> bool:
    """Распознаёт pytest Test* и классы unittest.TestCase."""
    if node.name.startswith("Test"):
        return True
    for base in node.bases:
        if isinstance(base, ast.Name) and base.id == "TestCase":
            return True
        if isinstance(base, ast.Attribute) and base.attr == "TestCase":
            return True
    return False


def _count_collected_definitions(tree: ast.Module) -> int:
    """Считает только функции модуля и методы собираемых тестовых классов."""
    total = 0
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            total += int(node.name.startswith("test_"))
        elif isinstance(node, ast.ClassDef) and _is_test_case_class(node):
            total += sum(
                isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef))
                and member.name.startswith("test_")
                for member in node.body
            )
    return total


def count_tests(root: Path) -> tuple[int, list[tuple[str, int]]]:
    """Считает собираемые test_* определения и возвращает детализацию."""
    total = 0
    details: list[tuple[str, int]] = []
    for path in sorted(root.rglob("test*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
        except (OSError, UnicodeError, SyntaxError):
            details.append((str(path), -1))
            continue
        count = _count_collected_definitions(tree)
        details.append((str(path), count))
        total += count
    return total, details


def main() -> int:
    parser = argparse.ArgumentParser(description="Подсчёт собираемых unittest/pytest test_* определений")
    parser.add_argument("root", nargs="?", type=Path, default=Path("tests"))
    parser.add_argument("--minimum", type=int, default=400)
    parser.add_argument("--strict", action="store_true")
    args = parser.parse_args()
    total, details = count_tests(args.root)
    for path, count in details:
        label = "PARSE_ERROR" if count < 0 else str(count)
        print(f"{label:>11}  {path}")
    print(f"TOTAL: {total}; TARGET: {args.minimum}; GAP: {max(0, args.minimum - total)}")
    if any(count < 0 for _, count in details):
        return 2
    return 1 if args.strict and total < args.minimum else 0


if __name__ == "__main__":
    raise SystemExit(main())
