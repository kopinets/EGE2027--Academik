"""Параметризованные подтипы задания №26: целочисленная обработка."""

from __future__ import annotations

from collections import Counter, defaultdict
from math import gcd
from pathlib import Path
import re
from typing import Any, Iterable, Mapping

from .model import Solution

SUPPORTED_CONDITIONS = frozenset({
    "pairs_sum_divisible", "pairs_diff_leq", "triples_product_divisible",
    "max_sum_two", "pairs_first_gt_second", "count_above_average",
})


def load_task26_file(filepath: str | Path) -> list[int]:
    """TXT: первый токен N, затем ровно N целых чисел, разделённых пробелами."""
    tokens = Path(filepath).read_text(encoding="utf-8-sig").split()
    if not tokens:
        raise ValueError("Файл задания №26 пуст.")
    try:
        n = int(tokens[0])
    except ValueError as exc:
        raise ValueError("Первый токен должен содержать N — количество чисел.") from exc
    if not 1 <= n <= 1_000_000:
        raise ValueError("Ожидается 1 ≤ N ≤ 1 000 000.")
    if len(tokens) != n + 1:
        raise ValueError(f"В заголовке N={n}, после него найдено {len(tokens)-1} чисел.")
    try:
        return [int(token) for token in tokens[1:]]
    except ValueError as exc:
        raise ValueError("После N должны находиться только целые числа.") from exc


def _parameter(text: str, pattern: str, name: str) -> int:
    match = re.search(pattern, text)
    if not match:
        raise ValueError(f"В условии не найдено числовое значение параметра {name}.")
    value = int(match.group(1))
    if name == "D":
        if value < 0:
            raise ValueError("Параметр D не может быть отрицательным.")
    elif value <= 0:
        raise ValueError(f"Параметр {name} должен быть положительным.")
    return value


def parse_task26_condition(text: str) -> tuple[str, dict[str, Any]]:
    """Определяет ровно один известный шаблон; не угадывает отсутствующие K/D."""
    value = " ".join(text.lower().replace("ё", "е").split())

    if any(x in value for x in ("троек", "тройки", "трех")) and "произвед" in value:
        if not any(x in value for x in ("кратно", "делится", "делим")):
            raise ValueError("Для троек требуется условие делимости произведения.")
        k = _parameter(value, r"(?:кратно|делится\s+на|делим\w*\s+на)\s*(?:число\s*)?(\d+)", "K")
        return "triples_product_divisible", {"divisor": k}

    if "пар" in value and "сумм" in value and any(x in value for x in ("делится на", "кратно", "кратна")):
        k = _parameter(value, r"(?:делится\s+на|кратно|кратна|кратное)\s*(?:число\s*)?(\d+)", "K")
        return "pairs_sum_divisible", {"divisor": k}

    if any(x in value for x in ("первый элемент больше второго", "первое число больше второго", "первый больше второго")):
        return "pairs_first_gt_second", {}

    if "элемент" in value and any(x in value for x in ("среднего арифметического", "среднего значения")) and any(
        x in value for x in ("больш", "превыша")
    ):
        return "count_above_average", {}

    if any(x in value for x in ("максимальн", "минимальн")) and "сумм" in value:
        if not any(x in value for x in ("двух", "2 элементов", "двух элементов", "пары")):
            raise ValueError("Для экстремальной суммы нужно явно указать пару из двух элементов.")
        params: dict[str, Any] = {"objective": "min" if "минимальн" in value else "max"}
        d = re.search(
            r"разност\w*[^.]{0,80}?(?:не\s+превышает|не\s+более|<=|≤)\s*(\d+)", value
        )
        if d:
            params["max_difference"] = int(d.group(1))
        return "max_sum_two", params

    if "пар" in value and "разност" in value and any(x in value for x in ("не превышает", "не более", "<=", "≤")):
        d = _parameter(value, r"(?:не\s+превышает|не\s+более|<=|≤)\s*(\d+)", "D")
        return "pairs_diff_leq", {"max_difference": d}

    raise ValueError(
        "Подтип №26 не распознан однозначно. Поддерживаются: пары по сумме/K, "
        "пары по разности/D, тройки по произведению/K, экстремальная сумма пары, "
        "инверсии и элементы выше среднего."
    )


def _pairs_sum_mod(values: list[int], k: int) -> int:
    if k <= 0:
        raise ValueError("K должен быть положительным.")
    seen: Counter[int] = Counter()
    total = 0
    for value in values:
        r = value % k
        total += seen[(-r) % k]
        seen[r] += 1
    return total


def _pairs_diff(values: list[int], d: int) -> int:
    if d < 0:
        raise ValueError("D не может быть отрицательным.")
    a = sorted(values)
    right = total = 0
    for left, value in enumerate(a):
        right = max(right, left + 1)
        while right < len(a) and a[right] - value <= d:
            right += 1
        total += right - left - 1
    return total


def _triples_product_mod(values: list[int], k: int) -> int:
    """Считает тройки по состояниям gcd(product, K), без O(N³) перебора."""
    if k <= 0:
        raise ValueError("K должен быть положительным.")
    singles: dict[int, int] = defaultdict(int)
    pairs: dict[int, int] = defaultdict(int)
    total = 0
    for value in values:
        g = gcd(abs(value), k)
        total += sum(count for pair_g, count in pairs.items() if pair_g * g % k == 0)
        additions: dict[int, int] = defaultdict(int)
        for single_g, count in singles.items():
            additions[gcd(single_g * g, k)] += count
        for pair_g, count in additions.items():
            pairs[pair_g] += count
        singles[g] += 1
    return total


def _inversions(values: list[int]) -> int:
    """Количество индексов i<j с values[i]>values[j], через merge-sort."""
    a = list(values)
    temp = [0] * len(a)

    def visit(lo: int, hi: int) -> int:
        if hi - lo <= 1:
            return 0
        mid = (lo + hi) // 2
        count = visit(lo, mid) + visit(mid, hi)
        i, j, out = lo, mid, lo
        while i < mid and j < hi:
            if a[i] <= a[j]:
                temp[out] = a[i]
                i += 1
            else:
                temp[out] = a[j]
                j += 1
                count += mid - i
            out += 1
        while i < mid:
            temp[out] = a[i]
            i += 1
            out += 1
        while j < hi:
            temp[out] = a[j]
            j += 1
            out += 1
        a[lo:hi] = temp[lo:hi]
        return count

    return visit(0, len(a))


def _extreme_pair_sum(values: list[int], params: Mapping[str, Any]) -> int | None:
    if len(values) < 2:
        raise ValueError("Для выбора пары требуется не менее двух чисел.")
    objective = str(params.get("objective", "max")).lower()
    if objective not in {"min", "max"}:
        raise ValueError("objective должен быть 'min' или 'max'.")
    a = sorted(values)
    d = params.get("max_difference")
    if d is None:
        return sum(a[:2] if objective == "min" else a[-2:])
    d = int(d)
    if d < 0:
        raise ValueError("D не может быть отрицательным.")
    sums = [a[i-1] + a[i] for i in range(1, len(a)) if a[i] - a[i-1] <= d]
    if not sums:
        return None
    return min(sums) if objective == "min" else max(sums)


def _brute(values: list[int], kind: str, params: Mapping[str, Any]) -> int | None:
    n = len(values)
    if kind == "pairs_sum_divisible":
        k = int(params["divisor"])
        return sum((values[i] + values[j]) % k == 0 for i in range(n) for j in range(i+1, n))
    if kind == "pairs_diff_leq":
        d = int(params["max_difference"])
        return sum(abs(values[i] - values[j]) <= d for i in range(n) for j in range(i+1, n))
    if kind == "triples_product_divisible":
        k = int(params["divisor"])
        return sum(values[i] * values[j] * values[m] % k == 0
                   for i in range(n) for j in range(i+1, n) for m in range(j+1, n))
    if kind == "max_sum_two":
        d = params.get("max_difference")
        sums = [values[i]+values[j] for i in range(n) for j in range(i+1, n)
                if d is None or abs(values[i]-values[j]) <= int(d)]
        if not sums:
            return None
        return min(sums) if params.get("objective") == "min" else max(sums)
    if kind == "pairs_first_gt_second":
        return sum(values[i] > values[j] for i in range(n) for j in range(i+1, n))
    if kind == "count_above_average":
        total = sum(values)
        return sum(value * n > total for value in values)
    raise ValueError(f"Неизвестный тип условия: {kind!r}")


def verify_task26_integer_bruteforce(
    numbers: Iterable[int], condition_type: str, params: Mapping[str, Any], expected_answer: int | None
) -> bool:
    """Независимый полный перебор на N≤100."""
    values = list(numbers)
    if len(values) > 100:
        raise ValueError("Полный перебор разрешён только при N≤100.")
    return _brute(values, condition_type, params) == expected_answer


def solve_task26_integer(
    numbers: Iterable[int], condition_type: str, params: Mapping[str, Any] | None = None
) -> Solution:
    values = [int(x) for x in numbers]
    p: dict[str, Any] = dict(params or {})
    if not values:
        raise ValueError("Последовательность чисел пуста.")
    if condition_type not in SUPPORTED_CONDITIONS:
        raise ValueError(f"Неподдерживаемый тип условия: {condition_type!r}")

    if condition_type == "pairs_sum_divisible":
        answer = _pairs_sum_mod(values, int(p.get("divisor", 0)))
        explanation = "Один проход по остаткам: пара учитывается по дополнению до нуля modulo K."
        complexity = "O(N) по времени в среднем."
    elif condition_type == "pairs_diff_leq":
        answer = _pairs_diff(values, int(p.get("max_difference", -1)))
        explanation = "Сортировка и два указателя считают пары с разностью ≤ D."
        complexity = "O(N log N) по времени."
    elif condition_type == "triples_product_divisible":
        answer = _triples_product_mod(values, int(p.get("divisor", 0)))
        explanation = "DP по gcd(product, K) для одиночных элементов и пар."
        complexity = "O(N·S), S — число достижимых gcd-состояний."
    elif condition_type == "max_sum_two":
        answer = _extreme_pair_sum(values, p)
        if answer is None:
            return Solution(task=26, family="integer_file_processing", operation=condition_type,
                status="contradiction", answer=None, parameters={"count": len(values), **p},
                warnings=["Нет пары, удовлетворяющей ограничению разности."], confidence=100)
        explanation = "Сортировка: выбираются крайние элементы или допустимая соседняя пара."
        complexity = "O(N log N) по времени."
    elif condition_type == "pairs_first_gt_second":
        answer = _inversions(values)
        explanation = "Подсчёт инверсий слиянием; исходный порядок последовательности сохраняется."
        complexity = "O(N log N) по времени."
    else:
        total = sum(values)
        answer = sum(value * len(values) > total for value in values)
        explanation = "Точное сравнение со средним без float: value·N > sum(numbers)."
        complexity = "O(N) по времени."

    checks = ["Прочитано ровно N целых чисел.", "Пары/тройки используют различные позиции."]
    if len(values) <= 100:
        if not verify_task26_integer_bruteforce(values, condition_type, p, answer):
            return Solution(task=26, family="integer_file_processing", operation=condition_type,
                status="error", answer=None, warnings=["Эффективный алгоритм не совпал с полным перебором."],
                checks=checks + ["Brute-force verifier: FAIL"], confidence=0)
        checks.append("Независимый полный перебор для N≤100: PASS.")
    return Solution(
        task=26, family="integer_file_processing", operation=condition_type, status="solved",
        answer=str(answer), parameters={"count": len(values), "condition_type": condition_type, **p},
        steps=[f"Количество чисел: {len(values)}.", explanation, f"Ответ: {answer}."],
        formulas=[complexity], checks=checks, confidence=100, why_algorithm=explanation,
    )


def solve_task26_integer_file(filepath: str | Path, condition_text: str) -> Solution:
    kind, params = parse_task26_condition(condition_text)
    result = solve_task26_integer(load_task26_file(filepath), kind, params)
    result.parameters["file"] = str(filepath)
    result.parameters["source_condition"] = condition_text
    return result
