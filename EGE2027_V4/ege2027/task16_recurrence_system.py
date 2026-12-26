"""Exact parser for the coupled F/G recurrence family used by the 2026 variant."""
from __future__ import annotations

import re
from fractions import Fraction

from .model import Solution


def _normalise_condition(text: str) -> str:
    value = (text.replace("\u00a0", " ").replace("\u202f", " ")
             .replace("−", "-").replace("–", "-").replace("—", "-")
             .replace("×", "*").replace("·", "*")
             .replace("≥", ">=").replace("≤", "<="))
    return re.sub(r"\s+", " ", value).strip()


def _integer(raw: str) -> int:
    return int(re.sub(r"\s+", "", raw))


def _required(pattern: str, text: str, label: str) -> re.Match[str]:
    match = re.search(pattern, text, re.IGNORECASE)
    if match is None:
        raise ValueError(f"Не удалось извлечь {label}")
    return match


def _condition(value: int, operator: str, boundary: int) -> bool:
    if operator == ">=":
        return value >= boundary
    if operator == ">":
        return value > boundary
    if operator == "<=":
        return value <= boundary
    if operator == "<":
        return value < boundary
    raise ValueError(f"Неподдерживаемое сравнение: {operator}")


def parse_task16_recurrence_system(text: str) -> Solution:
    """Решает F/G, включая G(n)=c+G(n+k), не используя глубокую рекурсию."""
    try:
        value = _normalise_condition(text)
        f_recursive = _required(
            r"\bF\s*\(\s*n\s*\)\s*=\s*F\s*\(\s*n\s*-\s*(?P<step>\d+)\s*\)"
            r"\s*\+\s*(?P<increment>\d+)\s*,?\s*если\s*n\s*(?P<op>>=|>)\s*(?P<limit>[\d ]+)",
            value, "первую ветвь F(n)",
        )
        f_terminal = _required(
            r"\bF\s*\(\s*n\s*\)\s*=\s*(?P<multiplier>\d+)\s*\*\s*"
            r"\(\s*G\s*\(\s*n\s*-\s*(?P<offset>\d+)\s*\)\s*"
            r"(?P<sign>[+-])\s*(?P<adjust>\d+)\s*\)\s*,?\s*"
            r"если\s*n\s*(?P<op><=|<)\s*(?P<limit>[\d ]+)",
            value, "базовую ветвь F(n) через G(n)",
        )
        g_direct = _required(
            r"\bG\s*\(\s*n\s*\)\s*=\s*n\s*/\s*(?P<divisor>\d+)\s*"
            r"\+\s*(?P<base_add>\d+)\s*,?\s*если\s*n\s*(?P<op>>=|>)\s*(?P<limit>[\d ]+)",
            value, "базовую ветвь G(n)",
        )
        g_forward = _required(
            r"\bG\s*\(\s*n\s*\)\s*=\s*(?P<increment>\d+)\s*\+\s*"
            r"G\s*\(\s*n\s*\+\s*(?P<step>\d+)\s*\)\s*,?\s*"
            r"если\s*n\s*(?P<op><=|<)\s*(?P<limit>[\d ]+)",
            value, "переход G(n) к большему аргументу",
        )
        requested = re.findall(r"\bF\s*\(\s*(\d+)\s*\)", value, re.IGNORECASE)
        if not requested:
            raise ValueError("Не найден аргумент искомой функции F(k)")
        n_start = int(requested[-1])

        f_step = _integer(f_recursive.group("step"))
        f_increment = _integer(f_recursive.group("increment"))
        f_limit = _integer(f_recursive.group("limit"))
        f_terminal_limit = _integer(f_terminal.group("limit"))
        f_multiplier = _integer(f_terminal.group("multiplier"))
        f_offset = _integer(f_terminal.group("offset"))
        f_adjust = _integer(f_terminal.group("adjust"))
        f_sign = f_terminal.group("sign")
        f_rec_op = f_recursive.group("op")
        f_base_op = f_terminal.group("op")

        g_divisor = _integer(g_direct.group("divisor"))
        g_base_add = _integer(g_direct.group("base_add"))
        g_limit = _integer(g_direct.group("limit"))
        g_step = _integer(g_forward.group("step"))
        g_increment = _integer(g_forward.group("increment"))
        g_direct_op = g_direct.group("op")
        g_forward_op = g_forward.group("op")
        g_forward_limit = _integer(g_forward.group("limit"))

        if f_step <= 0 or g_step <= 0 or g_divisor <= 0:
            raise ValueError("Шаги рекурсии и делитель должны быть положительными")
        if f_limit != f_terminal_limit or g_limit != g_forward_limit:
            raise ValueError("Границы ветвей одной функции не совпадают")
        if (f_rec_op, f_base_op) not in ((">=", "<"), (">", "<=")):
            raise ValueError("Ветви F(n) не образуют непротиворечивое разбиение")
        if (g_direct_op, g_forward_op) not in ((">=", "<"), (">", "<=")):
            raise ValueError("Ветви G(n) не образуют непротиворечивое разбиение")

        f_n = n_start
        f_steps = 0
        while _condition(f_n, f_rec_op, f_limit):
            f_n -= f_step
            f_steps += 1
            if f_steps > 10_000_000:
                raise ValueError("Слишком длинная цепочка F(n)")
        if not _condition(f_n, f_base_op, f_limit):
            raise ValueError("После свёртки F(n) аргумент не попал в базовую ветвь")

        g_start = f_n - f_offset
        g_n = g_start
        g_steps = 0
        while _condition(g_n, g_forward_op, g_limit):
            g_n += g_step
            g_steps += 1
            if g_steps > 10_000_000:
                raise ValueError("Слишком длинная цепочка G(n)")
        if not _condition(g_n, g_direct_op, g_limit):
            raise ValueError("После свёртки G(n) аргумент не попал в базовую ветвь")

        g_value = Fraction(g_n, g_divisor) + g_base_add + g_steps * g_increment
        terminal_value = f_multiplier * (
            g_value + f_adjust if f_sign == "+" else g_value - f_adjust
        )
        answer_value = terminal_value + f_steps * f_increment
        answer = (answer_value.numerator if answer_value.denominator == 1
                  else f"{answer_value.numerator}/{answer_value.denominator}")

        code = f'''from fractions import Fraction
f_n = {n_start}
f_steps = 0
while f_n {f_rec_op} {f_limit}:
    f_n -= {f_step}
    f_steps += 1
g_n = f_n - {f_offset}
g_steps = 0
while g_n {g_forward_op} {g_limit}:
    g_n += {g_step}
    g_steps += 1
g_value = Fraction(g_n, {g_divisor}) + {g_base_add} + g_steps * {g_increment}
answer = {f_multiplier} * (g_value {f_sign} {f_adjust}) + f_steps * {f_increment}
print(answer.numerator if answer.denominator == 1 else answer)'''
        from .core import verify_code
        code_ok, code_detail = verify_code(code, str(answer))
        if not code_ok:
            return Solution(
                16, "recurrence_system", "coupled_F_G_forward_chain", "error", answer,
                {"f_steps": f_steps, "g_steps": g_steps},
                ["Рекуррентные цепочки вычислены точной арифметикой."],
                ["F сводится к одному значению G; цепочка G(n+k) свёрнута итеративно."],
                code, [], [f"Codegen-exec: {code_detail}"],
                warnings=[f"Сгенерированный код не прошёл проверку: {code_detail}"],
                confidence=0, code_verified=False,
            )

        return Solution(
            16, "recurrence_system", "coupled_F_G_forward_chain", "solved", answer,
            {
                "requested_n": n_start,
                "f_terminal_n": f_n,
                "f_steps": f_steps,
                "g_start_n": g_start,
                "g_terminal_n": g_n,
                "g_steps": g_steps,
                "g_terminal_value": str(Fraction(g_n, g_divisor) + g_base_add),
                "f_boundary": f_limit,
                "g_boundary": g_limit,
            },
            [
                f"F({n_start}) свёрнута до F({f_n}) за {f_steps} переходов.",
                f"Базовая ветвь даёт F({f_n}) через G({g_start}).",
                f"G({g_start}) свёрнута до G({g_n}) за {g_steps} переходов.",
                f"Точное значение G({g_n}) = {g_value}.",
                f"Итог: {answer}.",
            ],
            [
                "Цепочки обрабатываются циклами; Python recursion limit не используется.",
                "Промежуточное деление вычисляется через fractions.Fraction без float.",
                "Условия ветвей и граничные значения проверяются до вычисления.",
            ],
            code,
            ["Сгенерированный код повторно исполняется в изолированном verify_code."],
            [
                f"F-цепочка: {f_steps} переходов; конечный аргумент {f_n}.",
                f"G-цепочка: {g_steps} переходов; конечный аргумент {g_n}.",
                "Codegen-exec: PASS.",
            ],
            confidence=100,
            why_algorithm="Итеративное свёртывание двух рекуррентных цепочек с точной дробной арифметикой.",
            code_verified=True,
        )
    except (ValueError, ZeroDivisionError, OverflowError) as exc:
        return Solution(
            16, "recurrence_system", "coupled_F_G_forward_chain", "needs_input",
            warnings=[str(exc)],
            missing=["Полные формулы обеих ветвей F(n) и G(n), границы и искомый аргумент."],
            confidence=25,
        )
