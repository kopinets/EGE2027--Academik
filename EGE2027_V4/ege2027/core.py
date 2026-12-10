"""Безопасные общие инструменты EGE2027. Не исполняет произвольный Python-код из условия."""
from __future__ import annotations
import ast
import base64
import json
import math
import re
import subprocess
import sys
from fractions import Fraction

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


def safe_fraction_expression(source: str, *, max_power: int = 100_000,
                             max_bits: int = 2_000_000) -> Fraction:
    """Точно вычисляет рациональное выражение из ограниченного набора AST-операций."""
    try:
        tree = ast.parse(source, mode="eval")
    except SyntaxError as exc:
        raise ValueError("Не удалось разобрать рациональное выражение") from exc

    def visit(node: ast.AST) -> Fraction:
        if isinstance(node, ast.Expression):
            return visit(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
            return Fraction(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = visit(node.operand)
            return value if isinstance(node.op, ast.UAdd) else -value
        if isinstance(node, ast.BinOp) and isinstance(
            node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow)
        ):
            left = visit(node.left)
            right = visit(node.right)
            if isinstance(node.op, ast.Add):
                result = left + right
            elif isinstance(node.op, ast.Sub):
                result = left - right
            elif isinstance(node.op, ast.Mult):
                result = left * right
            elif isinstance(node.op, ast.Div):
                if right == 0:
                    raise ValueError("Деление на ноль")
                result = left / right
            elif isinstance(node.op, ast.FloorDiv):
                if right == 0:
                    raise ValueError("Деление на ноль")
                result = Fraction(left // right)
            elif isinstance(node.op, ast.Mod):
                if right == 0:
                    raise ValueError("Деление на ноль")
                result = left - (left // right) * right
            else:
                if right.denominator != 1 or right < 0 or right > max_power:
                    raise ValueError("Степень должна быть целым числом в безопасном диапазоне")
                result = left ** int(right)
            if result.numerator.bit_length() > max_bits or result.denominator.bit_length() > max_bits:
                raise ValueError("Рациональный результат превышает безопасный размер")
            return result
        raise ValueError(f"Недопустимая конструкция в рациональном выражении: {type(node).__name__}")

    return visit(tree)


def floor_exact(value: int | Fraction) -> int:
    """Возвращает математическую целую часть, включая отрицательные значения."""
    return math.floor(value)


_ALLOWED_CODE_IMPORTS = {
    "math", "fractions", "functools", "itertools", "collections", "sys", "re",
}
_FORBIDDEN_CODE_NAMES = {
    "exec", "eval", "compile", "__import__", "input",
    "getattr", "setattr", "globals", "locals", "vars",
}
_ALLOWED_CODE_NODES = (
    ast.Module, ast.Import, ast.ImportFrom, ast.alias, ast.Expr,
    ast.Assign, ast.AnnAssign, ast.AugAssign, ast.Name, ast.Load, ast.Store,
    ast.Constant, ast.BinOp, ast.UnaryOp, ast.BoolOp, ast.Compare, ast.Call,
    ast.Attribute, ast.Subscript, ast.Slice, ast.List, ast.Tuple, ast.Set,
    ast.Dict, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp,
    ast.comprehension, ast.For, ast.While, ast.If, ast.IfExp, ast.With, ast.withitem,
    ast.FunctionDef, ast.arguments, ast.arg, ast.Return, ast.Lambda,
    ast.keyword, ast.Starred, ast.JoinedStr, ast.FormattedValue,
    ast.Pass, ast.Break, ast.Continue, ast.Raise, ast.Delete, ast.Del,
    ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod, ast.Pow,
    ast.BitAnd, ast.BitOr, ast.BitXor, ast.LShift, ast.RShift,
    ast.UAdd, ast.USub, ast.Invert, ast.Not, ast.And, ast.Or,
    ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE,
    ast.Is, ast.IsNot, ast.In, ast.NotIn,
)


def _validate_generated_code(
    code: str, *, allow_readonly_files: bool = False
) -> tuple[bool, str]:
    """Проверяет AST собственного учебного кода проекта.

    Чтение файлов разрешается только для verify_code с виртуальной картой файлов;
    запись и доступ к реальной файловой системе не предоставляются.
    """
    try:
        tree = ast.parse(code, mode="exec")
    except SyntaxError as exc:
        return False, f"Синтаксическая ошибка учебного кода: {exc}"

    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED_CODE_NODES):
            return False, f"Запрещённый AST-узел: {type(node).__name__}"
        if isinstance(node, ast.Name):
            readonly_open = allow_readonly_files and node.id == "open"
            if ((node.id in _FORBIDDEN_CODE_NAMES and not readonly_open)
                    or (node.id == "open" and not allow_readonly_files)
                    or node.id.startswith("__")):
                return False, f"Запрещённое имя в учебном коде: {node.id}"
        elif isinstance(node, ast.Attribute):
            if node.attr.startswith("__"):
                return False, f"Запрещённый dunder-атрибут: {node.attr}"
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name not in _ALLOWED_CODE_IMPORTS:
                    return False, f"Импорт {alias.name!r} не разрешён"
                if alias.asname and alias.asname.startswith("__"):
                    return False, "Dunder-псевдонимы импортов запрещены"
        elif isinstance(node, ast.ImportFrom):
            if node.level != 0 or node.module not in _ALLOWED_CODE_IMPORTS:
                return False, f"Импорт из {node.module!r} не разрешён"
            if any(alias.name == "*" or (alias.asname or "").startswith("__") for alias in node.names):
                return False, "Wildcard и dunder-импорты запрещены"
    if allow_readonly_files:
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)]
        open_names = [node for node in ast.walk(tree)
                      if isinstance(node, ast.Name) and node.id == "open"]
        if any(not any(call.func is name for call in calls) for name in open_names):
            return False, "Имя open разрешено только как вызов виртуального read-only файла"
    return True, "AST учебного кода прошёл allowlist"


def verify_code(code: str, expected: str | int, *, timeout_seconds: float = 10.0,
                max_output_bytes: int = 1_000_000,
                input_files: dict[str, str] | None = None) -> tuple[bool, str]:
    """Исполняет только собственный сгенерированный код в отдельном Python-процессе.

    Это регрессионная проверка шаблонов проекта, а не песочница для произвольного
    недоверенного кода. Перед запуском проверяется AST, дочерний Python стартует
    с -I -S, время и объём вывода ограничены.
    """
    if input_files is not None:
        if (not isinstance(input_files, dict)
                or any(not isinstance(path, str) or not path or len(path) > 1024 or "\x00" in path
                       for path in input_files)
                or any(not isinstance(content, str) for content in input_files.values())):
            return False, "Виртуальные файлы должны быть словарём непустых путей и текстового содержимого"
        input_bytes = sum(
            len(path.encode("utf-8")) + len(content.encode("utf-8"))
            for path, content in input_files.items()
        )
        if input_bytes > 1_000_000 or len(input_files) > 100:
            return False, "Виртуальный набор файлов превышает безопасный предел"
    else:
        input_files = {}

    valid, validation_message = _validate_generated_code(
        code, allow_readonly_files=bool(input_files)
    )
    if not valid:
        return False, validation_message

    timeout = min(max(float(timeout_seconds), 0.05), 10.0)
    output_limit = min(max(int(max_output_bytes), 1), 1_000_000)
    runner = r'''
import base64
import builtins
import io
import json
import sys
import traceback

MODULES = {"math", "fractions", "functools", "itertools", "collections", "sys", "re"}
LIMIT = __LIMIT__
TOTAL_OUTPUT_BYTES = 0

class LimitedTextIO(io.StringIO):
    def write(self, value):
        global TOTAL_OUTPUT_BYTES
        size = len(value.encode("utf-8"))
        if TOTAL_OUTPUT_BYTES + size > LIMIT:
            raise RuntimeError("превышен общий лимит вывода учебного кода")
        TOTAL_OUTPUT_BYTES += size
        return super().write(value)

def safe_import(name, globals=None, locals=None, fromlist=(), level=0):
    if level != 0 or name not in MODULES:
        raise ImportError("импорт запрещён проверяющей конфигурацией")
    return builtins.__import__(name, globals, locals, fromlist, level)

payload = json.loads(base64.b64decode(sys.stdin.buffer.read()).decode("utf-8"))
source = payload["code"]
VIRTUAL_FILES = payload.get("input_files", {})

def safe_open(file, mode="r", buffering=-1, encoding=None, errors=None,
              newline=None, closefd=True, opener=None):
    if mode not in ("r", "rt") or opener is not None or not closefd:
        raise PermissionError("доступны только виртуальные файлы в режиме чтения")
    if not isinstance(file, str) or file not in VIRTUAL_FILES:
        raise FileNotFoundError("файл отсутствует в виртуальном наборе verify_code")
    if encoding not in (None, "utf-8", "utf-8-sig"):
        raise ValueError("кодировка виртуального файла не поддерживается")
    content = VIRTUAL_FILES[file]
    if encoding == "utf-8-sig" and content.startswith("\ufeff"):
        content = content[1:]
    return io.StringIO(content, newline=newline)

for stream in (sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        stream.reconfigure(encoding="utf-8", errors="replace")
original_stdout = sys.stdout
original_stderr = sys.stderr
captured_stdout = LimitedTextIO()
captured_stderr = LimitedTextIO()
sys.stdout = captured_stdout
sys.stderr = captured_stderr
safe_builtins = {
    "__import__": safe_import,
    "abs": abs, "all": all, "any": any, "bool": bool,
    "chr": chr, "dict": dict, "divmod": divmod, "enumerate": enumerate,
    "filter": filter, "float": float, "int": int, "iter": iter,
    "len": len, "list": list, "map": map, "max": max, "min": min,
    "next": next, "ord": ord, "pow": pow, "print": print, "range": range,
    "reversed": reversed, "round": round, "set": set, "sorted": sorted,
    "str": str, "sum": sum, "tuple": tuple, "zip": zip, "bytearray": bytearray,
    "format": format,
    "Exception": Exception, "ValueError": ValueError, "TypeError": TypeError,
    "KeyError": KeyError, "IndexError": IndexError, "RuntimeError": RuntimeError,
    "PermissionError": PermissionError, "FileNotFoundError": FileNotFoundError,
    "StopIteration": StopIteration, "AssertionError": AssertionError,
    "OverflowError": OverflowError, "ZeroDivisionError": ZeroDivisionError,
}
if VIRTUAL_FILES:
    safe_builtins["open"] = safe_open
failed = False
error_text = ""
try:
    namespace = {"__builtins__": safe_builtins}
    exec(compile(source, "<ege2027-generated>", "exec"), namespace, namespace)
except BaseException:
    failed = True
    error_text = traceback.format_exc()
finally:
    sys.stdout = original_stdout
    sys.stderr = original_stderr

output = captured_stdout.getvalue()
error_output = captured_stderr.getvalue()
if failed:
    error_output += error_text
original_stdout.write(output)
if error_output:
    original_stderr.write(error_output[:LIMIT])
if failed:
    raise SystemExit(1)
'''
    runner = runner.replace("__LIMIT__", str(output_limit))
    try:
        process = subprocess.run(
            [sys.executable, "-I", "-S", "-c", runner],
            input=base64.b64encode(
                json.dumps({"code": code, "input_files": input_files}, ensure_ascii=False).encode("utf-8")
            ).decode("ascii"),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
            check=False,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except subprocess.TimeoutExpired:
        return False, f"Проверка учебного кода превысила лимит времени {timeout:.2f} с"
    except OSError as exc:
        return False, f"Не удалось запустить изолированный проверочный процесс: {exc}"

    stdout = process.stdout
    stderr = process.stderr
    output_size = len(stdout.encode("utf-8")) + len(stderr.encode("utf-8"))
    if output_size > output_limit:
        return False, f"Проверочный процесс превысил лимит вывода {output_limit} байт"
    if process.returncode != 0:
        detail = stderr.strip()[:4000] or f"код завершения {process.returncode}"
        return False, f"Учебный код завершился с ошибкой: {detail}"
    if stdout.endswith("\r\n"):
        actual = stdout[:-2]
    elif stdout.endswith("\n"):
        actual = stdout[:-1]
    else:
        actual = stdout
    expected_text = str(expected)
    if actual != expected_text:
        return False, f"Вывод учебного кода не совпал: получено {actual!r}; ожидается {expected_text!r}"
    return True, f"Вывод учебного кода совпал: {actual!r}; {validation_message}"
