#!/usr/bin/env python3
"""Статическая проверка Python-файлов проекта средствами stdlib."""
from __future__ import annotations

import argparse
import ast
from pathlib import Path
import sys


def _bound_names(node: ast.Import | ast.ImportFrom) -> list[tuple[str, str]]:
    result: list[tuple[str, str]] = []
    if isinstance(node, ast.Import):
        for alias in node.names:
            bound = alias.asname or alias.name.split(".", 1)[0]
            result.append((bound, alias.name))
    else:
        if node.module == "__future__":
            return []
        for alias in node.names:
            if alias.name == "*":
                continue
            result.append((alias.asname or alias.name, f"{node.module}.{alias.name}"))
    return result


def inspect_file(path: Path) -> list[str]:
    try:
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source, filename=str(path))
    except (OSError, UnicodeError, SyntaxError) as exc:
        return [f"{path}: ERROR: не удалось разобрать файл: {exc}"]

    errors: list[str] = []
    top_imports = [node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))]
    seen: dict[str, str] = {}
    bindings: list[tuple[str, ast.AST, str]] = []

    for node in top_imports:
        for bound, origin in _bound_names(node):
            if bound in seen:
                errors.append(f"{path}:{node.lineno}: duplicate import {bound!r} ({origin}; ранее {seen[bound]})")
            else:
                seen[bound] = origin
            bindings.append((bound, node, origin))

    loads = {
        node.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load)
    }
    for bound, node, origin in bindings:
        if bound not in loads:
            errors.append(f"{path}:{node.lineno}: unused import {bound!r} ({origin})")

    class Visitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.function_stack: list[str] = []

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            self.function_stack.append(node.name)
            self.generic_visit(node)
            self.function_stack.pop()

        def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
            self.visit_FunctionDef(node)  # type: ignore[arg-type]

        def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
            if node.type is None:
                errors.append(f"{path}:{node.lineno}: bare except запрещён")
            self.generic_visit(node)

        def visit_Call(self, node: ast.Call) -> None:
            if isinstance(node.func, ast.Name) and node.func.id == "exec":
                allowed = path.name == "core.py" and self.function_stack == ["verify_code"]
                if not allowed:
                    errors.append(f"{path}:{node.lineno}: exec вне core.verify_code")
            if isinstance(node.func, ast.Name) and node.func.id == "print" and node.args:
                first = node.args[0]
                if isinstance(first, ast.Constant) and isinstance(first.value, str):
                    marker = first.value.lower()
                    if "debug:" in marker or "[debug]" in marker:
                        errors.append(f"{path}:{node.lineno}: отладочный print")
            self.generic_visit(node)

    Visitor().visit(tree)
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", default=["ege2027", "tests"], help="файлы или каталоги для проверки")
    args = parser.parse_args()
    files: list[Path] = []
    for raw in args.paths:
        path = Path(raw)
        if path.is_file() and path.suffix == ".py":
            files.append(path)
        elif path.is_dir():
            files.extend(sorted(path.rglob("*.py")))
    findings: list[str] = []
    for path in sorted(set(files)):
        findings.extend(inspect_file(path))
    if findings:
        print("\n".join(findings))
        print(f"AST lint: найдено замечаний — {len(findings)}")
        return 1
    print(f"AST lint: OK ({len(files)} Python-файлов)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
