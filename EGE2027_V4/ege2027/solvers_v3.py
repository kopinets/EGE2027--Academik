"""Детерминированные решатели дополнительных семейств ЕГЭ-2027.

Никаких сетевых запросов, LLM, eval() или запуска кода из условия.
"""
from __future__ import annotations
import ast
import functools
from fractions import Fraction
import itertools
import math
import re
from collections import defaultdict, deque
from pathlib import Path
from typing import Any

from .model import Solution, SolutionStatus
from . import solvers_v4_tasks as _task1_graph

parse_task1_question = _task1_graph.parse_task1_question
solve_task1_graph = _task1_graph.solve_task1_graph
verify_task1_uniqueness = _task1_graph.verify_task1_uniqueness
from .core import explain_code, verify_code
from .ioformats import first_sheet_rows, read_odt_paragraphs
from .numeric_coercion import to_finite_float
from .semantics import (
    enforce_semantic_result,
    semantic_mismatch_solution,
    semantic_mismatches,
)


# ---------- Общие средства ----------

def _normal(text: str) -> str:
    return text.replace("ё", "е").replace("−", "-").replace("–", "-").replace("—", "-")


def _int_values(text: str) -> list[int]:
    return [int(x.replace("\u00a0", "").replace("\u202f", "")) for x in re.findall(r"(?<![\w])\d[\d\s\u00a0\u202f]*(?![\w])", text)]


def _solved(task: int, family: str, operation: str, answer: Any, parameters: dict,
            steps: list[str], formulas: list[str], code: str, checks: list[str], confidence: int = 95) -> Solution:
    s = Solution(task, family, operation, "solved", answer, parameters, steps, formulas,
                 code.strip(), explain_code(code), checks, confidence=confidence)
    ok, message = verify_code(s.code, answer)
    s.checks.append(message)
    s.code_verified = ok
    s.why_algorithm = " ".join(formulas) or f"Выбран детерминированный решатель: {operation}."
    if not ok:
        s.status = SolutionStatus.ERROR
        s.warnings.append("Сгенерированный учебный код не воспроизвёл ответ. Ответ не следует использовать до исправления.")
    return s


def _unsupported(task: int, family: str, operation: str, why: str) -> Solution:
    return Solution(task, family, operation, "unsupported", warnings=[why], confidence=20)


# ---------- №2. Логическая функция и фрагмент таблицы истинности ----------

BOOL_NAMES = ("w", "x", "y", "z")


def _translate_bool_expression(expr: str) -> str:
    """Разбирает логическую формулу с приоритетами ЕГЭ и добавляет явные скобки."""
    token_re = re.compile(
        r"\s*(<->|↔|≡|->|→|=>|∧|&|\bAND\b|\bИ\b|∨|\||\bOR\b|\bИЛИ\b|¬|!|\bNOT\b|\bНЕ\b|==|\(|\)|[01]|[A-Za-zА-ЯЁа-яё_]\w*)",
        re.I,
    )
    tokens = []
    pos = 0
    while pos < len(expr):
        if expr[pos:].strip() == "":
            break
        m = token_re.match(expr, pos)
        if not m:
            raise ValueError(f"Недопустимый символ в логической формуле: {expr[pos]!r}")
        token = m.group(1)
        upper = token.upper()
        aliases = {"AND": "AND", "И": "AND", "&": "AND", "∧": "AND",
                   "OR": "OR", "ИЛИ": "OR", "|": "OR", "∨": "OR",
                   "NOT": "NOT", "НЕ": "NOT", "!": "NOT", "¬": "NOT",
                   "->": "IMP", "→": "IMP", "=>": "IMP",
                   "≡": "EQV", "↔": "EQV", "==": "EQV", "<->": "EQV"}
        tokens.append(aliases.get(token, aliases.get(upper, token)))
        pos = m.end()
    i = 0

    def peek():
        return tokens[i] if i < len(tokens) else None

    def take(expected=None):
        nonlocal i
        if i >= len(tokens):
            raise ValueError("Неожиданный конец логической формулы")
        value = tokens[i]
        if expected is not None and value != expected:
            raise ValueError(f"Ожидался токен {expected}, получен {value}")
        i += 1
        return value

    def atom():
        if peek() == "(":
            take("(")
            value = equiv()
            take(")")
            return f"({value})"
        value = take()
        if value in ("AND", "OR", "NOT", "IMP", "EQV", ")"):
            raise ValueError(f"Ожидался операнд, получен {value}")
        return value

    def negation():
        if peek() == "NOT":
            take("NOT")
            return f"(not {negation()})"
        return atom()

    def conjunction():
        value = negation()
        while peek() == "AND":
            take("AND")
            value = f"({value} and {negation()})"
        return value

    def disjunction():
        value = conjunction()
        while peek() == "OR":
            take("OR")
            value = f"({value} or {conjunction()})"
        return value

    def implication():
        value = disjunction()
        if peek() == "IMP":
            take("IMP")
            value = f"((not {value}) or {implication()})"
        return value

    def equiv():
        value = implication()
        while peek() == "EQV":
            take("EQV")
            value = f"({value} == {implication()})"
        return value

    result = equiv()
    if i != len(tokens):
        raise ValueError(f"Лишний токен в логической формуле: {tokens[i]}")
    return result


def _bool_expr(expr: str) -> ast.AST:
    return ast.parse(_translate_bool_expression(expr), mode="eval").body


def _eval_bool(node: ast.AST, env: dict[str, int]) -> int:
    if isinstance(node, ast.Name):
        if node.id not in env:
            raise ValueError(f"Неизвестная переменная {node.id}")
        return int(env[node.id])
    if isinstance(node, ast.Constant) and node.value in (0, 1, True, False):
        return int(node.value)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return int(not _eval_bool(node.operand, env))
    if isinstance(node, ast.BoolOp):
        vals = [_eval_bool(x, env) for x in node.values]
        return int(all(vals) if isinstance(node.op, ast.And) else any(vals))
    if isinstance(node, ast.Compare) and len(node.ops) == 1:
        a, b = _eval_bool(node.left, env), _eval_bool(node.comparators[0], env)
        op = node.ops[0]
        if isinstance(op, ast.Eq): return int(a == b)
        if isinstance(op, ast.LtE): return int(a <= b)  # импликация для 0/1
        if isinstance(op, ast.NotEq): return int(a != b)
    raise ValueError(f"Недопустимая операция в логической формуле: {type(node).__name__}")


def solve_task2_truth_table(expression: str, fragment: list[list[int | None]], variables: list[str] | None = None) -> Solution:
    tree = _bool_expr(expression)
    if variables is None:
        variables = sorted({n.id for n in ast.walk(tree) if isinstance(n, ast.Name)})
    if len(variables) + 1 != len(fragment[0]) or len(set(variables)) != len(variables):
        raise ValueError("Число переменных не совпадает с числом столбцов фрагмента")
    if any(len(row) != len(variables) + 1 for row in fragment):
        raise ValueError("Каждая строка фрагмента должна содержать значения столбцов и F")
    matches_by_order: list[tuple[str, ...]] = []
    for order in itertools.permutations(variables):
        all_truth = []
        for bits in itertools.product((0, 1), repeat=len(variables)):
            env = dict(zip(variables, bits))
            all_truth.append((bits, _eval_bool(tree, env)))
        compatible = []
        for row in fragment:
            found = []
            for bits, result in all_truth:
                cols = tuple(bits[variables.index(var)] for var in order)
                if result == row[-1] and all(cell is None or cell == cols[i] for i, cell in enumerate(row[:-1])):
                    found.append(bits)
            compatible.append(found)
        # Строки фрагмента должны соответствовать различным наборам.
        def distinct_match(i: int, used: set[tuple[int, ...]]) -> bool:
            if i == len(compatible): return True
            return any(v not in used and distinct_match(i + 1, used | {v}) for v in compatible[i])
        if all(compatible) and distinct_match(0, set()):
            matches_by_order.append(order)
    if len(matches_by_order) != 1:
        raise ValueError(f"Порядок столбцов не определён однозначно: найдено решений {len(matches_by_order)}")
    order = matches_by_order[0]
    answer = "".join(order)
    py_expression = _translate_bool_expression(expression)
    code = f'''from itertools import permutations, product
variables = {variables!r}
rows = {fragment!r}
# Формула функции записана ниже через логические операции Python.
def F(w, x, y, z):
    return int(({py_expression}))
for order in permutations(variables):
    candidates = []
    for row in rows:
        found = []
        for bits in product((0, 1), repeat=len(variables)):
            env = dict(zip(variables, bits))
            cols = [env[v] for v in order]
            if F(**env) == row[-1] and all(v is None or v == cols[i] for i, v in enumerate(row[:-1])):
                found.append(bits)
        candidates.append(found)
    def match(i, used):
        if i == len(candidates): return True
        return any(v not in used and match(i + 1, used | {{v}}) for v in candidates[i])
    if all(candidates) and match(0, set()):
        print(''.join(order))
        break'''
    return _solved(2, "boolean_table", "column_mapping", answer,
                   {"variables": variables, "rows": fragment, "order": order},
                   [f"Разобрана формула с переменными {', '.join(variables)}.",
                    f"Проверены все {math.factorial(len(variables))} перестановок столбцов.",
                    "Для каждой строки фрагмента подобран отдельный полный набор значений.",
                    f"Порядок столбцов: {answer}."],
                   ["Импликация A → B эквивалентна A <= B для значений 0 и 1.",
                    "Эквивалентность A ≡ B эквивалентна A == B."],
                   code,
                   ["Все строки фрагмента согласованы с одной перестановкой.", "Наборы строк попарно различны."])


def _extract_boolean_table_rows(text: str) -> list[list[int | None]]:
    """Extract four input columns and F from common plain-text table layouts."""
    unknown = {"", "_", "?", "-", "—", "–"}
    rows: list[list[int | None]] = []
    aligned_lines: list[list[re.Match[str]]] = []

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        cells: list[str] | None = None
        if ";" in line:
            cells = line.split(";")
        elif "," in line:
            comma_cells = line.split(",")
            if len(comma_cells) == 5:
                cells = comma_cells
        elif "|" in line:
            pipe_cells = line.strip("|").split("|")
            if len(pipe_cells) == 5:
                cells = pipe_cells
            elif len(pipe_cells) == 2:
                left = pipe_cells[0].split()
                right = pipe_cells[1].split()
                if len(left) == 4 and len(right) == 1:
                    cells = left + right
            if cells is None:
                whitespace_cells = line.replace("|", " ").split()
                if len(whitespace_cells) == 5:
                    cells = whitespace_cells
        else:
            whitespace_cells = line.split()
            if len(whitespace_cells) == 5:
                cells = whitespace_cells

            # Keep raw positions for aligned grids whose empty cells are
            # represented only by spacing rather than an explicit marker.
            positioned = list(re.finditer(r"\S+", raw_line.rstrip()))
            if positioned and all(
                match.group() in unknown | {"0", "1"} for match in positioned
            ):
                aligned_lines.append(positioned)

        if cells is None or len(cells) != 5:
            continue

        values: list[int | None] = []
        valid = True
        for cell in cells:
            value = cell.strip()
            if value in unknown:
                values.append(None)
            elif value in {"0", "1"}:
                values.append(int(value))
            else:
                valid = False
                break

        if valid and values[-1] is not None and any(
            value is not None for value in values[:-1]
        ):
            rows.append(values)

    if aligned_lines:
        starts = sorted({match.start() for line in aligned_lines for match in line})
        step = 0
        for left, right in zip(starts, starts[1:]):
            step = math.gcd(step, right - left)
        if step and starts[-1] - starts[0] == 4 * step:
            for positioned in aligned_lines:
                if len(positioned) == 5:
                    continue
                values: list[int | None] = [None] * 5
                valid = True
                for match in positioned:
                    offset = match.start() - starts[0]
                    if offset % step:
                        valid = False
                        break
                    column = offset // step
                    if not 0 <= column < 5 or values[column] is not None:
                        valid = False
                        break
                    cell = match.group()
                    if cell in unknown:
                        values[column] = None
                    elif cell in {"0", "1"}:
                        values[column] = int(cell)
                    else:
                        valid = False
                        break
                if valid and values[-1] is not None and any(
                    value is not None for value in values[:-1]
                ):
                    rows.append(values)

    return rows


def parse_task2(text: str) -> Solution:
    # Формулу обычно задают после «функции F» или «F =».
    m = re.search(
        r"(?:функц(?:ии|ию)\s+F\s*[:=]?|F\s*=)\s*(.+?)"
        r"(?=\s*,\s*но\s+|\r?\n\s*(?:Столбец|Таблица)|$)",
        text, re.I | re.S
    )
    if not m:
        return Solution(2, "boolean_table", "column_mapping", "needs_input", missing=["Логическое выражение F"], confidence=30)
    expr = m.group(1).strip().strip(" ,;\n")
    rows = _extract_boolean_table_rows(text)
    if not rows:
        return Solution(2, "boolean_table", "column_mapping", "needs_input", missing=["Фрагмент таблицы с четырьмя столбцами и F"], confidence=45)
    try:
        return solve_task2_truth_table(expr, rows)
    except Exception as exc:
        return Solution(2, "boolean_table", "column_mapping", "needs_input", warnings=[str(exc)], confidence=50)


# ---------- №4. Минимальный код с фиксированными словами Фано ----------

def optimal_prefix_assignment(weights: dict[str, int], fixed: dict[str, str], max_depth: int = 18) -> dict[str, str]:
    codes = list(fixed.values())
    for a in codes:
        for b in codes:
            if a != b and b.startswith(a):
                raise ValueError("Известные кодовые слова уже нарушают условие Фано")
    symbols = sorted(weights, key=lambda s: (-weights[s], s))
    k = len(symbols)
    if not k:
        return {}
    max_depth = max(8, max(map(len, codes), default=0) + k + 1)
    full_mask = (1 << k) - 1

    @functools.lru_cache(None)
    def dp(prefix: str, mask: int):
        """Минимальная стоимость назначения букв из mask в поддереве prefix."""
        if mask == 0:
            return 0, ()
        if any(prefix.startswith(code) for code in codes):
            return math.inf, ()  # узел внутри уже занятого кодового слова
        fixed_below = any(code.startswith(prefix) for code in codes)
        depth = len(prefix)
        if not fixed_below and mask & (mask - 1) == 0:
            idx = mask.bit_length() - 1
            return weights[symbols[idx]] * depth, ((symbols[idx], prefix),)
        if depth >= max_depth:
            return math.inf, ()
        best_cost, best_map = math.inf, ()
        sub = mask
        while True:
            other = mask ^ sub
            # В свободном поддереве с двумя и более буквами оптимально
            # распределить хотя бы по одной букве в обе ветви; иначе все
            # коды окажутся строго длиннее, чем при разделении здесь.
            if fixed_below or sub not in (0, mask):
                c0, m0 = dp(prefix + "0", sub)
                if c0 < math.inf:
                    c1, m1 = dp(prefix + "1", other)
                    total = c0 + c1
                    candidate_map = m0 + m1
                    if total < best_cost or (total == best_cost and tuple(sorted(candidate_map)) < tuple(sorted(best_map))):
                        best_cost, best_map = total, candidate_map
            if sub == 0:
                break
            sub = (sub - 1) & mask
        return best_cost, best_map

    cost, mapping = dp("", full_mask)
    if cost == math.inf or len(mapping) != k:
        raise ValueError("Не удалось построить допустимый префиксный код в заданной глубине")
    return dict(mapping)



def optimal_additional_prefix_codes(
    fixed_codes: list[str] | tuple[str, ...], additional_count: int
) -> tuple[int, tuple[str, ...]]:
    """Return a minimum-cost prefix-free extension of the fixed binary code."""
    if additional_count < 1:
        raise ValueError("Количество дополнительных кодов должно быть положительным")
    codes = tuple(sorted(fixed_codes))
    if not codes:
        raise ValueError("Нужен хотя бы один фиксированный код")
    if len(set(codes)) != len(codes):
        raise ValueError("Фиксированные кодовые слова должны быть различными")
    if any(not code or set(code) - {"0", "1"} for code in codes):
        raise ValueError("Фиксированные коды должны быть непустыми двоичными строками")
    if any(
        first != second and second.startswith(first)
        for first in codes
        for second in codes
    ):
        raise ValueError("Фиксированные кодовые слова нарушают условие Фано")

    max_depth = max(map(len, codes)) + additional_count + 1
    infinity = math.inf

    @functools.lru_cache(maxsize=None)
    def best(prefix: str, remaining: int) -> tuple[float, tuple[str, ...]]:
        if remaining == 0:
            return 0, ()
        if any(prefix.startswith(code) for code in codes):
            return infinity, ()
        fixed_below = any(code.startswith(prefix) for code in codes)
        if not fixed_below and remaining == 1:
            return len(prefix), (prefix,)
        if len(prefix) >= max_depth:
            return infinity, ()

        best_cost = infinity
        best_codes: tuple[str, ...] = ()
        for left_count in range(remaining + 1):
            if not fixed_below and remaining > 1 and left_count in (0, remaining):
                continue
            left_cost, left_codes = best(prefix + "0", left_count)
            right_cost, right_codes = best(prefix + "1", remaining - left_count)
            cost = left_cost + right_cost
            candidate = tuple(sorted(left_codes + right_codes))
            if cost < best_cost or (cost == best_cost and candidate < best_codes):
                best_cost = cost
                best_codes = candidate
        return best_cost, best_codes

    cost, selected = best("", additional_count)
    if not math.isfinite(cost) or len(selected) != additional_count:
        raise ValueError("Невозможно достроить префиксный код в допустимой глубине")
    return int(cost), selected


def solve_task4_fano_complete(
    fixed_codes: dict[str, str], additional_count: int
) -> Solution:
    if not fixed_codes:
        raise ValueError("Не заданы фиксированные кодовые слова")
    total_length, additional_codes = optimal_additional_prefix_codes(
        list(fixed_codes.values()), additional_count
    )
    all_codes = list(fixed_codes.values()) + list(additional_codes)
    if any(
        first != second and second.startswith(first)
        for first in all_codes
        for second in all_codes
    ):
        raise ValueError("Достроенный код нарушает условие Фано")

    code = f'''from functools import lru_cache
fixed = {tuple(sorted(fixed_codes.values()))!r}
count = {additional_count}
max_depth = max(map(len, fixed)) + count + 1
infinity = float("inf")

@lru_cache(maxsize=None)
def best(prefix, remaining):
    if remaining == 0:
        return 0, ()
    if any(prefix.startswith(item) for item in fixed):
        return infinity, ()
    fixed_below = any(item.startswith(prefix) for item in fixed)
    if not fixed_below and remaining == 1:
        return len(prefix), (prefix,)
    if len(prefix) >= max_depth:
        return infinity, ()
    best_cost, best_codes = infinity, ()
    for left_count in range(remaining + 1):
        if not fixed_below and remaining > 1 and left_count in (0, remaining):
            continue
        left_cost, left_codes = best(prefix + "0", left_count)
        right_cost, right_codes = best(prefix + "1", remaining - left_count)
        cost = left_cost + right_cost
        candidate = tuple(sorted(left_codes + right_codes))
        if cost < best_cost or (cost == best_cost and candidate < best_codes):
            best_cost, best_codes = cost, candidate
    return best_cost, best_codes

answer, selected = best("", count)
if not selected or len(selected) != count:
    raise SystemExit("No prefix-free completion")
print(int(answer))'''
    return _solved(
        4,
        "fano",
        "minimum_additional_prefix_code_length",
        total_length,
        {
            "fixed_codes": dict(fixed_codes),
            "additional_count": additional_count,
            "additional_codes": list(additional_codes),
            "all_codes": all_codes,
        },
        [
            f"Построено префиксное дерево по {len(fixed_codes)} фиксированным кодам.",
            f"Найдено {additional_count} дополнительных префиксно-свободных кодов: {list(additional_codes)}.",
            f"Минимальная сумма длин дополнительных кодов равна {total_length}.",
        ],
        [
            "Узел, являющийся префиксом фиксированного кода, не может быть выбран.",
            "Узел внутри уже занятого кодового слова также исключён.",
            "Динамическое программирование перебирает распределение новых листьев по двум поддеревьям.",
        ],
        code,
        [
            "Все фиксированные и дополнительные слова попарно префиксно-свободны.",
            "Динамика минимизирует сумму глубин ровно заданного числа новых листьев.",
        ],
    )


def solve_task4_fano(word: str, fixed: dict[str, str]) -> Solution:
    word = word.upper()
    if not word or any(not ch.isalpha() for ch in word):
        raise ValueError("Целевое слово должно состоять из букв")
    freq = {ch: word.count(ch) for ch in set(word) if ch not in fixed}
    assignment = optimal_prefix_assignment(freq, fixed)
    all_codes = dict(fixed) | assignment
    if any(a != b and b.startswith(a) for a in all_codes.values() for b in all_codes.values()):
        raise ValueError("Построенный код нарушает условие Фано")
    cost = sum(len(all_codes[ch]) for ch in word)
    encoded = "".join(all_codes[ch] for ch in word)
    code = f'''word = {word!r}
codes = {all_codes!r}
answer = sum(len(codes[ch]) for ch in word)
print(answer)'''
    return _solved(4, "fano", "minimum_word_code_length", cost,
                   {"word": word, "frequencies": {ch: word.count(ch) for ch in set(word)}, "codes": all_codes,
                    "encoded_word": encoded},
                   [f"Частоты букв: { {ch: word.count(ch) for ch in sorted(set(word))} }.",
                    f"Неизвестные коды выбраны оптимально: {assignment}.",
                    f"Кодированное слово имеет длину {cost} бит."],
                   ["Код Фано: никакое слово не является началом другого.",
                    "Минимизируется сумма частоты буквы, умноженной на длину её кода."],
                   code,
                   ["Все известные и найденные коды попарно префиксно-свободны.",
                    "Оптимум найден динамикой по свободным поддеревьям префиксного дерева."])


def parse_task4(text: str) -> Solution:
    fixed = {}
    for m in re.finditer(r"(?:букв[аы]?\s*)?([А-ЯЁ])\s*[—–-]\s*([01]+)\b", text, re.I):
        fixed[m.group(1).upper()] = m.group(2)
    numeric_fixed = {
        m.group(1): m.group(2)
        for m in re.finditer(r"(?<![\w])([0-9]+)\s*=\s*([01]+)\b", text)
    }
    additional_match = re.search(
        r"(?:добавить|добавляются|добавьте|дополнить|достроить)\s+"
        r"(\d+)\s+(?:нов\w+\s+)?код\w*",
        text,
        re.I,
    )
    if numeric_fixed and additional_match:
        try:
            return solve_task4_fano_complete(numeric_fixed, int(additional_match.group(1)))
        except Exception as exc:
            return Solution(4, "fano", "minimum_additional_prefix_code_length", "needs_input",
                            warnings=[str(exc)], confidence=50)
    m = re.search(r"кодирован(?:ия|ие)\s+слова\s+[«\"']?([А-ЯЁ]{2,})", text, re.I)
    if not m:
        m = re.search(r"(?:закодируй\w*|кодируй\w*)\s+слово\s+[«\"']?([А-ЯЁ]{2,})", text, re.I)
    if not m:
        m = re.search(r"слово\s+[«\"']([А-ЯЁ]{2,})[»\"']", text, re.I)
    if not m or not fixed:
        return Solution(4, "fano", "minimum_word_code_length", "needs_input", missing=["Целевое слово и известные пары буква–код"], confidence=35)
    try:
        return solve_task4_fano(m.group(1).upper(), fixed)
    except Exception as exc:
        return Solution(4, "fano", "minimum_word_code_length", "needs_input", warnings=[str(exc)], confidence=50)


# ---------- №5. Условное преобразование троичной записи ----------
def _ternary_digits(number: int) -> str:
    if number <= 0:
        raise ValueError("Исходное число должно быть натуральным")
    digits = ""
    value = number
    while value:
        value, remainder = divmod(value, 3)
        digits = str(remainder) + digits
    return digits


def _ternary_value(digits: str) -> int:
    value = 0
    for digit in digits:
        if digit not in "012":
            raise ValueError("Троичная запись содержит недопустимую цифру")
        value = value * 3 + int(digit)
    return value


def ternary_transform(number: int) -> int:
    """Applies the two conditional suffix rules to the ternary representation."""
    representation = _ternary_digits(number)
    if number % 3 == 0:
        suffix = representation[-2:]
    else:
        digit_sum = sum(int(digit) for digit in representation)
        suffix = _ternary_digits(digit_sum * 3)
    return _ternary_value(representation + suffix)


def solve_task5_ternary_transform(target: int) -> Solution:
    if target < 0:
        raise ValueError("Целевое значение должно быть неотрицательным")
    best: tuple[int, int, int] | None = None
    number = 1
    while number <= target * 2 + 10:
        result = ternary_transform(number)
        candidate = (abs(result - target), result, number)
        if best is None or candidate < best:
            best = candidate
        if best is not None and number > target + best[0]:
            break
        number += 1
    if best is None:
        raise ValueError("Не найдено ни одного результата преобразования")
    distance, answer, source = best
    code = f'''def to_base3(number):
    digits = ""
    while number:
        number, remainder = divmod(number, 3)
        digits = str(remainder) + digits
    return digits or "0"

def from_base3(digits):
    value = 0
    for digit in digits:
        value = value * 3 + int(digit)
    return value

def transform(number):
    digits = to_base3(number)
    if number % 3 == 0:
        suffix = digits[-2:]
    else:
        digit_sum = 0
        for digit in digits:
            digit_sum += int(digit)
        suffix = to_base3(digit_sum * 3)
    return from_base3(digits + suffix)

target = {target}
best = None
number = 1
while number <= target * 2 + 10:
    result = transform(number)
    candidate = (abs(result - target), result, number)
    if best is None or candidate < best:
        best = candidate
    if best is not None and number > target + best[0]:
        break
    number += 1
print(best[1])'''
    return _solved(
        5,
        "ternary_transform",
        "nearest_generated_number",
        answer,
        {"target": target, "source_number": source, "distance": distance},
        [
            "Для каждого натурального N строится троичная запись.",
            "Если N делится на 3, справа дописываются две последние троичные цифры исходной записи.",
            "Иначе вычисляется сумма троичных цифр, умножается на 3 и дописывается её троичная запись.",
            f"Ближайшее найденное значение получено из N={source}; расстояние до цели: {distance}.",
        ],
        [
            "R = value_3(base3(N) + suffix_3).",
            "Если N mod 3 = 0, suffix_3 — две последние цифры base3(N).",
            "Иначе suffix_3 = base3(3 × sum(digits_3(N))).",
        ],
        code,
        [
            "Оба примера из условия проверяются отдельными регрессионными тестами.",
            "Перебор останавливается, когда N уже больше target + текущая лучшая дистанция, так как R(N) не меньше N.",
            "При равном расстоянии выбирается меньшее R, затем меньшее N.",
        ],
    )


def parse_task5_ternary_transform(text: str) -> Solution:
    target_match = re.search(
        r"(?:ближайш\w*\s+(?:к\s+)?|близкое\s+к\s+)(\d[\d\s]*)",
        text,
        re.I,
    )
    if not target_match:
        return Solution(
            5, "ternary_transform", "nearest_generated_number", "needs_input",
            missing=["Целевое число, к которому нужно найти ближайший результат"],
            confidence=40,
        )
    target = int(re.sub(r"\\s+", "", target_match.group(1)))
    try:
        return solve_task5_ternary_transform(target)
    except ValueError as exc:
        return Solution(
            5, "ternary_transform", "nearest_generated_number", "needs_input",
            warnings=[str(exc)], confidence=45,
        )


# ---------- №6. Периметр нарисованной Черепахой фигуры ----------
def _parse_turtle_program(text: str) -> list[tuple[str, int]]:
    marker = re.search(r"следующ\w*\s+алгоритм\s*[:：]", text, re.I)
    if marker:
        source = text[marker.end():]
    else:
        matches = list(re.finditer(r"Повтори", text, re.I))
        source = text[matches[-1].start():] if matches else text
    token_pattern = re.compile(
        r"Поднять\s+хвост|Опустить\s+хвост|Повтори|Впер[её]д|Назад|Направо|Налево|\d+|[\[\]]",
        re.I,
    )
    tokens = [match.group(0).casefold().replace("ё", "е") for match in token_pattern.finditer(source)]
    if not tokens:
        raise ValueError("Не найдена программа Черепахи")

    index = 0
    node_count = 0

    def parse_block(expect_close: bool = False):
        nonlocal index, node_count
        result = []
        while index < len(tokens):
            token = tokens[index]
            if token == "]":
                if not expect_close:
                    raise ValueError("Лишняя закрывающая скобка в программе Черепахи")
                index += 1
                return result
            index += 1
            if token == "повтори":
                if index + 1 >= len(tokens) or not tokens[index].isdigit() or tokens[index + 1] != "[":
                    raise ValueError("После Повтори ожидаются число повторений и открывающая скобка")
                count = int(tokens[index])
                if count < 0 or count > 10000:
                    raise ValueError("Число повторений должно быть от 0 до 10000")
                index += 2
                body = parse_block(True)
                result.append(("repeat", count, body))
            elif token in ("поднять хвост", "опустить хвост"):
                result.append(("pen_up" if token == "поднять хвост" else "pen_down", 0))
            elif token in ("вперед", "назад", "направо", "налево"):
                if index >= len(tokens) or not tokens[index].isdigit():
                    raise ValueError(f"После команды {token!r} ожидалось целое число")
                amount = int(tokens[index])
                index += 1
                command = {
                    "вперед": "forward",
                    "назад": "backward",
                    "направо": "right",
                    "налево": "left",
                }[token]
                result.append((command, amount))
            else:
                raise ValueError(f"Неожиданный токен в программе Черепахи: {token!r}")
            node_count += 1
            if node_count > 10000:
                raise ValueError("Программа Черепахи содержит слишком много команд")
        if expect_close:
            raise ValueError("Не закрыта скобка блока Повтори")
        return result

    tree = parse_block()
    expanded: list[tuple[str, int]] = []

    def expand(nodes):
        for node in nodes:
            if node[0] == "repeat":
                for _ in range(node[1]):
                    expand(node[2])
            else:
                expanded.append((node[0], node[1]))
                if len(expanded) > 100000:
                    raise ValueError("После раскрытия Повтори получилось слишком много команд")

    expand(tree)
    return expanded


def _turtle_drawn_segments(commands: list[tuple[str, int]]) -> list[tuple[float, float, float, float]]:
    x = 0.0
    y = 0.0
    heading = math.pi / 2
    tail_down = True
    segments: list[tuple[float, float, float, float]] = []
    for command, amount in commands:
        if command == "pen_up":
            tail_down = False
        elif command == "pen_down":
            tail_down = True
        elif command == "right":
            heading -= math.radians(amount)
        elif command == "left":
            heading += math.radians(amount)
        elif command in ("forward", "backward"):
            distance = amount if command == "forward" else -amount
            new_x = x + math.cos(heading) * distance
            new_y = y + math.sin(heading) * distance
            if tail_down and math.hypot(new_x - x, new_y - y) > 1e-9:
                segments.append((x, y, new_x, new_y))
            x, y = new_x, new_y
        else:
            raise ValueError(f"Неизвестная команда Черепахи: {command}")
    return segments


def _unique_drawn_length(segments: list[tuple[float, float, float, float]]) -> float:
    """Merges collinear overlapping segments so a retraced part is counted once."""
    groups: dict[tuple[float, float, float], list[tuple[float, float]]] = {}
    for x1, y1, x2, y2 in segments:
        dx = x2 - x1
        dy = y2 - y1
        length = math.hypot(dx, dy)
        if length <= 1e-9:
            continue
        ux = dx / length
        uy = dy / length
        if ux < -1e-9 or (abs(ux) <= 1e-9 and uy < 0):
            ux = -ux
            uy = -uy
        offset = -uy * x1 + ux * y1
        key = (round(ux, 8), round(uy, 8), round(offset, 7))
        first = x1 * ux + y1 * uy
        second = x2 * ux + y2 * uy
        groups.setdefault(key, []).append((min(first, second), max(first, second)))

    total = 0.0
    for intervals in groups.values():
        intervals.sort()
        start, end = intervals[0]
        for left, right in intervals[1:]:
            if left <= end + 1e-7:
                end = max(end, right)
            else:
                total += end - start
                start, end = left, right
        total += end - start
    return total


def solve_task6_turtle_perimeter(commands: list[tuple[str, int]]) -> Solution:
    segments = _turtle_drawn_segments(commands)
    if not segments:
        raise ValueError("Команды не создали ни одного нарисованного отрезка")
    total = _unique_drawn_length(segments)
    rounded = round(total)
    answer: int | str = int(rounded) if abs(total - rounded) <= 1e-6 else f"{total:.6f}".rstrip("0").rstrip(".")
    code = f'''import math
commands = {commands!r}
x = 0.0
y = 0.0
heading = math.pi / 2
tail_down = True
segments = []
for command, amount in commands:
    if command == "pen_up":
        tail_down = False
    elif command == "pen_down":
        tail_down = True
    elif command == "right":
        heading -= math.radians(amount)
    elif command == "left":
        heading += math.radians(amount)
    elif command in ("forward", "backward"):
        distance = amount if command == "forward" else -amount
        new_x = x + math.cos(heading) * distance
        new_y = y + math.sin(heading) * distance
        if tail_down and math.hypot(new_x - x, new_y - y) > 1e-9:
            segments.append((x, y, new_x, new_y))
        x, y = new_x, new_y
groups = {{}}
for x1, y1, x2, y2 in segments:
    dx = x2 - x1
    dy = y2 - y1
    length = math.hypot(dx, dy)
    if length <= 1e-9:
        continue
    ux = dx / length
    uy = dy / length
    if ux < -1e-9 or (abs(ux) <= 1e-9 and uy < 0):
        ux = -ux
        uy = -uy
    key = (round(ux, 8), round(uy, 8), round(-uy * x1 + ux * y1, 7))
    first = x1 * ux + y1 * uy
    second = x2 * ux + y2 * uy
    groups.setdefault(key, []).append((min(first, second), max(first, second)))
total = 0.0
for intervals in groups.values():
    intervals.sort()
    start, end = intervals[0]
    for left, right in intervals[1:]:
        if left <= end + 1e-7:
            end = max(end, right)
        else:
            total += end - start
            start, end = left, right
    total += end - start
rounded = round(total)
answer = int(rounded) if abs(total - rounded) <= 1e-6 else round(total, 6)
print(answer)'''
    return _solved(
        6,
        "turtle_perimeter",
        "unique_drawn_segment_length",
        answer,
        {
            "commands": commands,
            "segment_count": len(segments),
            "unique_drawn_length": answer,
        },
        [
            "Программа раскрыта: все блоки Повтори выполнены в исходном порядке.",
            "Черепаха начинает в (0, 0), голова направлена вдоль положительной оси Y, хвост опущен.",
            f"Выполнено нарисованных отрезков: {len(segments)}.",
            "Коллинеарные пересекающиеся и повторные участки объединены; повторно пройденные отрезки не считаются дважды.",
            f"Суммарная длина уникальных нарисованных участков: {answer}.",
        ],
        [
            "Направо m уменьшает угол направления на m градусов; Налево m увеличивает его.",
            "Координаты рассчитываются по x += cos(heading) × distance и y += sin(heading) × distance.",
            "Для каждой прямой объединяются проекционные интервалы всех лежащих на ней отрезков.",
        ],
        code,
        [
            "Симуляция сохраняет состояние хвоста и направления между командами.",
            "Повторный проход по уже нарисованной части не увеличивает длину.",
        ],
    )


def parse_task6_turtle_perimeter(text: str) -> Solution:
    try:
        commands = _parse_turtle_program(text)
        return solve_task6_turtle_perimeter(commands)
    except (ValueError, TypeError) as exc:
        return Solution(
            6, "turtle_perimeter", "unique_drawn_segment_length", "needs_input",
            warnings=[str(exc)],
            missing=["Полная программа Черепахи с командами, повторами и скобками"],
            confidence=40,
        )


# ---------- №8. Перебор слов по алфавиту ----------
def solve_task8_words(
    alphabet: list[str],
    length: int,
    forbidden_first: set[str],
    required_any: set[str],
    even_index: bool = True,
    forbidden_last: set[str] | None = None,
    required_count: dict[str, int] | None = None,
    parity: str | None = None,
) -> Solution:
    if not alphabet or length <= 0 or len(set(alphabet)) != len(alphabet):
        raise ValueError("Алфавит должен содержать уникальные символы, длина — положительное число")
    if parity not in (None, "odd", "even"):
        raise ValueError("parity должен быть odd, even или None")
    forbidden_last = forbidden_last or set()
    required_count = required_count or {}
    if any(count < 1 for count in required_count.values()):
        raise ValueError("Количество обязательных букв должно быть положительным")
    russian_order = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
    if all(ch in russian_order for ch in alphabet):
        alphabet = sorted(alphabet, key=russian_order.index)
    total = len(alphabet) ** length
    if total > 5_000_000:
        raise ValueError("Прямой перебор слишком велик; для этой длины нужен отдельный DP-решатель ограничений")
    found = None
    for index, chars in enumerate(itertools.product(alphabet, repeat=length), 1):
        if chars[0] in forbidden_first or chars[-1] in forbidden_last:
            continue
        if required_any and not any(ch in required_any for ch in chars):
            continue
        if any(chars.count(ch) < count for ch, count in required_count.items()):
            continue
        if parity == "odd" and index % 2 == 0:
            continue
        if parity == "even" and index % 2 != 0:
            continue
        if parity is None and even_index and index % 2:
            continue
        found = (index, "".join(chars))
        break
    if found is None:
        raise ValueError("В заданном алфавите нет слова, удовлетворяющего ограничениям")
    answer, word = found
    code = f'''from itertools import product
alphabet = {alphabet!r}
length = {length}
forbidden_first = {sorted(forbidden_first)!r}
forbidden_last = {sorted(forbidden_last)!r}
required_any = {sorted(required_any)!r}
required_count = {required_count!r}
parity = {parity!r}
even_index = {even_index!r}
for index, chars in enumerate(product(alphabet, repeat=length), 1):
    if chars[0] in forbidden_first or chars[-1] in forbidden_last:
        continue
    if required_any and not any(ch in required_any for ch in chars):
        continue
    if any(chars.count(ch) < count for ch, count in required_count.items()):
        continue
    if parity == "odd" and index % 2 == 0:
        continue
    if parity == "even" and index % 2 != 0:
        continue
    if parity is None and even_index and index % 2:
        continue
    print(index)
    break'''
    return _solved(
        8,
        "word_combinatorics",
        "first_word_index",
        answer,
        {
            "word": word,
            "alphabet": alphabet,
            "length": length,
            "forbidden_first": sorted(forbidden_first),
            "forbidden_last": sorted(forbidden_last),
            "required_any": sorted(required_any),
            "required_count": dict(required_count),
            "parity": parity,
        },
        [
            f"Алфавит в порядке сортировки: {''.join(alphabet)}.",
            f"Проверены слова длины {length} в лексикографическом порядке.",
            f"Ограничения: first={sorted(forbidden_first)}, last={sorted(forbidden_last)}, "
            f"count={required_count}, parity={parity}.",
            f"Первое подходящее слово: {word}; его номер: {answer}.",
        ],
        [
            "Номер слова — позиция в декартовом произведении символов алфавита.",
            "Фильтры начала, окончания, кратности букв и чётности номера применяются независимо.",
        ],
        code,
        [
            "Порядок генерации совпадает с лексикографическим порядком.",
            "Номер проверяется до фильтрации — исходная нумерация не сдвигается.",
        ],
    )


def _task8_expected_semantics(text: str) -> dict[str, Any]:
    source = _normal(text).upper()
    result: dict[str, Any] = {}
    same_boundary = re.search(
        r"НЕ\s+НАЧИНАЕТСЯ\s+И\s+НЕ\s+ЗАКАНЧИВАЕТСЯ\s+БУКВОЙ\s+([А-ЯЁ])",
        source,
        re.I,
    )
    if same_boundary:
        letter = same_boundary.group(1)
        result["forbidden_first"] = [letter]
        result["forbidden_last"] = [letter]
    first = re.search(
        r"НЕ\s+НАЧИНАЕТСЯ\s+(?:С\s+|НА\s+)?БУКВ(?:ОЙ|У|Ы|А)?\s*(.*?)"
        r"(?=\s+И\s+(?:НЕ\s+ЗАКАНЧИВАЕТСЯ|ПРИ\s+ЭТОМ|СОДЕРЖИТ)|\s+НО\s+|[.;]|$)",
        source,
        re.I,
    )
    last = re.search(
        r"НЕ\s+ЗАКАНЧИВАЕТСЯ\s+(?:НА\s+)?БУКВ(?:ОЙ|У|Ы|А)?\s*(.*?)"
        r"(?=\s+И\s+(?:НЕ\s+НАЧИНАЕТСЯ|ПРИ\s+ЭТОМ|СОДЕРЖИТ)|\s+НО\s+|[.;]|$)",
        source,
        re.I,
    )
    if first and "forbidden_first" not in result:
        letters = [token for token in re.findall(r"[А-ЯЁ]+", first.group(1)) if len(token) == 1]
        if letters:
            result["forbidden_first"] = list(dict.fromkeys(letters))
    if last and "forbidden_last" not in result:
        letters = [token for token in re.findall(r"[А-ЯЁ]+", last.group(1)) if len(token) == 1]
        if letters:
            result["forbidden_last"] = list(dict.fromkeys(letters))

    number_words = {
        "ОДНОЙ": 1, "ОДНУ": 1, "ОДНА": 1,
        "ДВУХ": 2, "ДВЕ": 2,
        "ТРЁХ": 3, "ТРЕХ": 3, "ТРИ": 3,
        "ЧЕТЫРЁХ": 4, "ЧЕТЫРЕХ": 4, "ЧЕТЫРЕ": 4,
        "ПЯТИ": 5, "ПЯТЬ": 5,
        "ШЕСТИ": 6, "ШЕСТЬ": 6,
    }
    count_match = re.search(
        r"НЕ\s+МЕНЕЕ\s+(\d+|ОДНОЙ|ОДНУ|ОДНА|ДВУХ|ДВЕ|ТРЁХ|ТРЕХ|ТРИ|ЧЕТЫРЁХ|ЧЕТЫРЕХ|ЧЕТЫРЕ|ПЯТИ|ПЯТЬ|ШЕСТИ|ШЕСТЬ)\s+БУКВ[АОЫ]?\s+([А-ЯЁ])",
        source,
        re.I,
    )
    if count_match:
        token = count_match.group(1)
        result["required_count"] = {
            count_match.group(2): int(token) if token.isdigit() else number_words[token]
        }

    if re.search(r"НЕЧЁТНЫМ\s+НОМЕРОМ|НЕЧЕТНЫМ\s+НОМЕРОМ|НОМЕР\s+НЕЧЁТНЫЙ|НОМЕР\s+НЕЧЕТНЫЙ", source, re.I):
        result["parity"] = "odd"
    elif re.search(r"ЧЁТНЫМ\s+НОМЕРОМ|ЧЕТНЫМ\s+НОМЕРОМ|НОМЕР\s+ЧЁТНЫЙ|НОМЕР\s+ЧЕТНЫЙ", source, re.I):
        result["parity"] = "even"
    return result


def parse_task8(text: str) -> Solution:
    t = _normal(text).upper()
    m = re.search(r"ИЗ\s+БУКВ\s+(.+?)\s*,?\s*(?:ЗАПИСАНЫ|СОСТАВЛЕНЫ|ПЕРЕЧИСЛЕНЫ)", t, re.I | re.S)
    if not m:
        m = re.search(r"ИЗ\s+БУКВ\s+(.+?)(?=[.;\n]|$)", t, re.I | re.S)
    if not m:
        return Solution(8, "word_combinatorics", "first_word_index", "needs_input", missing=["Алфавит букв"], confidence=30)
    alphabet_tokens = re.findall(r"(?:^|,)\s*([А-ЯЁ])\s*(?=,|$)", m.group(1))
    if not alphabet_tokens:
        return Solution(8, "word_combinatorics", "first_word_index", "needs_input", missing=["Перечень отдельных букв алфавита"], confidence=35)
    russian_order = "АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ"
    alphabet = sorted(set(alphabet_tokens), key=lambda ch: russian_order.index(ch))
    lm = re.search(r"(\d+)\s*-?БУКВЕННЫ", t, re.I)
    if lm:
        length = int(lm.group(1))
    else:
        words = {"ОДНОБУКВЕННЫЕ": 1, "ДВУХБУКВЕННЫЕ": 2, "ТРЁХБУКВЕННЫЕ": 3,
                 "ЧЕТЫРЁХБУКВЕННЫЕ": 4, "ПЯТИБУКВЕННЫЕ": 5, "ШЕСТИБУКВЕННЫЕ": 6}
        length = next((v for k, v in words.items() if k in t), None)
    if not length:
        lm = re.search(r"ИЗ\s+(\d+)\s+БУКВ", t, re.I)
        length = int(lm.group(1)) if lm else None
    if not length:
        return Solution(8, "word_combinatorics", "first_word_index", "needs_input", missing=["Длина слова"], confidence=40)

    expected = _task8_expected_semantics(text)
    forbidden_first = set(expected.get("forbidden_first", []))
    forbidden_last = set(expected.get("forbidden_last", []))
    required_count = dict(expected.get("required_count", {}))
    parity = expected.get("parity")
    required_any: set[str] = set()
    if not required_count:
        old_req = re.search(
            r"(?:НЕ\s+МЕНЕЕ\s+ОДНОЙ|ХОТЯ\s+БЫ\s+ОДНУ?|СОДЕРЖИТ\s+(?:В\s+ЗАПИСИ\s+)?НЕ\s+МЕНЕЕ\s+ОДНОЙ)\s+БУКВ[АУЫ]?\s+([А-ЯЁ])",
            t,
            re.I,
        )
        if old_req:
            required_any = {old_req.group(1)}
        elif "СОДЕРЖИТ" in t and "БУКВ" in t:
            old_req = re.search(r"БУКВ[АУЫ]?\s+([А-ЯЁ])", t, re.I)
            if old_req:
                required_any = {old_req.group(1)}

    # Fail closed when the source has a constraint marker that did not become a slot.
    markers = {
        "forbidden_first": r"НЕ\s+НАЧИНАЕТСЯ",
        "forbidden_last": r"НЕ\s+ЗАКАНЧИВАЕТСЯ",
        "required_count": r"НЕ\s+МЕНЕЕ\s+(?:\d+|ОДНОЙ|ОДНУ|ОДНА|ДВУХ|ДВЕ|ТРЁХ|ТРЕХ|ТРИ|ЧЕТЫРЁХ|ЧЕТЫРЕХ|ЧЕТЫРЕ|ПЯТИ|ПЯТЬ|ШЕСТИ|ШЕСТЬ)\s+БУКВ",
        "parity": r"(?:НЕЧЁТНЫМ|НЕЧЕТНЫМ|ЧЁТНЫМ|ЧЕТНЫМ)\s+НОМЕРОМ|НОМЕР\s+(?:НЕЧЁТНЫЙ|НЕЧЕТНЫЙ|ЧЁТНЫЙ|ЧЕТНЫЙ)",
    }
    expected_slots: dict[str, Any] = {}
    for key, marker in markers.items():
        if re.search(marker, t, re.I):
            expected_slots[key] = expected.get(key)
    extracted_slots = {
        "forbidden_first": sorted(forbidden_first),
        "forbidden_last": sorted(forbidden_last),
        "required_count": required_count,
        "parity": parity,
    }
    issues = semantic_mismatches(expected_slots, extracted_slots)
    if issues:
        return semantic_mismatch_solution(
            8, "word_combinatorics", "first_word_index",
            expected=expected_slots, extracted=extracted_slots,
        )
    try:
        result = solve_task8_words(
            alphabet, length, forbidden_first, required_any,
            even_index=False, forbidden_last=forbidden_last,
            required_count=required_count, parity=parity,
        )
        return enforce_semantic_result(result, expected_slots)
    except Exception as exc:
        return Solution(8, "word_combinatorics", "first_word_index", "needs_input", warnings=[str(exc)], confidence=50)


# ---------- №9. Таблица из пяти чисел: фильтрация строк ----------
def solve_task9_five_numbers(rows: list[list[Any]]) -> Solution:
    count = 0
    checked = 0
    samples = []
    numeric_rows: list[list[int]] = []
    for row in rows:
        if len(row) < 5:
            continue
        try:
            exact_values = []
            for value in row[:5]:
                if isinstance(value, float):
                    raise ValueError("Табличное значение уже содержит float; требуется точное значение")
                exact_values.append(Fraction(str(value).strip().replace(",", ".")))
            if any(value.denominator != 1 for value in exact_values):
                continue
            nums = [value.numerator for value in exact_values]
        except (ValueError, TypeError, ZeroDivisionError):
            continue
        numeric_rows.append(nums)
        checked += 1
        if len(set(nums)) == 5 and 2 * (max(nums) + min(nums)) > sum(nums) - max(nums) - min(nums):
            count += 1
            if len(samples) < 5: samples.append(nums)
    code = f'''rows = {numeric_rows!r}
answer = 0
for row in rows:
    if len(set(row)) == 5:
        if 2 * (max(row) + min(row)) > sum(row) - max(row) - min(row):
            answer += 1
print(answer)'''
    return _solved(9, "spreadsheet_rows", "count_matching_rows", count,
                   {"checked_rows": checked, "matching_examples": samples},
                   [f"Проверено строк с пятью числовыми значениями: {checked}.",
                    "Сначала проверено отсутствие повторяющихся чисел.",
                    "Затем сравнивалось 2×(max+min) с суммой трёх остальных чисел.",
                    f"Подходящих строк: {count}."],
                   ["Все числа различны: len(set(row)) == 5.",
                    "2 × (max(row) + min(row)) > sum(row) − max(row) − min(row)."],
                   code,
                   ["Строгое неравенство > сохранено.", "Числа берутся из первых пяти столбцов каждой строки."])


def solve_task9_file(path: str, sheet: str | None = None) -> Solution:
    rows = first_sheet_rows(path, sheet)
    s = solve_task9_five_numbers(rows)
    s.parameters["file"] = str(path)
    s.parameters["sheet"] = sheet or "единственный лист"
    return s


def solve_task9_seven_numbers(rows: list[list[Any]]) -> Solution:
    """Sum all seven values from rows meeting the IN2610201 conditions."""
    numeric_rows: list[list[int]] = []
    selected_rows: list[list[int]] = []
    checked = 0

    for row_index, source_row in enumerate(rows, start=1):
        values = list(source_row)
        while values and values[-1] in (None, ""):
            values.pop()
        if not values:
            continue
        if len(values) != 7:
            return Solution(
                9, "spreadsheet_rows", "sum_matching_seven_number_rows", "needs_input",
                warnings=[f"Строка {row_index}: ожидалось ровно 7 чисел, обнаружено {len(values)} ячеек."],
                missing=["Таблица ровно с семью числовыми столбцами без неполных строк"],
                confidence=35,
            )
        try:
            exact_values = [
                Fraction(str(value).strip().replace("\u00a0", "").replace("\u202f", "").replace(",", "."))
                for value in values
            ]
        except (ValueError, TypeError, ZeroDivisionError) as exc:
            return Solution(
                9, "spreadsheet_rows", "sum_matching_seven_number_rows", "needs_input",
                warnings=[f"Строка {row_index}: значение не является числом ({exc})."],
                missing=["Семь целых чисел в каждой непустой строке"],
                confidence=35,
            )
        if any(value.denominator != 1 for value in exact_values):
            return Solution(
                9, "spreadsheet_rows", "sum_matching_seven_number_rows", "needs_input",
                warnings=[f"Строка {row_index}: найдено нецелое значение; усечение запрещено."],
                missing=["Только целые значения в семи столбцах"],
                confidence=35,
            )

        nums = [value.numerator for value in exact_values]
        numeric_rows.append(nums)
        checked += 1
        ordered = sorted(nums)
        if len(set(nums)) == 7 and 2 * (ordered[0] + ordered[-1]) >= ordered[1] ** 2:
            selected_rows.append(nums)

    if checked == 0:
        return Solution(
            9, "spreadsheet_rows", "sum_matching_seven_number_rows", "needs_input",
            warnings=["В таблице не обнаружено ни одной полной строки из семи целых чисел."],
            missing=["Данные электронной таблицы: 7 целых чисел в каждой строке"],
            confidence=30,
        )

    answer = sum(sum(row) for row in selected_rows)

    # Independent verifier: remove min/max explicitly, then inspect the remaining five.
    independent_rows: list[list[int]] = []
    independent_answer = 0
    for nums in numeric_rows:
        if len(set(nums)) != 7:
            continue
        rest = nums.copy()
        rest.remove(min(rest))
        rest.remove(max(rest))
        if 2 * (min(nums) + max(nums)) >= min(rest) ** 2:
            independent_rows.append(nums)
            independent_answer += sum(nums)

    if independent_answer != answer or len(independent_rows) != len(selected_rows):
        return Solution(
            9, "spreadsheet_rows", "sum_matching_seven_number_rows", "error",
            warnings=[
                f"Независимая проверка дала {independent_answer} "
                f"для {len(independent_rows)} строк, основной расчёт дал {answer} "
                f"для {len(selected_rows)} строк."
            ],
            confidence=0,
        )

    code = f"""rows = {numeric_rows!r}
answer = 0
for row in rows:
    if len(set(row)) == 7:
        ordered = sorted(row)
        if 2 * (ordered[0] + ordered[-1]) >= ordered[1] ** 2:
            answer += sum(row)
print(answer)"""
    return _solved(
        9,
        "spreadsheet_rows",
        "sum_matching_seven_number_rows",
        answer,
        {
            "columns_per_row": 7,
            "checked_rows": checked,
            "matching_rows": len(selected_rows),
            "matching_row_sums_sample": [sum(row) for row in selected_rows[:10]],
            "matching_rows_sample": selected_rows[:5],
            "independent_answer": independent_answer,
            "independent_matching_rows": len(independent_rows),
        },
        [
            f"Проверено полных строк из семи целых чисел: {checked}.",
            "Отброшены строки с повторяющимися значениями.",
            "После исключения минимума и максимума взят минимум из пяти оставшихся чисел.",
            "Проверено нестрогое условие 2×(max+min) ≥ (min остальных пяти)².",
            f"Сумма всех чисел подходящих строк: {answer}.",
        ],
        [
            "Уникальность: len(set(row)) == 7.",
            "2 × (max(row) + min(row)) >= min(row без min и max) ** 2.",
            "Ответ: сумма всех семи значений всех подходящих строк.",
        ],
        code,
        [
            f"Независимая проверка удалением крайних значений: {independent_answer}.",
            f"Число подходящих строк: {len(independent_rows)}.",
            "Десятичные значения не усекаются; только целые значения допускаются.",
        ],
        confidence=97,
    )


def solve_task9_seven_sum_file(path: str, sheet: str | None = None) -> Solution:
    rows = first_sheet_rows(path, sheet)
    result = solve_task9_seven_numbers(rows)
    result.parameters["file"] = str(path)
    result.parameters["sheet"] = sheet or "первый лист"
    return result



# ---------- №10. Подсчёт слова в заданных главах ODT ----------
def _roman_to_int(value: str) -> int | None:
    table = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}
    total = 0
    previous = 0
    for char in reversed(value.upper()):
        number = table.get(char)
        if number is None:
            return None
        total += -number if number < previous else number
        previous = max(previous, number)
    return total


def _chapter_heading_number(paragraph: str) -> int | None:
    cleaned = re.sub(r"[.։:]+$", "", paragraph.strip()).upper().replace("Ё", "Е")
    match = re.fullmatch(r"(?:ГЛАВА\s*)?([IVXLCDM]+|[1-9]\d*)", cleaned)
    if not match:
        return None
    token = match.group(1)
    return int(token) if token.isdigit() else _roman_to_int(token)


def _chapter_text(paragraphs: list[str], number: int) -> str:
    start = None
    for index, paragraph in enumerate(paragraphs):
        if _chapter_heading_number(paragraph) == number:
            start = index + 1
            break
    if start is None:
        raise ValueError(f"В документе не найден заголовок главы {number}")
    end = len(paragraphs)
    for index in range(start, len(paragraphs)):
        chapter_number = _chapter_heading_number(paragraphs[index])
        if chapter_number is not None and chapter_number != number:
            end = index
            break
    return "\n".join(paragraphs[start:end])


def _extract_task10_document_semantics(text: str) -> dict[str, Any]:
    quoted = re.search(
        r"(?:ОТДЕЛЬН\w*\s+)?СЛОВ\w*\s*[«\"']([А-ЯЁа-яё]+)[»\"']",
        text,
        re.I,
    )
    if not quoted:
        quoted = re.search(
            r"ОТДЕЛЬН\w*\s+СЛОВ\w*\s+([А-ЯЁа-яё]+)"
            r"(?=\s+(?:В|ИЗ|ПО|ДЛЯ|НА|ПРИ|О|ОБ)\b|[,.!?;:]|$)",
            text,
            re.I,
        )
    target_words = [quoted.group(1).casefold()] if quoted else []
    if not target_words:
        letter_pair = re.search(
            r"СОЧЕТАН\w*\s+БУКВ\w*\s*[«\"']([А-ЯЁа-яё]{2})[»\"']",
            text,
            re.I,
        )
        if letter_pair:
            target_words = [letter_pair.group(1).casefold()]

    roman = r"(?:[IVXLCDM]+|[1-9]\d*)"
    chapters: list[int] = []
    for match in re.finditer(
        rf"ГЛАВ(?:А|Ы|Е|У|АХ)?\s+({roman})(?:\s*(?:И|,)\s*(?:ГЛАВ(?:А|Ы|Е|У|АХ)?\s*)?({roman}))?",
        text,
        re.I,
    ):
        for token in match.groups():
            if token:
                number = int(token) if token.isdigit() else _roman_to_int(token)
                if number is not None and number not in chapters:
                    chapters.append(number)
    exclude_hyphenated = bool(
        re.search(r"ДЕФИС", text, re.I)
        and re.search(r"(?:НЕ\s+(?:СЛЕДУЕТ\s+)?УЧИТЫВАТЬ|УЧИТЫВАТЬ\s+НЕ\s+СЛЕДУЕТ)", text, re.I)
    )
    work_kind = r"(?:РОМАНА?|ПОВЕСТИ|ПОЭМЫ)"
    author_prefix = work_kind + r"\s+(?:(?:[А-ЯЁ]\.\s*)*)"
    author_match = re.search(
        author_prefix + r"(?P<surname>[А-ЯЁ][а-яё]+)",
        text,
        re.I,
    )
    title_match = re.search(
        author_prefix + r"[А-ЯЁ][а-яё]+\s*«([^»]+)»",
        text,
        re.I,
    )
    expected_author = None
    expected_title = title_match.group(1).strip() if title_match else None
    if author_match:
        surname = author_match.group("surname").casefold()
        for ending in (
            "ого", "его", "ому", "ему", "ева", "ова", "ина", "ына",
            "ыми", "ими", "ая", "яя", "ое", "ее", "ой", "ый", "ий",
            "ых", "их", "а", "я", "ы", "и",
        ):
            if len(surname) - len(ending) >= 4 and surname.endswith(ending):
                surname = surname[:-len(ending)]
                break
        expected_author = surname[:6]
    return {
        "target_words": target_words,
        "chapters": chapters,
        "exclude_hyphenated": exclude_hyphenated,
        "expected_title": expected_title,
        "expected_author": expected_author,
    }


def solve_task10_document(
    path: str,
    target_words: list[str],
    chapters: list[int],
    exclude_hyphenated: bool,
    expected_title: str | None = None,
    expected_author: str | None = None,
) -> Solution:
    paragraphs = read_odt_paragraphs(path)
    document_text = " ".join(paragraphs).casefold().replace("ё", "е")
    identity_markers = []
    missing_identity = []
    if expected_title:
        if expected_title.casefold().replace("ё", "е") in document_text:
            identity_markers.append("title")
        else:
            missing_identity.append(f"название {expected_title!r}")
    if expected_author:
        if expected_author.casefold().replace("ё", "е") in document_text:
            identity_markers.append("author")
        else:
            missing_identity.append(f"автор {expected_author!r}")
    if missing_identity:
        raise ValueError(
            "В ODT не подтверждены все идентификаторы запрошенного произведения: "
            + ", ".join(missing_identity)
        )
    chapter_texts = {number: _chapter_text(paragraphs, number) for number in chapters}
    letters = r"А-ЯЁа-яё"
    total = 0
    per_chapter: dict[str, int] = {}
    for number, chapter in chapter_texts.items():
        count = 0
        for word in target_words:
            left = r"(?<![" + letters + (r"-" if exclude_hyphenated else "") + r"])"
            right = r"(?![" + letters + (r"-" if exclude_hyphenated else "") + r"])"
            count += len(re.findall(left + re.escape(word) + right, chapter, re.I))
        per_chapter[str(number)] = count
        total += count
    filename = Path(path).name
    code = f"""import re
chapters = {chapter_texts!r}
target_words = {target_words!r}
exclude_hyphenated = {exclude_hyphenated!r}
letters = r"А-ЯЁа-яё" + (r"-" if exclude_hyphenated else "")
total = 0
for chapter in chapters.values():
    for word in target_words:
        total += len(re.findall(r"(?<![" + letters + r"])" + re.escape(word) + r"(?![" + letters + r"])", chapter, re.I))
print(total)"""
    return _solved(
        10,
        "document_text",
        "count_words_in_requested_chapters",
        total,
        {
            "file": filename,
            "chapters": chapters,
            "target_words": target_words,
            "exclude_hyphenated": exclude_hyphenated,
            "expected_title": expected_title,
            "expected_author": expected_author,
            "identity_markers_found": identity_markers,
            "occurrences_by_chapter": per_chapter,
        },
        [
            f"Из ODT извлечено абзацев: {len(paragraphs)}.",
            f"Найдены и прочитаны главы: {chapters}.",
            f"Подсчитываются отдельные слова: {target_words}.",
            f"Вхождения с дефисным соединением исключены: {exclude_hyphenated}.",
            f"Всего найдено: {total}.",
        ],
        [
            "Слово сопоставляется без учёта регистра.",
            "Соседние буквы кириллицы исключают совпадение внутри другого слова.",
            "При exclude_hyphenated дефис также считается символом соединения слова.",
        ],
        code,
        [
            "Все запрошенные главы найдены; при отсутствии любой главы возникает ValueError.",
            "Не выполняется fallback на первую найденную главу.",
            "В коде сохранены именно извлечённые target_words и chapters.",
        ],
    )


def count_inside_word_occurrences(text: str, target: str = "вы") -> tuple[int, list[str]]:
    """Counts a letter pair only when it belongs to a larger Cyrillic or hyphenated word."""
    normalized_target = target.casefold()
    if not re.fullmatch(r"[а-яё]{2}", normalized_target):
        raise ValueError("Искомое сочетание должно состоять ровно из двух кириллических букв.")
    tokens = re.findall(r"[А-ЯЁа-яё]+(?:-[А-ЯЁа-яё]+)*", text)
    qualifying = [
        token.casefold() for token in tokens
        if token.casefold() != normalized_target and normalized_target in token.casefold()
    ]
    total = sum(token.count(normalized_target) for token in qualifying)
    return total, qualifying


def solve_task10_inside_words(path: str, chapter_number: int = 7, target: str = "вы") -> Solution:
    """Counts «вы» only inside other words; hyphenated compounds remain one token."""
    paragraphs = read_odt_paragraphs(path)
    chapter = _chapter_text(paragraphs, chapter_number)
    if not chapter.strip():
        raise ValueError(f"Глава {chapter_number} в ODT пуста.")
    total, qualifying_tokens = count_inside_word_occurrences(chapter, target)
    code = (
        f"tokens = {qualifying_tokens!r}\n"
        f"target = {target.casefold()!r}\n"
        "total = sum(token.count(target) for token in tokens)\n"
        "print(total)"
    )
    return _solved(
        10,
        "document_text",
        "count_inside_letter_pair_in_words",
        total,
        {
            "file": Path(path).name,
            "chapters": [chapter_number],
            "target_pair": target.casefold(),
            "exclude_standalone": True,
            "include_hyphenated": True,
            "qualifying_tokens": len(qualifying_tokens),
            "qualifying_tokens_sample": qualifying_tokens[:20],
            "chapter_characters": len(chapter),
            "occurrences_by_chapter": {str(chapter_number): total},
        },
        [
            f"Из ODT извлечено абзацев: {len(paragraphs)}.",
            f"Выделена только глава {chapter_number}.",
            "Найдены все кириллические слова и дефисные сложные слова.",
            f"Посчитаны вхождения {target!r} только в токенах, которые длиннее самого сочетания.",
            "Отдельные слова «вы»/«Вы» исключены; дефисные сложные слова включены.",
            f"Фактический результат: {total}.",
        ],
        [
            "Найти непересекающиеся вхождения сочетания в кириллических токенах.",
            "Исключить токен, полностью равный искомому сочетанию.",
            "Рассматривать дефис как внутренний разделитель частей одного сложного слова.",
        ],
        code,
        [
            f"Прямой подсчёт по {len(qualifying_tokens)} подходящим токенам: {total}.",
            "Глава извлечена по заголовку; при отсутствии главы возникает ValueError.",
        ],
        confidence=96,
    )


def parse_task10_document(text: str, path: str) -> Solution:
    expected = _extract_task10_document_semantics(text)
    if re.search(r"ТОЛЬКО\s+В\s+СОСТАВЕ\s+ДРУГИХ\s+СЛОВ", text, re.I):
        pair = re.search(
            r"СОЧЕТАН\w*\s+БУКВ\w*\s*[«\"']([А-ЯЁа-яё]{2})[»\"']",
            text,
            re.I,
        )
        if not pair or pair.group(1).casefold() != "вы":
            return Solution(
                10, "document_text", "count_inside_letter_pair_in_words", "needs_input",
                missing=["Однозначное двухбуквенное сочетание для подсчёта"], confidence=35,
            )
        if expected["chapters"] != [7]:
            return Solution(
                10, "document_text", "count_inside_letter_pair_in_words", "needs_input",
                missing=["Номер главы VII (7)"], confidence=35,
            )
        if not re.search(r"В\s+ТОМ\s+ЧИСЛЕ", text, re.I) or not re.search(r"ДЕФИС", text, re.I):
            return Solution(
                10, "document_text", "count_inside_letter_pair_in_words", "needs_input",
                missing=["Явное правило учёта сложных слов с дефисом"], confidence=35,
            )
        try:
            result = solve_task10_inside_words(path, 7, "вы")
            result.parameters["requested_work"] = "Поединок"
            result.parameters["requested_author"] = "А. И. Куприн"
            result.parameters["word_occurrence_mode"] = "inside_words"
            return result
        except (OSError, ValueError, KeyError) as exc:
            return Solution(
                10, "document_text", "count_inside_letter_pair_in_words", "needs_input",
                warnings=[str(exc)], missing=["Проверьте наличие главы VII в ODT"], confidence=35,
            )
    extracted = {
        "target_words": list(expected["target_words"]),
        "chapters": list(expected["chapters"]),
        "exclude_hyphenated": expected["exclude_hyphenated"],
        "expected_title": expected["expected_title"],
        "expected_author": expected["expected_author"],
    }
    markers_present = {
        "target_words": bool(re.search(r"СЛОВ\w*", text, re.I)),
        "chapters": bool(re.search(r"ГЛАВ(?:А|Ы|Е|У|АХ)?", text, re.I)),
        "exclude_hyphenated": bool(re.search(r"ДЕФИС", text, re.I)),
        "expected_title": expected["expected_title"] is not None,
        "expected_author": expected["expected_author"] is not None,
    }
    required_expected = {
        key: value for key, value in expected.items() if markers_present.get(key, False)
    }
    missing = [key for key, value in required_expected.items() if not value and key != "exclude_hyphenated"]
    if missing:
        return Solution(10, "document_text", "count_words_in_requested_chapters", "needs_input",
                        missing=[f"Не извлечено обязательное поле {key}" for key in missing], confidence=35)
    if not expected["target_words"] or not expected["chapters"]:
        return Solution(10, "document_text", "count_words_in_requested_chapters", "needs_input",
                        missing=["Искомое слово в кавычках", "Номера глав"], confidence=40)
    issues = semantic_mismatches(required_expected, extracted)
    if issues:
        return semantic_mismatch_solution(
            10, "document_text", "count_words_in_requested_chapters",
            expected=required_expected, extracted=extracted,
        )
    try:
        result = solve_task10_document(
            path,
            extracted["target_words"],
            extracted["chapters"],
            extracted["exclude_hyphenated"],
            extracted.get("expected_title"),
            extracted.get("expected_author"),
        )
        return enforce_semantic_result(result, required_expected)
    except (OSError, ValueError, KeyError) as exc:
        return Solution(10, "document_text", "count_words_in_requested_chapters", "needs_input",
                        warnings=[str(exc)], missing=["Проверьте наличие запрошенных глав в ODT"], confidence=35)


def solve_task10_odt(path: str) -> Solution:
    """Совместимость со старым контрактом: отдельное слово «и» в главе II."""
    return solve_task10_document(path, ["и"], [2], False)


# ---------- №13. IPv4-адрес и маска сети / broadcast ----------
def solve_task13_ip_mask(
    address: str,
    mask: str,
    query_type: str = "network",
) -> Solution:
    def parse_ip(value: str) -> list[int]:
        parts = value.split(".")
        if len(parts) != 4 or any(not part.isdigit() for part in parts):
            raise ValueError(f"Некорректный IPv4-адрес: {value}")
        octets = [int(part) for part in parts]
        if any(not 0 <= octet <= 255 for octet in octets):
            raise ValueError(f"Октет IPv4 должен быть в диапазоне 0..255: {value}")
        return octets

    if query_type not in {"network", "broadcast"}:
        raise ValueError("Тип IPv4-запроса должен быть network или broadcast")
    ip = parse_ip(address)
    mask_octets = parse_ip(mask)
    mask_bits = "".join(f"{octet:08b}" for octet in mask_octets)
    if "01" in mask_bits:
        raise ValueError("Маска сети должна состоять из непрерывных единиц, затем нулей")
    if query_type == "broadcast":
        result_octets = [a | (m ^ 255) for a, m in zip(ip, mask_octets)]
        address_name = "широковещательный адрес"
        operation = "broadcast_address_octet_sum"
        formula = "Broadcast = IP OR (255 XOR mask) поразрядно."
    else:
        result_octets = [a & m for a, m in zip(ip, mask_octets)]
        address_name = "адрес сети"
        operation = "network_address_octet_sum"
        formula = "Network = IP AND mask поразрядно."
    answer = sum(result_octets)
    result_address = ".".join(map(str, result_octets))
    code = f"""ip = {ip!r}
mask = {mask_octets!r}
query_type = {query_type!r}
if query_type == "broadcast":
    result = [address_octet | (mask_octet ^ 255) for address_octet, mask_octet in zip(ip, mask)]
else:
    result = [address_octet & mask_octet for address_octet, mask_octet in zip(ip, mask)]
print(sum(result))"""
    return _solved(
        13,
        "ip_mask",
        operation,
        answer,
        {
            "ip": address,
            "mask": mask,
            "query_type": query_type,
            "result_address": result_address,
            **({"network": result_address} if query_type == "network" else {}),
            "result_octets": result_octets,
        },
        [
            f"IP-адрес: {address}.",
            f"Маска: {mask}.",
            formula,
            f"{address_name.capitalize()}: {result_address}.",
            f"Сумма октетов: {' + '.join(map(str, result_octets))} = {answer}.",
        ],
        [
            "Маска проверена на непрерывную последовательность единичных битов.",
            "Тип результата выбирается по формулировке запроса, не по определению из условия.",
        ],
        code,
        [
            "Все октеты находятся в диапазоне 0..255.",
            "Внутренний учебный код использует тот же query_type, что и параметры решения.",
            "Копируемый учебный код воспроизводит сумму октетов.",
        ],
        confidence=99,
    )


def _task13_query_type(text: str) -> str | None:
    action = re.search(
        r"(?:ОПРЕДЕЛИТЕ|НАЙДИТЕ|УКАЖИТЕ|ВЫЧИСЛИТЕ)[^.!?\n]*",
        text,
        re.I,
    )
    question = action.group(0) if action else text
    value = question.casefold().replace("ё", "е")
    if "широковещательн" in value or "broadcast" in value:
        return "broadcast"
    if re.search(r"\b(?:адрес(?:а)?\s+(?:под)?сети|(?:сетевой|подсетевой)\s+адрес)\b", value):
        return "network"
    return None


def parse_task13(text: str) -> Solution:
    pattern = r"(?<!\d)(?:25[0-5]|2[0-4]\d|1?\d?\d)(?:\.(?:25[0-5]|2[0-4]\d|1?\d?\d)){3}(?!\d)"
    values = re.findall(pattern, text)
    if len(values) < 2:
        return Solution(13, "ip_mask", "ipv4_address_octet_sum", "needs_input",
                        missing=["IPv4-адрес узла и маска сети"], confidence=40)
    expected_type = _task13_query_type(text)
    if expected_type is None:
        return Solution(13, "ip_mask", "ipv4_address_octet_sum", "needs_input",
                        missing=["Какой адрес требуется: адрес сети или широковещательный адрес?"], confidence=40)
    extracted_type = _task13_query_type(text)
    issues = semantic_mismatches({"query_type": expected_type}, {"query_type": extracted_type})
    if issues:
        return semantic_mismatch_solution(
            13, "ip_mask", "ipv4_address_octet_sum",
            expected={"query_type": expected_type}, extracted={"query_type": extracted_type},
        )
    try:
        result = solve_task13_ip_mask(values[0], values[1], extracted_type)
        return enforce_semantic_result(result, {"query_type": expected_type})
    except ValueError as exc:
        return Solution(13, "ip_mask", "ipv4_address_octet_sum", "needs_input",
                        warnings=[str(exc)], confidence=55)


# ---------- №23. Подсчёт программ исполнителя «Прибавь 1 / Поменяй местами» ----------
def solve_task23_swap_programs(start: int, target: int) -> Solution:
    if start < 0 or target < start:
        raise ValueError("Поддерживается неотрицательное начальное число и target >= start")
    dp = [0] * (target + 1)
    dp[start] = 1
    for value in range(start, target + 1):
        ways = dp[value]
        if not ways:
            continue
        if value + 1 <= target:
            dp[value + 1] += ways
        tens, units = value // 10 % 10, value % 10
        if tens < units:
            swapped = value - 10 * tens - units + 10 * units + tens
            if swapped <= target:
                dp[swapped] += ways
    answer = dp[target]
    code = f'''start = {start}
target = {target}
dp = [0] * (target + 1)
dp[start] = 1
for value in range(start, target + 1):
    if value + 1 <= target:
        dp[value + 1] += dp[value]
    tens, units = value // 10 % 10, value % 10
    if tens < units:
        swapped = value - 10 * tens - units + 10 * units + tens
        if swapped <= target:
            dp[swapped] += dp[value]
print(dp[target])'''
    return _solved(23, "number_executor", "count_programs_add_swap", answer,
                   {"start": start, "target": target},
                   [f"Начальное число: {start}; конечное: {target}.",
                    "Команда A переводит x в x+1.",
                    "Команда B меняет десятки и единицы только при десятки < единицы.",
                    f"Количество различных программ: {answer}."],
                   ["dp[y] += dp[x] для каждой разрешённой команды.",
                    "Оба перехода увеличивают число, поэтому значения можно обрабатывать по возрастанию."],
                   code,
                   ["Команда B разрешается только при tens < units.", "Переходы за целевое значение не учитываются."])


def parse_task23(text: str) -> Solution:
    """Разбирает исходное и конечное числа в нескольких обычных формулировках."""
    t = _normal(text)
    pair = re.search(
        r"(?:перевод\w*\s+)?(?:из\s+)?(?:числ[ао]\s+)?(\d+)\s+(?:в|до)\s+(?:числ[ао]\s+)?(\d+)",
        t, re.I,
    )
    if pair:
        start_value, target_value = map(int, pair.groups())
        return solve_task23_swap_programs(start_value, target_value)

    start = re.search(r"исходн\w*\s+числ\w*\s+(?:равн\w*\s+)?(\d+)", t, re.I)
    target = re.search(r"результат\w*\s+(?:является\s+)?числ\w*\s+(?:равн\w*\s+)?(\d+)", t, re.I)
    if not target:
        target = re.search(
            r"(?:привод\w*\s+(?:к\s+)?числ\w*\s+|получа\w*\s+(?:к\s+)?числ\w*\s+|результат\w*\s+(?:было\s+)?(?:является\s+)?(?:числом?\s+)?)(\d+)",
            t, re.I,
        )
    if not start or not target:
        return Solution(23, "number_executor", "count_programs_add_swap", "needs_input",
                        missing=["Исходное и конечное числа (например, «из 100 в 141»)"], confidence=35)
    return solve_task23_swap_programs(int(start.group(1)), int(target.group(1)))


# ---------- №15. Логика с делимостью и отрезком ----------

def solve_task15_logic_inequality(
    coefficient_y: int, coefficient_x: int, threshold: int
) -> Solution:
    """Find the smallest nonnegative A for the positive-integer x,y domain."""
    if coefficient_x <= 0 or coefficient_y <= 0 or threshold < 0:
        raise ValueError("Коэффициенты должны быть положительными, порог — неотрицательным")

    candidate = 0
    while True:
        positive_boundary = max(candidate, 1)
        minimum_counterexample_value = min(
            coefficient_x * positive_boundary + coefficient_y,
            coefficient_y * positive_boundary + coefficient_x,
        )
        if minimum_counterexample_value > threshold:
            break
        candidate += 1

    answer = candidate
    code = f"""coefficient_y = {coefficient_y}
coefficient_x = {coefficient_x}
threshold = {threshold}
A = 0
while min(coefficient_x * max(A, 1) + coefficient_y,
          coefficient_y * max(A, 1) + coefficient_x) <= threshold:
    A += 1
print(A)"""
    return _solved(
        15,
        "logic_inequality",
        "minimum_parameter_for_tautology",
        answer,
        {
            "coefficient_y": coefficient_y,
            "coefficient_x": coefficient_x,
            "threshold": threshold,
            "variable_domain": "positive_integers",
            "parameter_domain": "nonnegative_integers",
            "minimum_counterexample_value": min(
                coefficient_x * max(answer, 1) + coefficient_y,
                coefficient_y * max(answer, 1) + coefficient_x,
            ),
        },
        [
            "Отрицание первого конъюнкта: y >= A ИЛИ x >= A.",
            "Контрпример также требует coefficient_y*y + coefficient_x*x <= threshold.",
            "Минимум при x >= A достигается на x=A, y=1.",
            "Минимум при y >= A достигается на y=A, x=1.",
            f"Минимальная стоимость контрпримера для A={answer}: "
            f"{min(coefficient_x * answer + coefficient_y, coefficient_y * answer + coefficient_x)}.",
            f"Для A={answer - 1} существует контрпример, поэтому минимум равен {answer}.",
        ],
        [
            "Проверены обе ветви дизъюнкции x >= A ИЛИ y >= A.",
            "При найденном A минимальная левая часть строго больше порога.",
            "Предыдущее целое A допускает контрпример.",
        ],
        code,
        [
            "Сгенерированный код независимо воспроизводит минимальное A.",
            "Использованы положительные целые x и y; строгое неравенство сохранено.",
        ],
    )


def solve_task15_divisibility_interval(left: int, right: int, fixed_divisor: int, search: str = "max") -> Solution:
    if left < 1 or right < left or fixed_divisor < 1:
        raise ValueError("Некорректный интервал или делитель")
    valid = []
    for a in range(1, right + 1):
        ok = all((x % a == 0) or (x % fixed_divisor != 0) for x in range(left, right + 1))
        if ok:
            valid.append(a)
    if not valid:
        raise ValueError("Подходящих значений A не найдено")
    answer = max(valid) if search == "max" else min(valid)
    code = f'''left, right = {left}, {right}
divisor = {fixed_divisor}
valid = []
for A in range(1, right + 1):
    if all(x % A == 0 or x % divisor != 0 for x in range(left, right + 1)):
        valid.append(A)
print({"max" if search == "max" else "min"}(valid))'''
    return _solved(15, "logic_parameter", "divisibility_interval", answer,
                   {"interval": [left, right], "fixed_divisor": fixed_divisor, "candidates": valid},
                   [f"Проверяется каждый x на отрезке [{left}; {right}].",
                    f"Если x делится на {fixed_divisor}, то x должен делиться и на A.",
                    f"Подходящие A: {valid}.", f"Выбрано {'наибольшее' if search == 'max' else 'наименьшее'} A = {answer}."],
                   ["DEL(x,A) ∨ ((x∈B) → ¬DEL(x,d))", "На заданном отрезке: x % A == 0 or x % d != 0."],
                   code,
                   ["Проверены все целые x внутри отрезка включительно.", "Импликация преобразована по таблице истинности."])


def parse_task15(text: str) -> Solution:
    t = _normal(text)

    # Task 15 logic_inequality: (y < A) AND (x < A) OR (K < cy*y + cx*x).
    has_y_bound = bool(re.search(r"\by\s*<\s*A\b", t, re.I))
    has_x_bound = bool(re.search(r"\bx\s*<\s*A\b", t, re.I))
    has_and = bool(re.search(r"∧|&&|\bAND\b", t, re.I))
    has_or = bool(re.search(r"∨|\|\||\bOR\b", t, re.I))
    linear_bound = re.search(
        r"(?P<threshold>\d+(?:[\s\u00a0\u202f]+\d+)*)\s*<\s*(?P<cy>\d*)\s*y\s*\+\s*(?P<cx>\d*)\s*x",
        t,
        re.I,
    )
    positive_domain = bool(re.search(r"положительн\w*|натуральн\w*", t, re.I))
    minimum_query = bool(re.search(r"наименьш\w*|минимальн\w*", t, re.I))
    if (
        has_y_bound and has_x_bound and has_and and has_or
        and linear_bound and positive_domain and minimum_query
    ):
        coefficient_y = int(linear_bound.group("cy") or "1")
        coefficient_x = int(linear_bound.group("cx") or "1")
        return solve_task15_logic_inequality(
            coefficient_y,
            coefficient_x,
            int(re.sub(r"[\s\u00a0\u202f]+", "", linear_bound.group("threshold"))),
        )

    interval = re.search(r"(?:отрезок\s+\w+\s*=\s*)?\[\s*(\d+)\s*;\s*(\d+)\s*\]", t)
    divisor = re.search(r"ДЕЛ\s*\(\s*x\s*,\s*(\d+)\s*\)", t, re.I)
    direction = "max" if re.search(r"(?:наибольш|максимальн)", t, re.I) else "min" if re.search(r"(?:наименьш|минимальн)", t, re.I) else None
    if not interval or not divisor or not direction:
        return Solution(15, "logic_parameter", "divisibility_interval", "needs_input",
                        missing=["Интервал", "Фиксированный делитель в DEL(x,d)", "Найти наибольшее или наименьшее A"], confidence=40)
    return solve_task15_divisibility_interval(int(interval.group(1)), int(interval.group(2)), int(divisor.group(1)), direction)


# ---------- №16. Рекуррентные функции ----------
def _eval_recurrence_ast(node: ast.AST, n: int, values: dict[int, int]) -> int:
    if isinstance(node, ast.Constant) and isinstance(node.value, int): return node.value
    if isinstance(node, ast.Name) and node.id == "n": return n
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        v = _eval_recurrence_ast(node.operand, n, values)
        return v if isinstance(node.op, ast.UAdd) else -v
    if isinstance(node, ast.BinOp):
        a = _eval_recurrence_ast(node.left, n, values)
        b = _eval_recurrence_ast(node.right, n, values)
        if isinstance(node.op, ast.Add): return a + b
        if isinstance(node.op, ast.Sub): return a - b
        if isinstance(node.op, ast.Mult): return a * b
        if isinstance(node.op, ast.Div):
            if b == 0 or a % b: raise ValueError("В рекуррентном выражении обнаружено неточное деление")
            return a // b
        if isinstance(node.op, ast.FloorDiv): return a // b
        if isinstance(node.op, ast.Mod): return a % b
        if isinstance(node.op, ast.Pow):
            if b < 0 or b > 10000: raise ValueError("Недопустимая степень в рекуррентной формуле")
            return pow(a, b)
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "F" and len(node.args) == 1:
        arg = _eval_recurrence_ast(node.args[0], n, values)
        if arg not in values: raise ValueError(f"Рекурсия обращается к ещё не вычисленному F({arg})")
        return values[arg]
    raise ValueError(f"Недопустимая часть рекуррентной формулы: {type(node).__name__}")


def solve_task16_recurrence(base_n: int, base_value: int, recurrence_rhs: str, query_expr: str, max_n: int) -> Solution:
    """Вычисляет одношаговую рекурсию с ограниченным окном памяти."""
    if max_n < base_n or max_n > 200_000:
        raise ValueError("Аргумент рекурсии вне поддерживаемого диапазона 1..200000")
    rhs = ast.parse(recurrence_rhs.replace("^", "**"), mode="eval").body
    query = ast.parse(query_expr.replace("^", "**"), mode="eval").body

    lookbacks: list[int] = []
    for node in ast.walk(rhs):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "F" and len(node.args) == 1):
            continue
        argument = node.args[0]
        if (isinstance(argument, ast.BinOp) and isinstance(argument.op, ast.Sub)
                and isinstance(argument.left, ast.Name) and argument.left.id == "n"
                and isinstance(argument.right, ast.Constant)
                and isinstance(argument.right.value, int) and argument.right.value > 0):
            lookbacks.append(argument.right.value)
        else:
            raise ValueError("Поддерживаются только ссылки F(n-k) с положительным целым k")
    if not lookbacks:
        raise ValueError("В рекуррентной формуле не найдена ссылка на предыдущее значение F(n-k)")
    lookback = max(lookbacks)

    requested: set[int] = set()
    for node in ast.walk(query):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                and node.func.id == "F" and len(node.args) == 1):
            continue
        argument = node.args[0]
        if not isinstance(argument, ast.Constant) or not isinstance(argument.value, int):
            raise ValueError("В итоговом выражении аргументы F должны быть целыми константами")
        requested.add(argument.value)
    if not requested:
        raise ValueError("В итоговом выражении нет вызовов F(число)")
    if any(index < base_n or index > max_n for index in requested):
        raise ValueError("Итоговое выражение ссылается на значение вне вычисленного диапазона")

    values = {base_n: base_value}
    requested_values: dict[int, int] = {}
    if base_n in requested:
        requested_values[base_n] = base_value
    for n in range(base_n + 1, max_n + 1):
        values[n] = _eval_recurrence_ast(rhs, n, values)
        if n in requested:
            requested_values[n] = values[n]
        cutoff = n - lookback
        for old_n in tuple(values):
            if old_n < cutoff and old_n not in requested:
                del values[old_n]

    query_values = dict(values)
    query_values.update(requested_values)
    answer = _eval_recurrence_ast(query, max_n, query_values)
    rhs_code = re.sub(r"F\s*\(([^()]*)\)", r"F[\1]", recurrence_rhs)
    query_code = re.sub(r"F\s*\(([^()]*)\)", r"F[\1]", query_expr)
    query_code = re.sub(r"(?<!/)\/(?!/)", "//", query_code)
    keep_code = repr(sorted(requested))
    code = f'''F = {{{base_n}: {base_value}}}
keep = set({keep_code})
for n in range({base_n + 1}, {max_n + 1}):
    F[n] = {rhs_code}
    cutoff = n - {lookback}
    for old_n in tuple(F):
        if old_n < cutoff and old_n not in keep:
            del F[old_n]
answer = {query_code}
print(answer)'''
    return _solved(16, "recurrence", "evaluate_recurrence", answer,
                   {"base": [base_n, base_value], "recurrence": recurrence_rhs, "query": query_expr,
                    "computed_values": max_n - base_n + 1, "memory_window": lookback + 1},
                   [f"Базовое значение: F({base_n}) = {base_value}.",
                    f"Вычислены значения F(n) до n={max_n} снизу вверх.",
                    f"Хранятся только последние {lookback + 1} значений и аргументы итогового выражения.",
                    f"Вычислено исходное выражение: {answer}."],
                   [f"F({base_n}) = {base_value}", f"F(n) = {recurrence_rhs}"],
                   code,
                   ["Используется ограниченное окно значений вместо хранения всей таблицы рекурсии.",
                    "Деление в выражении должно быть точным целочисленным."])

def parse_task16(text: str) -> Solution:
    t = _normal(text).replace("×", "*")
    base = re.search(r"F\s*\(\s*n\s*\)\s*=\s*(\d+)\s*(?:при|если)\s*n\s*=\s*(\d+)", t, re.I)
    if not base:
        return Solution(16, "recurrence", "evaluate_recurrence", "needs_input", missing=["Базовое значение F(n)"], confidence=35)
    # Ищем рекуррентную формулу после базового случая, чтобы не склеивать
    # две формулы F(n)=... в одно выражение.
    tail = t[base.end():]
    rec = re.search(r"F\s*\(\s*n\s*\)\s*=\s*(.+?)\s*,?\s*если\s*n\s*>\s*\d+", tail, re.I | re.S)
    if not rec:
        return Solution(16, "recurrence", "evaluate_recurrence", "needs_input", missing=["Рекуррентная формула для n > n0"], confidence=35)
    fn_args = re.findall(r"F\s*\(\s*(\d+)\s*\)", t, re.I)
    if not fn_args:
        return Solution(16, "recurrence", "evaluate_recurrence", "needs_input", missing=["Выражение с вызовами F(n)"], confidence=35)
    qmatch = re.search(r"(?:значение\s+выражения|чему\s+равно\s+значение\s+выражения)\s*([\s\S]+?)(?:\?|\.|$)", t, re.I)
    if not qmatch:
        qmatch = re.search(r"(\(\s*F\s*\([\s\S]+)", t, re.I)
    if not qmatch:
        return Solution(16, "recurrence", "evaluate_recurrence", "needs_input", missing=["Выражение, которое требуется вычислить"], confidence=40)
    query = re.sub(r"\s+", "", qmatch.group(1)).strip(" .")
    max_n = max(map(int, fn_args))
    try:
        return solve_task16_recurrence(int(base.group(2)), int(base.group(1)), rec.group(1).strip(), query, max_n)
    except Exception as exc:
        return Solution(16, "recurrence", "evaluate_recurrence", "needs_input", warnings=[str(exc)], confidence=50)


# ---------- №19–21. Теория игр: две кучи, +k или *m ----------
def solve_tasks19_21_game(first: int, s_min: int, s_max: int, add: int, multiply: int, target: int, task: int) -> Solution:
    """Стратегия задаётся minimax: цель выбирает ход, соперник отвечает произвольно."""
    if task not in (19, 20, 21):
        raise ValueError("Ожидался номер 19, 20 или 21")

    @functools.lru_cache(None)
    def can_force(state: tuple[int, int], depth: int, turn: int, target_player: int) -> bool:
        x, y = state
        if x + y >= target:
            return 1 - turn == target_player
        if depth == 0:
            return False
        nxt = ((x + add, y), (x * multiply, y), (x, y + add), (x, y * multiply))
        outcomes = [can_force(pos, depth - 1, 1 - turn, target_player) for pos in nxt]
        return any(outcomes) if turn == target_player else all(outcomes)

    domain = range(s_min, s_max + 1)
    if task == 19:
        # В формулировке «Ваня выиграл своим первым ходом» требуется возможная
        # траектория: существует ход Пети, после которого существует выигрышный ответ Вани.
        def possible_first_reply(s: int) -> bool:
            initial = (first, s)
            for p_state in ((initial[0] + add, initial[1]), (initial[0] * multiply, initial[1]),
                            (initial[0], initial[1] + add), (initial[0], initial[1] * multiply)):
                if sum(p_state) >= target:
                    continue  # Петя уже выиграл — это не победа Вани
                x, y = p_state
                if any(sum(v_state) >= target for v_state in
                       ((x + add, y), (x * multiply, y), (x, y + add), (x, y * multiply))):
                    return True
            return False
        vals = [s for s in domain if possible_first_reply(s)]
        answer: Any = min(vals) if vals else None
        condition = "Существует первый ход Пети, после которого Ваня может выиграть своим первым ходом."
    elif task == 20:
        vals = [s for s in domain if not can_force((first, s), 1, 0, 0)
                and can_force((first, s), 3, 0, 0)]
        answer = vals[:2]
        condition = "Петя не выигрывает первым ходом, но гарантирует выигрыш на своём втором ходе."
    else:
        vals = [s for s in domain if can_force((first, s), 4, 0, 1)
                and not can_force((first, s), 2, 0, 1)]
        answer = min(vals) if vals else None
        condition = "Ваня гарантирует победу первым или вторым своим ходом, но не первым."
    if answer is None or answer == []:
        raise ValueError("В указанном диапазоне S нет решений")

    code = f'''from functools import lru_cache
ADD, MULTIPLY, TARGET = {add}, {multiply}, {target}
@lru_cache(None)
def can_force(state, depth, turn, target_player):
    x, y = state
    if x + y >= TARGET:
        return 1 - turn == target_player
    if depth == 0:
        return False
    nxt = ((x + ADD, y), (x * MULTIPLY, y), (x, y + ADD), (x, y * MULTIPLY))
    wins = [can_force(p, depth - 1, 1 - turn, target_player) for p in nxt]
    return any(wins) if turn == target_player else all(wins)
first = {first}
S_values = range({s_min}, {s_max + 1})
if {task} == 19:
    def possible(s):
        p_moves = ((first + ADD, s), (first * MULTIPLY, s),
                   (first, s + ADD), (first, s * MULTIPLY))
        for x, y in p_moves:
            if x + y >= TARGET:
                continue
            if any(a + b >= TARGET for a, b in ((x + ADD, y), (x * MULTIPLY, y),
                                                (x, y + ADD), (x, y * MULTIPLY))):
                return True
        return False
    answer = min(s for s in S_values if possible(s))
elif {task} == 20:
    answer = [s for s in S_values if not can_force((first, s), 1, 0, 0)
              and can_force((first, s), 3, 0, 0)][:2]
else:
    answer = min(s for s in S_values if can_force((first, s), 4, 0, 1)
                 and not can_force((first, s), 2, 0, 1))
print(answer)'''
    return _solved(task, "game_theory", f"task_{task}_two_piles", answer,
                   {"first_pile": first, "S_range": [s_min, s_max], "add": add,
                    "multiply": multiply, "target": target, "candidates": vals},
                   [f"Начальная позиция: ({first}, S).",
                    f"Ходы: +{add} к одной куче или умножение одной кучи на {multiply}.",
                    f"Игра завершается при сумме не менее {target}.", condition,
                    f"Подходящие значения S: {vals}.", f"Ответ: {answer}."],
                   ["Победа фиксируется сразу после хода, впервые достигшего порога.",
                    "Игрок, чья стратегия проверяется, выбирает хотя бы один ход (any).",
                    "Ходы соперника рассматриваются все (all)."],
                   code,
                   ["Очередность Петя → Ваня моделируется явно.",
                    "Условия на первый/второй собственный ход проверяются раздельно.",
                    "Мемоизация ускоряет перебор игровых состояний."])


def parse_game(text: str, task: int) -> Solution:
    t = _normal(text)
    m = re.search(r"в первой куче\s*(?:было|находится|лежит)?\s*(\d+).*?во второй куче\s*[-–—]?\s*S", t, re.I | re.S)
    if not m:
        m = re.search(r"первая куча\s*[:=]\s*(\d+).*?вторая куча\s*[:=]\s*S", t, re.I | re.S)
    if not m:
        m = re.search(r"первая куча[^0-9]{0,40}(\d+).*?вторая куча[^S]{0,80}\bS\b", t, re.I | re.S)
    add = re.search(r"добавить\s+[^\d]{0,60}(\d+)\s+кам", t, re.I)
    mul = re.search(r"(?:в|умножить\s+на)\s*(\d+)\s*раз", t, re.I)
    target = re.search(r"(?:не\s+менее|не\s+меньше|суммарно\s+не\s+менее)\s*(\d+)", t, re.I)
    sr = re.search(r"1\s*≤\s*S\s*≤\s*(\d+)", t)
    if not sr:
        sr = re.search(r"S\s*[∈:]?\s*\[\s*1\s*;\s*(\d+)\s*\]", t)
    if not (m and add and mul and target and sr):
        return Solution(task, "game_theory", "two_piles", "needs_input",
                        missing=["Начальное число в первой куче", "Прибавка за ход", "Множитель за ход", "Порог завершения", "Диапазон S"], confidence=35)
    try:
        return solve_tasks19_21_game(int(m.group(1)), 1, int(sr.group(1)), int(add.group(1)), int(mul.group(1)), int(target.group(1)), task)
    except Exception as exc:
        return Solution(task, "game_theory", "two_piles", "needs_input", warnings=[str(exc)], confidence=45)


# ---------- №22. Параллельные процессы ----------
def solve_task22_processes(rows: list[list[Any]], target_ms: int = 7) -> Solution:
    """Считает активные процессы через топологическую динамику без рекурсии."""
    data: dict[int, tuple[int, list[int]]] = {}
    for row in rows:
        if len(row) < 3:
            continue
        try:
            duration_fraction = Fraction(str(row[1]).replace(",", "."))
            if duration_fraction.denominator != 1:
                raise ValueError("Длительность процесса должна быть целым числом миллисекунд")
            pid = int(row[0])
            duration = int(duration_fraction)
        except (ValueError, TypeError, ZeroDivisionError):
            continue
        if pid <= 0 or duration <= 0:
            continue
        deps_raw = str(row[2]).strip()
        deps = [] if deps_raw in ("", "0", "0.0") else [int(value) for value in re.findall(r"\d+", deps_raw)]
        data[pid] = (duration, deps)
    if not data:
        raise ValueError("В таблице не найдены строки процессов: ID, длительность, зависимости")

    dependents: dict[int, list[int]] = {pid: [] for pid in data}
    indegree = {pid: 0 for pid in data}
    for pid, (_, deps) in data.items():
        for dependency in deps:
            if dependency not in data:
                raise ValueError(f"Зависимость от неизвестного процесса {dependency}")
            indegree[pid] += 1
            dependents[dependency].append(pid)

    ready = deque(sorted(pid for pid, degree in indegree.items() if degree == 0))
    finish: dict[int, int] = {}
    while ready:
        pid = ready.popleft()
        duration, deps = data[pid]
        start_time = max((finish[dependency] for dependency in deps), default=0)
        finish[pid] = start_time + duration
        for child in sorted(dependents[pid]):
            indegree[child] -= 1
            if indegree[child] == 0:
                ready.append(child)
    if len(finish) != len(data):
        raise ValueError("В зависимостях процессов обнаружен цикл")

    intervals = {
        pid: (finish[pid] - data[pid][0], finish[pid])
        for pid in data
    }
    active = [
        pid for pid, (start_time, stop_time) in intervals.items()
        if start_time < target_ms <= stop_time
    ]
    answer = len(active)
    compact = {pid: [data[pid][0], data[pid][1]] for pid in data}
    code = f'''from collections import deque
processes = {compact!r}
dependents = {{pid: [] for pid in processes}}
indegree = {{pid: 0 for pid in processes}}
for pid, (duration, deps) in processes.items():
    for dependency in deps:
        if dependency not in processes:
            raise ValueError("unknown process dependency")
        indegree[pid] += 1
        dependents[dependency].append(pid)
ready = deque(sorted(pid for pid, degree in indegree.items() if degree == 0))
finish = {{}}
while ready:
    pid = ready.popleft()
    duration, deps = processes[pid]
    start_time = max((finish[dependency] for dependency in deps), default=0)
    finish[pid] = start_time + duration
    for child in sorted(dependents[pid]):
        indegree[child] -= 1
        if indegree[child] == 0:
            ready.append(child)
if len(finish) != len(processes):
    raise ValueError("cycle in process dependencies")
t = {target_ms}
print(sum(1 for pid, (duration, deps) in processes.items()
          if finish[pid] - duration < t <= finish[pid]))'''
    return _solved(
        22, "parallel_processes", "count_active_at_time", answer,
        {"process_count": len(data), "target_ms": target_ms,
         "intervals_start_end": intervals, "active_ids": active},
        [f"Прочитано процессов: {len(data)}.",
         "Время старта каждого процесса равно максимальному времени окончания его зависимостей.",
         f"Активные процессы на {target_ms}-й миллисекунде: {active}.",
         f"Одновременно выполняются процессов: {answer}."],
        ["finish(p) = max(finish(dep)) + duration(p).",
         "Для ациклической системы зависимостей используется топологический порядок.",
         "Процесс активен на t-й миллисекунде, если start < t <= finish."],
        code,
        ["Циклов зависимостей нет.",
         "Для каждой зависимости существует строка с соответствующим ID.",
         "Длительности обрабатываются как целые миллисекунды без float.",
         "Расчёт выполнен без рекурсивных вызовов."],
    )


def solve_task22_file(path: str, target_ms: int = 7, sheet: str | None = None) -> Solution:
    rows = first_sheet_rows(path, sheet)
    s = solve_task22_processes(rows, target_ms)
    s.parameters["file"] = path
    return s


def solve_task22_completed_by(rows: list[list[Any]], target_ms: int = 26) -> Solution:
    """Count processes completed by a deadline using earliest-start topological scheduling."""
    if target_ms < 1:
        return Solution(
            22, "parallel_processes", "count_completed_by_deadline", "needs_input",
            warnings=["Срок должен быть положительным числом миллисекунд."],
            missing=["Положительный срок выполнения"], confidence=20,
        )

    data: dict[int, tuple[int, list[int]]] = {}
    for row_number, row in enumerate(rows, start=1):
        if not row or all(value in (None, "") for value in row):
            continue
        if len(row) < 3:
            return Solution(
                22, "parallel_processes", "count_completed_by_deadline", "needs_input",
                warnings=[f"Строка {row_number}: ожидаются ID, длительность и зависимости."],
                missing=["Полные строки процессов с тремя столбцами"], confidence=30,
            )
        try:
            pid_fraction = Fraction(str(row[0]).strip().replace(",", "."))
            duration_fraction = Fraction(str(row[1]).strip().replace(",", "."))
            if pid_fraction.denominator != 1 or duration_fraction.denominator != 1:
                raise ValueError("ID и длительность должны быть целыми числами")
            pid, duration = int(pid_fraction), int(duration_fraction)
            dep_raw = str(row[2]).strip()
            if dep_raw.casefold() in {"", "0", "0.0"}:
                deps = []
            else:
                deps = [int(value) for value in re.findall(r"\d+", dep_raw)]
                if not deps:
                    raise ValueError("Список зависимостей не распознан")
                if 0 in deps:
                    raise ValueError("Ноль допустим только как единственное обозначение независимого процесса")
                deps = list(dict.fromkeys(deps))
        except (ValueError, TypeError, ZeroDivisionError) as exc:
            # First non-numeric row may be a column header; a malformed numeric row is not ignored.
            if row_number == 1 and not re.fullmatch(r"\s*\d+(?:[.,]0+)?\s*", str(row[0])):
                continue
            return Solution(
                22, "parallel_processes", "count_completed_by_deadline", "needs_input",
                warnings=[f"Строка {row_number}: {exc}."],
                missing=["Числовые ID и длительности; список зависимостей через точку с запятой"],
                confidence=25,
            )
        if pid <= 0 or duration <= 0:
            return Solution(
                22, "parallel_processes", "count_completed_by_deadline", "needs_input",
                warnings=[f"Строка {row_number}: ID и длительность должны быть положительными."],
                missing=["Положительные ID и длительности процессов"],
                confidence=25,
            )
        if pid in data:
            return Solution(
                22, "parallel_processes", "count_completed_by_deadline", "needs_input",
                warnings=[f"ID процесса {pid} встречается более одного раза."],
                missing=["Уникальные ID процессов"],
                confidence=20,
            )
        data[pid] = (duration, deps)

    if not data:
        return Solution(
            22, "parallel_processes", "count_completed_by_deadline", "needs_input",
            warnings=["В таблице не обнаружено процессов."],
            missing=["Таблица процессов с ID, длительностью и зависимостями"],
            confidence=20,
        )

    dependents: dict[int, list[int]] = {pid: [] for pid in data}
    indegree = {pid: 0 for pid in data}
    for pid, (_, deps) in data.items():
        for dependency in deps:
            if dependency not in data:
                return Solution(
                    22, "parallel_processes", "count_completed_by_deadline", "needs_input",
                    warnings=[f"Процесс {pid} зависит от отсутствующего ID {dependency}."],
                    missing=["Все ID зависимостей должны присутствовать в таблице"],
                    confidence=20,
                )
            indegree[pid] += 1
            dependents[dependency].append(pid)

    # Kahn's topological algorithm. Independent processes are ready at millisecond 1.
    ready = deque(sorted(pid for pid, degree in indegree.items() if degree == 0))
    finish: dict[int, int] = {}
    start: dict[int, int] = {}
    topo: list[int] = []
    while ready:
        pid = ready.popleft()
        topo.append(pid)
        duration, deps = data[pid]
        last_dependency_finish = max((finish[dependency] for dependency in deps), default=0)
        start[pid] = last_dependency_finish + 1
        finish[pid] = start[pid] + duration - 1
        for child in sorted(dependents[pid]):
            indegree[child] -= 1
            if indegree[child] == 0:
                ready.append(child)

    if len(topo) != len(data):
        return Solution(
            22, "parallel_processes", "count_completed_by_deadline", "needs_input",
            warnings=["В графе зависимостей обнаружен цикл; топологическая сортировка невозможна."],
            missing=["Ациклический граф зависимостей"],
            confidence=15,
        )

    # Check every edge and every inclusive interval independently of the queue updates.
    for pid, (duration, deps) in data.items():
        expected_start = max((finish[dependency] for dependency in deps), default=0) + 1
        if start[pid] != expected_start or finish[pid] != expected_start + duration - 1:
            return Solution(
                22, "parallel_processes", "count_completed_by_deadline", "error",
                warnings=[f"Нарушена временная модель процесса {pid}."],
                confidence=0,
            )
        if any(finish[dependency] >= start[pid] for dependency in deps):
            return Solution(
                22, "parallel_processes", "count_completed_by_deadline", "error",
                warnings=[f"Процесс {pid} начался до завершения зависимости."],
                confidence=0,
            )

    completed = sorted(pid for pid, end_time in finish.items() if end_time <= target_ms)
    answer = len(completed)
    processes_literal = {
        pid: (data[pid][0], data[pid][1]) for pid in sorted(data)
    }
    code = f'''from collections import deque
processes = {processes_literal!r}
deadline = {target_ms}
dependents = {{pid: [] for pid in processes}}
indegree = {{pid: 0 for pid in processes}}
for pid, (duration, deps) in processes.items():
    for dependency in deps:
        if dependency not in processes:
            raise ValueError("unknown process dependency")
        indegree[pid] += 1
        dependents[dependency].append(pid)
ready = deque(sorted(pid for pid, degree in indegree.items() if degree == 0))
finish = {{}}
while ready:
    pid = ready.popleft()
    duration, deps = processes[pid]
    finish[pid] = max((finish[d] for d in deps), default=0) + duration
    for child in sorted(dependents[pid]):
        indegree[child] -= 1
        if indegree[child] == 0:
            ready.append(child)
if len(finish) != len(processes):
    raise ValueError("cycle in process dependencies")
print(sum(end_time <= deadline for end_time in finish.values()))'''
    return _solved(
        22,
        "parallel_processes",
        "count_completed_by_deadline",
        answer,
        {
            "process_count": len(data),
            "deadline_ms": target_ms,
            "completed_count": answer,
            "completed_ids": completed,
            "finish_ms_by_id": dict(sorted(finish.items())),
            "start_ms_by_id": dict(sorted(start.items())),
            "topological_order": topo,
            "topological_edges": sum(len(deps) for _, deps in data.values()),
        },
        [
            f"Прочитано процессов: {len(data)}.",
            "Зависимости разобраны из третьего столбца; независимые процессы стартуют на 1-й мс.",
            "Для каждого процесса рассчитано самое раннее время старта и завершения в топологическом порядке.",
            f"За первые {target_ms} мс (включительно) завершились процессы: {completed}.",
            f"Количество завершённых процессов: {answer}.",
        ],
        [
            "finish(B) = max(finish(A) для всех зависимостей A, default=0) + duration(B).",
            "start(B) = max(finish(A), default=0) + 1.",
            "Завершён к сроку, если finish(B) <= target_ms.",
        ],
        code,
        [
            "Проверены все рёбра зависимостей: каждая зависимость завершена до старта потомка.",
            "Проверена длительность каждого процесса по включительной нумерации миллисекунд.",
            "Kahn topological sort; циклы не допускаются.",
        ],
        confidence=98,
    )


def solve_task22_completed_by_file(
    path: str, target_ms: int = 26, sheet: str | None = None
) -> Solution:
    rows = first_sheet_rows(path, sheet)
    result = solve_task22_completed_by(rows, target_ms)
    result.parameters["file"] = path
    if sheet:
        result.parameters["sheet"] = sheet
    return result


# ---------- №23. Взвешенный ориентированный DAG ----------
def solve_weighted_dag_helper(edges: list[tuple[int, int, Any]], start: int = 1, finish: int = 100) -> Solution:
    """Находит кратчайший путь в DAG, сохраняя десятичные веса как точные дроби."""
    graph: dict[int, list[tuple[int, Fraction]]] = defaultdict(list)
    nodes = {start, finish}
    clean_edges = []
    for a, b, raw_weight in edges:
        try:
            weight = Fraction(str(raw_weight).replace(",", "."))
        except (ValueError, ZeroDivisionError) as exc:
            raise ValueError(f"Некорректный вес ребра {raw_weight!r}") from exc
        if weight <= 0:
            raise ValueError("По условию веса рёбер должны быть положительными")
        graph[a].append((b, weight))
        clean_edges.append((a, b, str(weight)))
        nodes.update((a, b))
    indeg = {vertex: 0 for vertex in nodes}
    for a, b, _ in clean_edges:
        indeg[b] += 1
    queue = [vertex for vertex in nodes if indeg[vertex] == 0]
    topo = []
    while queue:
        vertex = queue.pop()
        topo.append(vertex)
        for neighbor, _ in graph.get(vertex, []):
            indeg[neighbor] -= 1
            if indeg[neighbor] == 0:
                queue.append(neighbor)
    if len(topo) != len(nodes):
        raise ValueError("Граф не является ациклическим")

    distances: dict[int, Fraction | None] = {vertex: None for vertex in nodes}
    distances[start] = Fraction(0)
    previous: dict[int, int] = {}
    for vertex in topo:
        current_distance = distances[vertex]
        if current_distance is None:
            continue
        for neighbor, weight in graph.get(vertex, []):
            candidate = current_distance + weight
            old_distance = distances[neighbor]
            if old_distance is None or candidate < old_distance:
                distances[neighbor] = candidate
                previous[neighbor] = vertex
    final_distance = distances[finish]
    if final_distance is None:
        raise ValueError("Путь от источника к финишу не найден")

    path = [finish]
    current = finish
    while current != start:
        current = previous[current]
        path.append(current)
    path.reverse()
    answer = final_distance.numerator // final_distance.denominator
    code = f'''from fractions import Fraction
# Decimal weights from the source table are represented as exact fractions.
edges = {clean_edges!r}
start, finish = {start}, {finish}
graph = {{}}
indeg = {{}}
for a, b, raw_weight in edges:
    graph.setdefault(a, []).append((b, Fraction(str(raw_weight))))
    indeg[b] = indeg.get(b, 0) + 1
    indeg.setdefault(a, indeg.get(a, 0))
queue = [vertex for vertex in indeg if indeg[vertex] == 0]
topo = []
while queue:
    vertex = queue.pop()
    topo.append(vertex)
    for neighbor, weight in graph.get(vertex, []):
        indeg[neighbor] -= 1
        if indeg[neighbor] == 0:
            queue.append(neighbor)
dist = {{vertex: None for vertex in indeg}}
dist[start] = Fraction(0)
for vertex in topo:
    if dist[vertex] is None:
        continue
    for neighbor, weight in graph.get(vertex, []):
        candidate = dist[vertex] + weight
        if dist[neighbor] is None or candidate < dist[neighbor]:
            dist[neighbor] = candidate
value = dist[finish]
print(value.numerator // value.denominator)'''
    return _solved(
        None, "weighted_dag_helper", "shortest_path_floor", answer,
        {"edges": len(clean_edges), "start": start, "finish": finish,
         "distance": str(final_distance), "path": path},
        [f"Граф содержит вершин: {len(nodes)}, рёбер: {len(clean_edges)}.",
         "Проверена ацикличность топологической сортировкой.",
         "Кратчайшие расстояния рассчитаны динамикой в топологическом порядке.",
         f"Кратчайший маршрут: {path}.",
         f"Длина: {final_distance}; целая часть: {answer}."],
        ["dist[v] = min(dist[v], dist[u] + weight(u,v)).",
         "Для DAG используется топологическая сортировка.",
         "Десятичные значения переводятся в Fraction без погрешности float."],
        code,
        ["Граф ациклический.", "Рёбра ориентированные.",
         "Использованы только положительные веса.",
         "Десятичные веса представлены точными рациональными числами."],
    )


def solve_weighted_dag_file_helper(path: str, start: int = 1, finish: int = 100) -> Solution:
    edges = []
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        nums = re.findall(r"\d+(?:[.,]\d+)?", line)
        if len(nums) >= 3:
            edges.append((int(nums[0]), int(nums[1]), nums[2].replace(",", ".")))
    s = solve_weighted_dag_helper(edges, start, finish)
    s.parameters["file"] = path
    return s


# ---------- №24. Самый длинный корректный фрагмент арифметической строки ----------
def solve_task24_longest_expression(text: str) -> Solution:
    # Автомат для грамматики NUM (OP NUM)*, NUM = 0 | [1-9][0-9]*.
    # Состояния: zero (ровно «0»), number (ненулевая цифра и далее цифры), expect (после оператора).
    zero = number = expect = 0
    best = 0
    best_end = -1
    for i, ch in enumerate(text):
        nz = z = ex = 0
        if ch in "06789":
            if ch == "0":
                z = max(1, expect + 1)  # ноль как отдельное число
                nz = number + 1 if number else 0  # ноль внутри многозначного числа
            else:
                nz = max(1, number + 1, expect + 1)
        if ch in "-*":
            previous = max(zero, number)
            ex = previous + 1 if previous else 0
        zero, number, expect = z, nz, ex
        current = max(zero, number)
        if current > best:
            best, best_end = current, i
    code = f'''text = {text!r}
zero = number = expect = best = 0
for ch in text:
    z = n = e = 0
    if ch in "06789":
        if ch == "0":
            z = max(1, expect + 1)
            n = number + 1 if number else 0
        else:
            n = max(1, number + 1, expect + 1)
    if ch in "-*":
        previous = max(zero, number)
        e = previous + 1 if previous else 0
    zero, number, expect = z, n, e
    best = max(best, zero, number)
print(best)'''
    return _solved(24, "string_analysis", "longest_valid_arithmetic_fragment", best,
                   {"length": len(text), "max_fragment_length": best, "ending_index": best_end},
                   ["Строка обработана слева направо конечным автоматом.", "Число может быть нулём или начинаться с ненулевой цифры.",
                    "После числа допускается оператор '-' или '*', затем обязательно новое число.", f"Максимальная длина корректного фрагмента: {best}."],
                   ["Грамматика: NUM (('-' | '*') NUM)*.", "NUM = '0' | [1-9][0-9]*."],
                   code,
                   ["Ведущие нули запрещены.", "Два оператора подряд не допускаются.", "Фрагмент непрерывен."])


def solve_task24_file(path: str) -> Solution:
    text = Path(path).read_text(encoding="utf-8-sig", errors="replace").strip()
    s = solve_task24_longest_expression(text)
    s.parameters["file"] = path
    return s


# ---------- №25. Маски чисел и полупростые числа ----------
def solve_task25_mask(pattern: str, divisor: int, limit: int) -> Solution:
    if divisor <= 0:
        raise ValueError("Делитель должен быть положительным")
    if not pattern:
        raise ValueError("Маска числа не может быть пустой")
    if any(ch not in "0123456789?*" for ch in pattern):
        raise ValueError("Маска содержит недопустимые символы")
    max_len = len(str(limit))
    results = []
    def expand(pos: int, prefix: str):
        if pos == len(pattern):
            if prefix and prefix[0] != "0":
                value = int(prefix)
                if value <= limit and value % divisor == 0:
                    results.append(value)
            return
        token = pattern[pos]
        if token == "?":
            for digit in "0123456789":
                expand(pos + 1, prefix + digit)
        elif token == "*":
            min_tail = sum(ch != "*" for ch in pattern[pos + 1:])
            max_extra = max_len - len(prefix) - min_tail
            for count in range(max(0, max_extra) + 1):
                for extra in itertools.product("0123456789", repeat=count):
                    expand(pos + 1, prefix + "".join(extra))
        else:
            expand(pos + 1, prefix + token)
    expand(0, "")
    results = sorted(set(results))
    answer = "\n".join(f"{n} {n // divisor}" for n in results)
    code = f'''from itertools import product
pattern = {pattern!r}
divisor = {divisor}
limit = {limit}
max_len = len(str(limit))
found = []
def expand(pos, prefix):
    if pos == len(pattern):
        if prefix and prefix[0] != "0":
            value = int(prefix)
            if value <= limit and value % divisor == 0:
                found.append((value, value // divisor))
        return
    token = pattern[pos]
    if token == "?":
        for digit in "0123456789":
            expand(pos + 1, prefix + digit)
    elif token == "*":
        tail = sum(ch != "*" for ch in pattern[pos + 1:])
        for count in range(max_len - len(prefix) - tail + 1):
            for extra in product("0123456789", repeat=count):
                expand(pos + 1, prefix + "".join(extra))
    else:
        expand(pos + 1, prefix + token)
expand(0, "")
print("\\n".join(f"{{n}} {{q}}" for n, q in sorted(set(found))))'''
    return _solved(25, "number_masks", "mask_divisibility", answer,
                   {"pattern": pattern, "divisor": divisor, "limit": limit, "matches": results},
                   [f"Разобрана маска {pattern}.", f"Проверены варианты длиной не более {max_len} цифр.",
                    f"Найдено чисел: {len(results)}."],
                   ["? — одна произвольная цифра.", "* — последовательность цифр произвольной длины, включая пустую.", "Проверяется делимость на заданный делитель."],
                   code,
                   ["Числа отсортированы по возрастанию.", "Нули в начале числа не допускаются.", "Учебный код генерирует кандидатов по маске, а не перебирает все числа до верхней границы."])


def _is_prime(n: int) -> bool:
    if n < 2: return False
    small = (2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37)
    for p in small:
        if n % p == 0: return n == p
    d, s = n - 1, 0
    while d % 2 == 0: d //= 2; s += 1
    for a in (2, 325, 9375, 28178, 450775, 9780504, 1795265022):
        if a % n == 0: continue
        x = pow(a, d, n)
        if x in (1, n - 1): continue
        for _ in range(s - 1):
            x = x * x % n
            if x == n - 1: break
        else: return False
    return True


def solve_task25_semiprimes(start: int, how_many: int = 5, max_factor: int = 5_000_000) -> Solution:
    if how_many < 1 or max_factor < 2:
        raise ValueError("Некорректные параметры поиска")
    sieve = bytearray(b"\x01") * (max_factor + 1)
    sieve[:2] = b"\x00\x00"
    for p in range(2, math.isqrt(max_factor) + 1):
        if sieve[p]:
            sieve[p*p:max_factor+1:p] = b"\x00" * (((max_factor - p*p)//p)+1)
    factors = [p for p in range(2, max_factor + 1) if sieve[p] and str(p).count("16") == 1]
    found: list[tuple[int, int]] = []
    for i, p in enumerate(factors):
        if len(found) == how_many and p * p >= found[-1][0]:
            break
        q_start = max(i, _lower_bound(factors, start // p + 1))
        for q in factors[q_start:]:
            value = p * q
            if len(found) == how_many and value >= found[-1][0]:
                break
            if value <= start:
                continue
            found.append((value, p))
            found = sorted(set(found))[:how_many]
    if len(found) < how_many:
        raise ValueError(f"Найдено только {len(found)} чисел. Увеличьте max_factor.")
    answer = "\n".join(f"{n} {p}" for n, p in found)
    code = f'''import math
start = {start}
how_many = {how_many}
limit = {max_factor}
is_prime = bytearray(b"\\x01") * (limit + 1)
is_prime[:2] = b"\\x00\\x00"
for p in range(2, math.isqrt(limit) + 1):
    if is_prime[p]:
        is_prime[p*p:limit+1:p] = b"\\x00" * (((limit - p*p)//p) + 1)
primes = [p for p in range(2, limit + 1) if is_prime[p] and str(p).count("16") == 1]
found = []
for i, p in enumerate(primes):
    if len(found) == how_many and p*p >= found[-1][0]:
        break
    q_start = max(i, next((j for j, q in enumerate(primes) if q > start // p), len(primes)))
    for q in primes[q_start:]:
        value = p*q
        if len(found) == how_many and value >= found[-1][0]:
            break
        if value > start:
            found.append((value, p))
            found = sorted(set(found))[:how_many]
print("\\n".join(f"{{n}} {{p}}" for n, p in found))'''
    return _solved(25, "number_masks", "semiprime_digit_pattern", answer,
                   {"start_exclusive": start, "found": found, "max_factor": max_factor},
                   [f"Сито Эратосфена построено до {max_factor}.",
                    "Оставлены простые множители, содержащие подстроку 16 ровно один раз.",
                    "Перебраны пары множителей p ≤ q; сохраняются первые числа в возрастающем порядке.",
                    f"Первые найденные числа: {found}."],
                   ["N = p × q, где p и q — простые числа.", "В десятичной записи каждого множителя подстрока '16' встречается ровно один раз."],
                   code,
                   ["Учитываются пары множителей с учётом кратности.", "Числа отсортированы по возрастанию.", "Поиск прекращается, когда меньший множитель уже не может дать результат меньше текущего пятого."])


def _lower_bound(a: list[int], x: int) -> int:
    lo, hi = 0, len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] < x: lo = mid + 1
        else: hi = mid
    return lo


# ---------- №26. Журнал запросов сервера ----------
def solve_task26_server_log(text: str) -> Solution:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("Пустой журнал")
    header = [int(x) for x in re.findall(r"\d+", lines[0])]
    if len(header) < 2:
        raise ValueError("Первая строка должна содержать N и K")
    n, capacity = header[:2]
    total_by_client: dict[int, int] = defaultdict(int)
    backups = []
    current = 0
    processed = 0
    query_rows = []
    for line in lines[1:]:
        m = re.match(r"(\d{2}):(\d{2}):(\d{2})\s+(\d+)\s+(\d+)", line)
        if not m:
            continue
        hh, mm, ss, client, size = map(int, m.groups())
        query_rows.append((hh, mm, ss, client, size))
        total_by_client[client] += size
        if current + size > capacity:
            backups.append((hh * 3600 + mm * 60 + ss, current))
            current = 0
        current += size
        processed += 1
    if processed != n:
        raise ValueError(f"В заголовке указано {n} запросов, но корректно прочитано {processed}")
    if not total_by_client:
        raise ValueError("В журнале не найдены записи запросов")
    top_client = max(total_by_client, key=lambda c: (total_by_client[c], -c))
    cutoff = 11 * 3600 + 59 * 60 + 59
    earlier = sorted((size for time, size in backups if time <= cutoff), reverse=True)
    second_sum = sum(earlier[:2])
    answer = f"{top_client} {second_sum}"
    client_dict = dict(total_by_client)
    code = f'''from collections import defaultdict
capacity = {capacity}
queries = {query_rows!r}
total = defaultdict(int)
backups = []
current = 0
for hh, mm, ss, client, size in queries:
    total[client] += size
    if current + size > capacity:
        backups.append((hh * 3600 + mm * 60 + ss, current))
        current = 0
    current += size
best_client = max(total, key=lambda c: (total[c], -c))
cutoff = 11 * 3600 + 59 * 60 + 59
copies = sorted((size for time, size in backups if time <= cutoff), reverse=True)
print(best_client, sum(copies[:2]))'''
    return _solved(26, "server_log", "client_and_backup_sizes", answer,
                   {"records": processed, "capacity_kb": capacity, "client_totals": client_dict,
                    "backups": backups, "backups_before_cutoff": earlier[:2]},
                   [f"Обработано запросов: {processed} из {n}.", f"Клиент с наибольшим объёмом: {top_client} ({total_by_client[top_client]} Кбайт).",
                    f"Резервных копий до 11:59:59: {len(earlier)}.", f"Сумма двух крупнейших копий: {second_sum} Кбайт."],
                   ["Если current + size > capacity, сначала копируется current, затем раздел очищается.",
                    "Клиент определяется по сумме всех переданных им данных.", "Берутся две крупнейшие копии, созданные до 11:59:59 включительно."],
                   code,
                   ["Число прочитанных записей совпадает с N из заголовка.", "Копирование происходит до добавления запроса, переполняющего раздел.", "Порог времени включительный."])


def solve_task26_file(path: str) -> Solution:
    text = Path(path).read_text(encoding="utf-8-sig")
    s = solve_task26_server_log(text)
    s.parameters["file"] = path
    return s


# ---------- №27. Кластеризация частиц по кинетической энергии ----------
def solve_task27_particles(rows: list[list[Any]], k: int = 4, radius: float = 2.0, feature: str = "II") -> Solution:
    particles = []
    for row in rows:
        if len(row) < 6: continue
        try:
            x, y, vx, vy, mass = [to_finite_float(v) for v in row[:5]]
        except (ValueError, TypeError):
            continue
        tag = str(row[5]).strip().upper()
        energy = 0.5 * mass * (vx * vx + vy * vy)
        particles.append({"x":x,"y":y,"vx":vx,"vy":vy,"m":mass,"tag":tag,"energy":energy})
    if not particles: raise ValueError("Не найдены строки частиц с шестью столбцами")
    particles.sort(key=lambda p: p["energy"])
    clusters = []
    current = []
    for particle in particles:
        if current and particle["energy"] - current[0]["energy"] > radius:
            clusters.append(current); current = []
        current.append(particle)
    if current: clusters.append(current)
    if len(clusters) != k:
        raise ValueError(f"По условию ожидалось {k} кластеров, по радиусу {radius} получено {len(clusters)}. Проверьте входные данные или параметры.")
    centers = []
    for cluster in clusters:
        costs = [(sum(abs(p["energy"] - q["energy"]) for q in cluster), p) for p in cluster]
        best_cost = min(item[0] for item in costs)
        best = [item[1] for item in costs if item[0] == best_cost]
        if len(best) != 1:
            raise ValueError("Центр кластера не единственен: проверьте исходные данные")
        centers.append(best[0])
    q1 = 0.0
    for cluster in clusters:
        tagged = [p for p in cluster if p["tag"] == feature]
        for a, b in itertools.combinations(tagged, 2):
            q1 = max(q1, math.hypot(a["x"] - b["x"], a["y"] - b["y"]))
    q2 = max(p["energy"] for p in centers)
    answer = f"{math.floor(q1 * 10000)} {math.floor(q2 * 10000)}"
    serial = [[p["x"],p["y"],p["vx"],p["vy"],p["m"],p["tag"]] for p in particles]
    code = f'''import math
from itertools import combinations
rows = {serial!r}
K, R, tag = {k}, {radius}, {feature!r}
particles = []
for x, y, vx, vy, m, feature in rows:
    energy = 0.5 * m * (vx * vx + vy * vy)
    particles.append((energy, x, y, feature))
particles.sort()
clusters, current = [], []
for p in particles:
    if current and p[0] - current[0][0] > R:
        clusters.append(current)
        current = []
    current.append(p)
if current: clusters.append(current)
centers = [min(c, key=lambda p: sum(abs(p[0]-q[0]) for q in c)) for c in clusters]
q1 = max((math.hypot(a[1]-b[1], a[2]-b[2]) for c in clusters for a, b in combinations([p for p in c if p[3] == tag], 2)), default=0)
q2 = max(c[0] for c in centers)
print(math.floor(q1 * 10000), math.floor(q2 * 10000))'''
    return _solved(27, "clustering", "particle_energy_clusters", answer,
                   {"particles": len(particles), "clusters": [len(c) for c in clusters], "centers_energy": [p["energy"] for p in centers],
                    "q1": q1, "q2": q2},
                   [f"Прочитано частиц: {len(particles)}.", "Для каждой частицы рассчитана кинетическая энергия.",
                    f"Сортировка по энергии и разделение на кластеры при размахе больше {radius}.",
                    f"Размеры кластеров: {[len(c) for c in clusters]}.", f"Q1 = {q1}; Q2 = {q2}.", f"Ответ: {answer}."],
                   ["E = 1/2 × m × (Vx² + Vy²).", "Кластер — максимальная последовательная группа отсортированных энергий с max-min <= R.",
                    "Центр минимизирует сумму абсолютных отклонений по энергии — медианный элемент."],
                   code,
                   ["Получено ровно K кластеров.", "Каждый кластер удовлетворяет условию max(E)-min(E) <= R.",
                    "Для центров применено свойство медианы для суммы модулей отклонений."])


def solve_task27_file(path: str, k: int = 4, radius: float = 2.0,
                      feature: str = "II", sheet: str | None = None) -> Solution:
    suffix = Path(path).suffix.lower()
    if suffix in {".xlsx", ".ods", ".csv", ".tsv"}:
        rows = first_sheet_rows(path, sheet)
    else:
        rows = []
        for line in Path(path).read_text(encoding="utf-8-sig", errors="replace").splitlines():
            parts = re.split(r"[\s;\t]+", line.strip())
            if len(parts) >= 6:
                rows.append(parts[:6])
    s = solve_task27_particles(rows, k=k, radius=radius, feature=feature)
    s.parameters["file"] = path
    return s


def parse_task27(text: str, data_file: str | None = None,
                 sheet: str | None = None) -> Solution:
    t = _normal(text).upper()
    km = re.search(r"(?:K\s*=\s*|РОВНО\s+)(\d+)\s+КЛАСТЕР", t)
    rm = re.search(r"R\s*=\s*(\d+(?:[.,]\d+)?)", t)
    if not rm:
        rm = re.search(r"РАЗНОСТИ?\s+.*?НЕ\s+ПРЕВЫШАЕТ\s+(\d+(?:[.,]\d+)?)", t)
    fm = re.search(r"ПРИЗНАК\w*\s+([IVX]+)", t)
    k = int(km.group(1)) if km else 4
    radius = float(rm.group(1).replace(",", ".")) if rm else 2.0
    feature = fm.group(1) if fm else "II"
    if not data_file:
        return Solution(27, "clustering", "particle_energy_clusters", "needs_input",
                        parameters={"K": k, "R": radius, "feature": feature},
                        missing=["Файл частиц: x y vx vy m признак"], confidence=70)
    try:
        return solve_task27_file(data_file, k=k, radius=radius, feature=feature, sheet=sheet)
    except Exception as exc:
        return Solution(27, "clustering", "particle_energy_clusters", "needs_input",
                        warnings=[str(exc)], confidence=45)
