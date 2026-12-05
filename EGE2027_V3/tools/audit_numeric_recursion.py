"""Статический аудит float-операций и глубокой рекурсии в исходниках проекта."""
from __future__ import annotations

import argparse
import ast
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class AuditFinding:
    """Одно потенциальное нарушение числового или рекурсивного инварианта."""

    path: str
    line: int
    rule: str
    detail: str


class NumericRecursionVisitor(ast.NodeVisitor):
    """Находит рискованные конструкции; деление помечается как review, не как FAIL."""

    def __init__(self, path: str) -> None:
        self.path = path
        self.findings: list[AuditFinding] = []

    def _add(self, node: ast.AST, rule: str, detail: str) -> None:
        self.findings.append(AuditFinding(self.path, getattr(node, "lineno", 1), rule, detail))

    def visit_BinOp(self, node: ast.BinOp) -> None:
        if isinstance(node.op, ast.Div):
            self._add(node, "I5-DIVISION-REVIEW",
                      "Оператор / создаёт float; проверить, нужен ли Fraction или //")
        self.generic_visit(node)

    def visit_Constant(self, node: ast.Constant) -> None:
        if isinstance(node.value, float):
            self._add(node, "I5-FLOAT-LITERAL", f"Float literal: {node.value!r}")

    def visit_Call(self, node: ast.Call) -> None:
        function = node.func
        name = function.id if isinstance(function, ast.Name) else (
            function.attr if isinstance(function, ast.Attribute) else ""
        )
        if name == "float":
            self._add(node, "I5-FLOAT-CAST", "Вызов float()")
        if name == "setrecursionlimit":
            limit = node.args[0].value if node.args and isinstance(node.args[0], ast.Constant) else None
            if limit is None or limit > 1000:
                self._add(node, "I6-RECURSION-LIMIT",
                          f"setrecursionlimit({limit!r}); production recursion must be bounded")
        self.generic_visit(node)


def audit_source(source: str, path: str = "<memory>") -> list[AuditFinding]:
    """Анализирует один Python-файл и возвращает детерминированный список findings."""
    try:
        tree = ast.parse(source, filename=path)
    except SyntaxError as exc:
        return [AuditFinding(path, exc.lineno or 1, "SYNTAX-ERROR", exc.msg)]
    visitor = NumericRecursionVisitor(path)
    visitor.visit(tree)
    return sorted(visitor.findings, key=lambda item: (item.line, item.rule, item.detail))


def audit_paths(paths: Iterable[Path], root: Path | None = None) -> list[AuditFinding]:
    """Анализирует набор Python-файлов без импорта/исполнения исходников."""
    findings: list[AuditFinding] = []
    for path in sorted(paths):
        relative = str(path.relative_to(root)) if root else str(path)
        try:
            source = path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError) as exc:
            findings.append(AuditFinding(relative, 1, "READ-ERROR", str(exc)))
            continue
        findings.extend(audit_source(source, relative))
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Аудит float и глубокой рекурсии")
    parser.add_argument("paths", nargs="*", default=["ege2027", "tools"])
    parser.add_argument("--strict", action="store_true",
                        help="вернуть код 1 при любых findings, требующих ручного разбора")
    args = parser.parse_args(argv)
    root = Path.cwd()
    files: list[Path] = []
    for item in args.paths:
        path = Path(item)
        if path.is_file() and path.suffix == ".py":
            files.append(path)
        elif path.is_dir():
            files.extend(path.rglob("*.py"))
    findings = audit_paths(files, root)
    for finding in findings:
        print(f"{finding.path}:{finding.line}: {finding.rule}: {finding.detail}")
    print(f"Проверено файлов: {len(files)}; замечаний: {len(findings)}")
    return 1 if args.strict and findings else 0


if __name__ == "__main__":
    raise SystemExit(main())
