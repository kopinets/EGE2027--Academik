"""Потоковый вычислитель окон числовой последовательности для helper-подтипов №17."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Iterator, Sequence

from .model import Solution


@dataclass(frozen=True)
class WindowCondition:
    """Условие на сумму окна фиксированной длины."""

    size: int
    divisor: int
    remainder: int = 0

    def __post_init__(self) -> None:
        if self.size not in (2, 3):
            raise ValueError("Поддерживаются пары и тройки")
        if self.divisor < 1 or not 0 <= self.remainder < self.divisor:
            raise ValueError("Некорректное условие делимости")


@dataclass(frozen=True)
class WindowStats:
    """Статистика подходящих соседних окон."""

    count: int
    maximum_sum: int | None
    minimum_sum: int | None


def iter_integers(path: str | Path, encoding: str = "utf-8-sig") -> Iterator[int]:
    """Потоково читает целые числа, разделённые пробельными символами."""
    with open(path, "r", encoding=encoding) as stream:
        for line_number, line in enumerate(stream, 1):
            for token in line.split():
                try:
                    yield int(token)
                except ValueError as exc:
                    raise ValueError(
                        f"Строка {line_number}: ожидалось целое число, получено {token!r}"
                    ) from exc


def analyze_windows(values: Iterable[int], condition: WindowCondition) -> WindowStats:
    """Однопроходно анализирует соседние пары/тройки с O(window_size) памяти."""
    window: deque[int] = deque(maxlen=condition.size)
    count = 0
    maximum: int | None = None
    minimum: int | None = None
    for value in values:
        if not isinstance(value, int):
            raise TypeError("Последовательность должна содержать только целые числа")
        window.append(value)
        if len(window) != condition.size:
            continue
        total = sum(window)
        if total % condition.divisor != condition.remainder:
            continue
        count += 1
        maximum = total if maximum is None else max(maximum, total)
        minimum = total if minimum is None else min(minimum, total)
    return WindowStats(count, maximum, minimum)


def verify_windows_bruteforce(values: Sequence[int], condition: WindowCondition) -> WindowStats:
    """Независимо проверяет результат прямым срезовым перебором малой последовательности."""
    totals = [
        sum(values[index:index + condition.size])
        for index in range(len(values) - condition.size + 1)
        if sum(values[index:index + condition.size]) % condition.divisor == condition.remainder
    ]
    return WindowStats(len(totals), max(totals) if totals else None, min(totals) if totals else None)



def _pair_summary(pairs: list[int]) -> dict[str, int | None]:
    return {
        "count": len(pairs),
        "maximum_sum": max(pairs) if pairs else None,
    }


def analyze_remainder_product_pairs(
    values: Sequence[int], divisor: int = 181
) -> dict[str, dict[str, int | None] | int]:
    """Evaluate the exact residue-product condition and both literal readings."""
    if divisor < 1:
        raise ValueError("Делитель должен быть положительным")
    if len(values) < 2:
        raise ValueError("Для поиска соседних пар требуется минимум два числа")
    if any(not isinstance(value, int) or value < 0 or value > 100_000 for value in values):
        raise ValueError("Ожидались целые неотрицательные числа от 0 до 100000")

    minimum = min(values)
    exact_sums: list[int] = []
    raw_equals_min_times_divisor: list[int] = []
    raw_times_divisor_equals_min: list[int] = []

    for left, right in zip(values, values[1:]):
        pair_sum = left + right
        if (left % divisor) * (right % divisor) == minimum:
            exact_sums.append(pair_sum)
        product = left * right
        if product == minimum * divisor:
            raw_equals_min_times_divisor.append(pair_sum)
        if product * divisor == minimum:
            raw_times_divisor_equals_min.append(pair_sum)

    return {
        "minimum": minimum,
        "numbers": len(values),
        "remainder_product": _pair_summary(exact_sums),
        "raw_product_equals_min_times_divisor": _pair_summary(raw_equals_min_times_divisor),
        "raw_product_times_divisor_equals_min": _pair_summary(raw_times_divisor_equals_min),
    }


def solve_task17_remainder_pair_file(
    path: str | Path, divisor: int = 181
) -> Solution:
    """Solves the IN2610201 task 17 wording: product of both remainders equals sequence minimum."""
    from .core import verify_code

    source_path = Path(path)
    try:
        values = list(iter_integers(source_path))
    except (OSError, UnicodeError, ValueError) as exc:
        return Solution(
            17, "sequence_file", "adjacent_pair_remainder_product", "needs_input",
            warnings=[str(exc)],
            missing=["Файл с последовательностью целых неотрицательных чисел"],
            confidence=0,
        )
    if len(values) < 2:
        return Solution(
            17, "sequence_file", "adjacent_pair_remainder_product", "needs_input",
            warnings=["В файле меньше двух элементов."],
            missing=["Последовательность минимум из двух целых чисел"],
            confidence=30,
        )
    try:
        diagnostics = analyze_remainder_product_pairs(values, divisor)
    except ValueError as exc:
        return Solution(
            17, "sequence_file", "adjacent_pair_remainder_product", "needs_input",
            warnings=[str(exc)],
            missing=["Целые неотрицательные числа от 0 до 100000"],
            confidence=30,
        )

    exact = diagnostics["remainder_product"]
    alt_a = diagnostics["raw_product_equals_min_times_divisor"]
    alt_b = diagnostics["raw_product_times_divisor_equals_min"]
    assert isinstance(exact, dict) and isinstance(alt_a, dict) and isinstance(alt_b, dict)
    if int(alt_a["count"] or 0) == 0 and int(alt_b["count"] or 0) == 0:
        return Solution(
            17, "sequence_file", "adjacent_pair_remainder_product", "needs_input",
            warnings=[
                "Обе буквальные альтернативные трактовки дали 0 пар; требуется сверить формулировку."
            ],
            parameters=diagnostics,
            missing=["Подтверждение точного условия о произведении остатков от деления на 181"],
            confidence=45,
        )
    count = int(exact["count"] or 0)
    maximum_sum = exact["maximum_sum"]
    if count == 0 or maximum_sum is None:
        return Solution(
            17, "sequence_file", "adjacent_pair_remainder_product", "needs_input",
            warnings=["По буквальному условию не найдено ни одной соседней пары."],
            parameters=diagnostics,
            missing=["Проверка точного текста условия и входного файла"],
            confidence=45,
        )

    # Independent verifier uses explicit indexing and recalculates the minimum.
    independent_minimum = min(values)
    independent_sums = [
        values[index] + values[index + 1]
        for index in range(len(values) - 1)
        if (values[index] % divisor) * (values[index + 1] % divisor) == independent_minimum
    ]
    independent_result = (len(independent_sums), max(independent_sums) if independent_sums else None)
    if independent_minimum != diagnostics["minimum"] or independent_result != (count, maximum_sum):
        return Solution(
            17, "sequence_file", "adjacent_pair_remainder_product", "error",
            warnings=[
                f"Независимая проверка дала {independent_result}, основной проход дал {(count, maximum_sum)}."
            ],
            parameters=diagnostics,
            confidence=0,
        )

    answer = f"{count} {maximum_sum}"
    code = (
        "with open('sequence.txt', encoding='utf-8-sig') as source:\\n"
        "    values = [int(token) for line in source for token in line.split()]\\n"
        "minimum = min(values)\\n"
        "matches = [values[i] + values[i + 1] for i in range(len(values) - 1)\\n"
        "           if (values[i] % 181) * (values[i + 1] % 181) == minimum]\\n"
        "print(len(matches), max(matches))"
    )
    raw = source_path.read_text(encoding="utf-8-sig")
    code_ok, code_detail = verify_code(
        code, answer, input_files={"sequence.txt": raw}, timeout_seconds=5.0
    )
    return Solution(
        17,
        "sequence_file",
        "adjacent_pair_remainder_product",
        "solved" if code_ok else "error",
        answer,
        {
            **diagnostics,
            "divisor": divisor,
            "formula": "(a[i] % 181) * (a[i+1] % 181) == min(sequence)",
            "independent_answer": answer,
        },
        [
            f"Прочитано элементов: {len(values)}; минимум последовательности: {independent_minimum}.",
            "Для каждой пары соседних элементов вычислено произведение двух остатков от деления на 181.",
            f"Условию соответствуют {count} пар; максимальная сумма элементов пары: {maximum_sum}.",
            f"Ответ записан как два числа: {answer}.",
        ],
        [
            "(a[i] % 181) * (a[i+1] % 181) == min(sequence)",
            "Перебираются только соседние элементы, O(N) времени.",
        ],
        code,
        [
            f"Альтернатива a[i]*a[i+1] == min*181: {alt_a['count']} пар, max sum={alt_a['maximum_sum']}.",
            f"Альтернатива a[i]*a[i+1]*181 == min: {alt_b['count']} пар, max sum={alt_b['maximum_sum']}.",
            f"Независимый индексный перебор: {count} пар, max sum={maximum_sum}.",
            f"Codegen-exec: {code_detail}",
        ],
        warnings=[] if code_ok else ["Сгенерированный код не воспроизвёл вычисление."],
        confidence=98 if code_ok else 0,
        why_algorithm="Однопроходная проверка каждого соседнего окна; затем независимая прямая проверка.",
        code_verified=code_ok,
    )



def solve_task17_sequence_file(
    path: str | Path,
    condition: WindowCondition,
    encoding: str = "utf-8-sig",
) -> Solution:
    """Решает параметризованный файловый подтип №17 с условием на сумму соседнего окна."""
    stats = analyze_windows(iter_integers(path, encoding), condition)
    code = (
        f"path = {str(path)!r}\n"
        f"size = {condition.size}\n"
        f"divisor = {condition.divisor}\n"
        f"remainder = {condition.remainder}\n"
        "from collections import deque\n"
        "window = deque(maxlen=size)\n"
        "count = 0\n"
        "maximum = minimum = None\n"
        "with open(path, encoding='utf-8-sig') as source:\n"
        "    for line in source:\n"
        "        for token in line.split():\n"
        "            window.append(int(token))\n"
        "            if len(window) == size:\n"
        "                total = sum(window)\n"
        "                if total % divisor == remainder:\n"
        "                    count += 1\n"
        "                    maximum = total if maximum is None else max(maximum, total)\n"
        "                    minimum = total if minimum is None else min(minimum, total)\n"
        "print(count, maximum, minimum)"
    )
    return Solution(
        17, "sequence_file", "adjacent_window_sum_filter", "solved",
        stats.count,
        {"window_size": condition.size, "divisor": condition.divisor,
         "remainder": condition.remainder, "maximum_sum": stats.maximum_sum,
         "minimum_sum": stats.minimum_sum},
        [f"Потоково обработаны соседние окна длины {condition.size}.",
         f"Подходящих окон: {stats.count}.",
         f"Максимальная сумма: {stats.maximum_sum}; минимальная сумма: {stats.minimum_sum}."],
        ["sum(window) % divisor = remainder", "O(N) времени, O(window_size) памяти"],
        code,
        ["Файл читается последовательно; вся последовательность не загружается в память."],
        ["Размер окна и условие делимости должны быть извлечены из текста задания.",
         "Это параметризованный helper, не универсальный решатель №17."],
        confidence=85,
        why_algorithm="Скользящее окно позволяет обрабатывать соседние пары/тройки в один проход.",
    )
