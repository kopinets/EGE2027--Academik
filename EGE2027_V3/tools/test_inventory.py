"""Инвентаризация unittest test_* определений без исполнения тестов."""
from __future__ import annotations

import argparse
import ast
from pathlib import Path


def count_tests(root: Path) -> tuple[int, list[tuple[str, int]]]:
    """Считает определения test_* в Python-файлах и возвращает детализацию."""
    total = 0
    details: list[tuple[str, int]] = []
    for path in sorted(root.rglob("test*.py")):
        try:
            tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
        except (OSError, UnicodeError, SyntaxError):
            details.append((str(path), -1))
            continue
        count = sum(
            isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name.startswith("test_")
            for node in ast.walk(tree)
        )
        details.append((str(path), count))
        total += count
    return total, details


def main() -> int:
    parser = argparse.ArgumentParser(description="Подсчёт unittest test_* определений")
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
