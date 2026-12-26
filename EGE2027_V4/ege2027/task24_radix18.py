"""Задача №24: максимальная 18-ричная подстрока с буквами-разделителями."""
from __future__ import annotations

from pathlib import Path
import re

from .model import Solution

_DIGITS = "0123456789ABCDEFGH"
_ODD_FIRST_DIGITS = frozenset("13579BDFH")
_DIGIT_SET = frozenset(_DIGITS)


def scan_task24_radix18(text: str) -> tuple[str | None, int, int, int]:
    """Возвращает максимум, число кандидатов, число блоков и число разделителей.

    Буквы I-Z и пробелы завершают блок. Сравнение точное, по основанию 18.
    """
    best: str | None = None
    best_value = -1
    candidates = 0
    runs = 0
    separators = 0
    current: list[str] = []

    def finish_run() -> None:
        nonlocal best, best_value, candidates, runs, current
        if not current:
            return
        runs += 1
        candidate = "".join(current)
        current = []
        if candidate[0] not in _ODD_FIRST_DIGITS or candidate[-1] != "6":
            return
        candidates += 1
        value = int(candidate, 18)
        if value > best_value:
            best = candidate
            best_value = value

    for raw_char in text:
        char = raw_char.upper()
        if char in _DIGIT_SET:
            current.append(char)
            continue
        if not (char.isspace() or "I" <= char <= "Z"):
            raise ValueError(f"Недопустимый символ в файле №24: {raw_char!r}")
        separators += 1
        finish_run()
    finish_run()
    return best, candidates, runs, separators


def verify_task24_radix18_bruteforce(text: str, expected_answer: int | str) -> bool:
    """Независимая проверка regex-разбиением и прямым int(..., 18)."""
    blocks = re.findall(r"[0-9A-H]+", text.upper())
    values = [
        int(block, 18)
        for block in blocks
        if block[0] in _ODD_FIRST_DIGITS and block[-1] == "6"
    ]
    return bool(values) and max(values) == int(expected_answer)


def solve_task24_radix18_text(text: str, source_file: str | None = None) -> Solution:
    best, candidates, runs, separators = scan_task24_radix18(text)
    if best is None:
        return Solution(
            24, "string_analysis", "radix18_delimited_maximum_substring", "needs_input",
            parameters={
                "source_file": source_file,
                "base": 18,
                "allowed_digits": "0-9,A-H",
                "separator_letters": "I-Z",
                "segments": runs,
                "separators": separators,
                "eligible_segments": 0,
            },
            warnings=["Нет подстроки, начинающейся нечётной 18-ричной цифрой и оканчивающейся цифрой 6."],
            missing=["Подходящая 18-ричная подстрока"],
            confidence=75,
            why_algorithm="Однопроходное разбиение по разделителям с поиском максимального значения в основании 18.",
        )

    answer = int(best, 18)
    verified = verify_task24_radix18_bruteforce(text, answer)
    if not verified:
        return Solution(
            24, "string_analysis", "radix18_delimited_maximum_substring", "error",
            warnings=["Независимая проверка максимальной 18-ричной подстроки не совпала."],
            checks=["Brute-force regex verifier: FAIL"],
            confidence=0,
        )

    code = '''with open("24.txt", encoding="utf-8-sig") as file:
    text = file.read().upper()

allowed = set("0123456789ABCDEFGH")
odd_first = set("13579BDFH")
current = []
best = ""
best_value = -1

for char in text:
    if char in allowed:
        current.append(char)
    else:
        if current:
            candidate = "".join(current)
            if candidate[0] in odd_first and candidate[-1] == "6":
                value = int(candidate, 18)
                if value > best_value:
                    best, best_value = candidate, value
            current = []

if current:
    candidate = "".join(current)
    if candidate[0] in odd_first and candidate[-1] == "6":
        value = int(candidate, 18)
        if value > best_value:
            best, best_value = candidate, value

print(best_value if best_value >= 0 else "NEEDS_INPUT")'''
    return Solution(
        24,
        "string_analysis",
        "radix18_delimited_maximum_substring",
        "solved",
        str(answer),
        {
            "file": source_file,
            "base": 18,
            "allowed_digits": "0-9,A-H",
            "separator_letters": "I-Z",
            "segments": runs,
            "separators": separators,
            "eligible_segments": candidates,
            "winning_substring": best,
            "winning_length": len(best),
            "decimal_value": answer,
        },
        [
            f"Обработано символов: {len(text)}.",
            f"Получено блоков: {runs}.",
            f"Подходящих блоков: {candidates}.",
            f"Максимальная запись: {best}.",
            f"Десятичное значение: {answer}.",
        ],
        [
            "Разрешённые цифры 18-ричной системы: 0-9 и A-H.",
            "Любая буква I-Z завершает блок и не входит в число.",
            "Сравнение выполнено по точным целым значениям основания 18.",
        ],
        code,
        [
            "Основной алгоритм: O(n) времени; память O(L), где L — длина текущего блока.",
            "Независимый verifier использует regex-разбиение и прямое преобразование int(block, 18).",
            "Нечётная первая цифра ненулевая, поэтому ведущие нули невозможны.",
        ],
        checks=["Независимая regex-проверка максимума: PASS."],
        confidence=98,
        why_algorithm="Линейный проход по файлу с формированием блоков допустимых символов и сравнением их точных 18-ричных значений.",
        code_verified=verified,
    )


def solve_task24_radix18_file(path: str | Path) -> Solution:
    file_path = Path(path)
    text = file_path.read_text(encoding="utf-8-sig")
    result = solve_task24_radix18_text(text, str(file_path))
    result.parameters["file_size_bytes"] = file_path.stat().st_size
    return result
