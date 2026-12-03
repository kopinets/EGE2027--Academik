"""Безопасные общие инструменты EGE2027. Не исполняет произвольный Python-код из условия."""
from __future__ import annotations
import ast
import math
import operator
import re
from typing import Any

DIGITS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def clean_int(text: str) -> int:
    value = re.sub(r"[\s\u00a0\u202f]", "", text)
    return int(value)


def ceil_div(a: int, b: int) -> int:
    return -(-a // b)


def bits_for_alphabet(size: int) -> int:
    if size < 1:
        raise ValueError("Мощность алфавита должна быть положительной")
    return max(1, (size - 1).bit_length())


def safe_integer_expression(source: str, *, max_power: int = 100_000, max_bits: int = 2_000_000) -> int:
    """Вычисляет только целочисленную арифметику из белого списка AST-узлов."""
    try:
        tree = ast.parse(source, mode="eval")
    except SyntaxError as exc:
        raise ValueError("Не удалось разобрать арифметическое выражение") from exc

    def visit(node: ast.AST) -> int:
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
            return node.value
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = visit(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Add, ast.Sub, ast.Mult, ast.Pow, ast.FloorDiv, ast.Mod)):
            left, right = visit(node.left), visit(node.right)
            if isinstance(node.op, ast.Add):
                result = left + right
            elif isinstance(node.op, ast.Sub):
                result = left - right
            elif isinstance(node.op, ast.Mult):
                result = left * right
            elif isinstance(node.op, ast.Pow):
                if right < 0 or right > max_power:
                    raise ValueError(f"Степень {right} выходит за безопасный предел")
                result = pow(left, right)
            elif isinstance(node.op, ast.FloorDiv):
                if right == 0:
                    raise ValueError("Деление на ноль")
                result = left // right
            else:
                if right == 0:
                    raise ValueError("Деление на ноль")
                result = left % right
            if result.bit_length() > max_bits:
                raise ValueError("Результат выражения слишком велик для безопасной обработки")
            return result
        raise ValueError(f"Недопустимая конструкция в выражении: {type(node).__name__}")

    return visit(tree)


def normalize_expression_text(text: str) -> str:
    """Нормализует типографские знаки и надстрочные степени, не пытаясь угадывать утраченные степени."""
    text = text.replace("×", "*").replace("⋅", "*").replace("·", "*")
    text = text.replace("−", "-").replace("–", "-").replace("—", "-")
    text = text.replace("÷", "/")
    supers = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹", "0123456789")
    # 7¹⁷⁰ -> 7**170; последовательность надстрочных цифр собирается целиком.
    text = re.sub(r"(\d+)([⁰¹²³⁴⁵⁶⁷⁸⁹]+)", lambda m: m.group(1) + "**" + m.group(2).translate(supers), text)
    text = re.sub(r"(?<!\*)\^(?!\*)", "**", text)
    return text


def count_base_digits(number: int, base: int, predicate) -> tuple[int, list[int]]:
    if not 2 <= base <= 36:
        raise ValueError("Основание должно находиться в диапазоне 2..36")
    if number < 0:
        raise ValueError("Для подсчёта цифр требуется неотрицательное число")
    digits: list[int] = []
    n = number
    if n == 0:
        digits = [0]
    else:
        while n:
            n, digit = divmod(n, base)
            digits.append(digit)
        digits.reverse()
    return sum(bool(predicate(d)) for d in digits), digits


def format_base_digits(number: int, base: int) -> str:
    if number == 0:
        return "0"
    if number < 0:
        return "-" + format_base_digits(-number, base)
    out = []
    while number:
        number, digit = divmod(number, base)
        out.append(DIGITS[digit])
    return "".join(reversed(out))


def explain_code(code: str) -> list[str]:
    """Поясняет строки учебного кода отдельным списком, не нумеруя сам код."""
    result = []
    for line in code.splitlines():
        source = line.strip()
        if not source or source.startswith("#"):
            continue
        if source.startswith("for value in range("):
            message = "Последовательно рассматриваем каждое число от начального до конечного."
        elif source.startswith("for "):
            message = "Перебираем все допустимые значения параметра."
        elif source.startswith("dp = [0]"):
            message = "Создаём таблицу динамики: в каждой ячейке будет число способов достичь соответствующего состояния."
        elif source.startswith("dp[start] = 1"):
            message = "Задаём начальное состояние: существует один пустой способ остаться в исходном числе."
        elif "dp[" in source and "+=" in source:
            message = "Добавляем число найденных способов в состояние, достижимое этой командой."
        elif source.startswith("tens, units ="):
            message = "Выделяем цифру десятков и цифру единиц текущего числа."
        elif source.startswith("swapped ="):
            message = "Строим число после перестановки двух последних цифр."
        elif source.startswith("start ="):
            message = "Записываем исходное число из условия."
        elif source.startswith("target ="):
            message = "Записываем конечное число, до которого нужно добраться."
        elif source.startswith("while ") and "bits" in source:
            message = "Увеличиваем количество бит, пока не выполнится условие кодирования или памяти."
        elif source.startswith("while ") and ("number" in source or "n > 0" in source):
            message = "Повторяем обработку разрядов, пока в числе остаются цифры."
        elif source.startswith("if "):
            message = "Проверяем условие задачи и выбираем нужную ветвь."
        elif "divmod(" in source:
            message = "Получаем частное и остаток: остаток является очередной цифрой системы счисления."
        elif "% base" in source or "% divisor" in source:
            message = "Получаем остаток от деления для проверки цифры или делимости."
        elif "//= base" in source or "//= " in source:
            message = "Удаляем обработанный разряд целочисленным делением."
        elif ".bit_length()" in source:
            message = "Находим минимальное количество бит, достаточное для кодирования алфавита."
        elif source.startswith("number =") or source.startswith("n ="):
            message = "Записываем исходное целое число, которое нужно разобрать на цифры."
        elif source.startswith("base ="):
            message = "Задаём основание системы счисления."
        elif source.startswith("count = int(number == 0)"):
            message = "Учитываем единственную цифру ноль, если само число равно нулю."
        elif source.startswith("count = 0"):
            message = "Создаём счётчик подходящих цифр и начинаем с нуля."
        elif source.startswith("width ="):
            message = "Задаём ширину изображения в пикселях."
        elif source.startswith("height ="):
            message = "Задаём высоту изображения в пикселях."
        elif source.startswith("depth ="):
            message = "Задаём глубину цвета или кодирования в битах."
        elif source.startswith("speed ="):
            message = "Задаём скорость передачи данных в битах за секунду."
        elif source.startswith("file_bits ="):
            message = "Вычисляем полный размер изображения в битах."
        elif source.startswith("frequency ="):
            message = "Задаём частоту дискретизации в герцах."
        elif source.startswith("seconds ="):
            message = "Задаём продолжительность записи в секундах."
        elif source.startswith("symbols ="):
            message = "Задаём число символов в одной записи."
        elif source.startswith("records ="):
            message = "Задаём количество записей, которые нужно сохранить."
        elif source.startswith("limit_bytes ="):
            message = "Переводим ограничение памяти в байты для точного сравнения."
        elif "bytes_per_record" in source or "bytes_per_id" in source:
            message = "Переводим биты в байты и округляем вверх отдельно для одной записи."
        elif "total_bits =" in source:
            message = "Вычисляем общий объём цифровых данных в битах."
        elif "total_bytes =" in source:
            message = "Умножаем объём одной записи на количество записей."
        elif "saved_bits =" in source:
            message = "Находим разницу между исходным и новым размером данных."
        elif "old_bits =" in source or "new_bits =" in source:
            message = "Вычисляем объём изображения: ширина × высота × глубина цвета."
        elif "bits_per_sample" in source:
            message = "Задаём глубину кодирования одного аудиоотсчёта."
        elif "channels =" in source:
            message = "Учитываем количество звуковых каналов: например, 2 для стерео."
        elif "frequency =" in source:
            message = "Задаём частоту дискретизации в герцах."
        elif "seconds =" in source:
            message = "Задаём длительность сообщения в секундах."
        elif "alphabet =" in source:
            message = "Задаём мощность алфавита — количество различных символов."
        elif "bits = 1" in source:
            message = "Начинаем с одного бита на символ и проверяем, сколько требуется."
        elif "2 ** bits" in source:
            message = "Сравниваем число доступных двоичных кодов с размером алфавита."
        elif "digit =" in source:
            message = "Сохраняем значение очередной цифры числа в выбранном основании."
        elif "count += 1" in source or "zeros += 1" in source:
            message = "Увеличиваем счётчик найденных цифр на единицу."
        elif source.startswith("print("):
            message = "Выводим ответ задачи."
        elif " = " in source:
            message = "Вычисляем значение и сохраняем его в переменную."
        else:
            message = "Выполняем следующий шаг алгоритма."
        result.append(f"Строка {len(result) + 1}: {message}")
    return result


def verify_code(code: str, expected: str | int) -> tuple[bool, str]:
    """Проверяет учебный код в ограниченном окружении.

    Разрешены только безопасные стандартные модули, которые используются
    сгенерированными решениями. Сетевые, файловые, системные и динамические
    модули не импортируются.
    """
    try:
        import importlib
        allowed_modules = {"itertools", "functools", "math", "collections", "re", "bisect", "decimal"}

        def safe_import(name, globals=None, locals=None, fromlist=(), level=0):
            root = name.split(".", 1)[0]
            if level != 0 or root not in allowed_modules:
                raise ImportError(f"Импорт модуля {name!r} запрещён проверяющей средой")
            return importlib.import_module(name)

        captured: list[str] = []
        safe_builtins = {
            "__import__": safe_import, "range": range, "len": len, "int": int,
            "str": str, "float": float, "bool": bool, "sum": sum, "min": min,
            "max": max, "abs": abs, "round": round, "enumerate": enumerate,
            "zip": zip, "set": set, "sorted": sorted, "list": list, "dict": dict,
            "tuple": tuple, "all": all, "any": any, "divmod": divmod,
            "bytearray": bytearray, "next": next, "print": lambda *args: captured.append(" ".join(map(str, args))),
        }
        compiled = compile(code, "<ege-solution>", "exec")
        namespace: dict[str, Any] = {"__builtins__": safe_builtins}
        exec(compiled, namespace, namespace)
        actual = captured[-1] if captured else None
        return actual == str(expected), f"Вывод учебного кода: {actual!r}; ожидается: {str(expected)!r}"
    except Exception as exc:
        return False, f"Учебный код не прошёл проверку: {type(exc).__name__}: {exc}"
