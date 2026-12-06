"""Terminal presentation layer. Plain output delegates to the legacy renderer."""
from __future__ import annotations

import ctypes
import os
import re
import shutil
import sys
import textwrap
from typing import Any, Sequence

from .catalog import LABELS, catalog_for_exam

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
_TOKEN_RE = re.compile(
    r"(?P<comment>#.*$)|(?P<string>'(?:[^'\\]|\\.)*'|\"(?:[^\"\\]|\\.)*\")|"
    r"(?P<number>\b\d+(?:\.\d+)?\b)|"
    r"(?P<keyword>\b(?:def|return|if|else|elif|for|while|in|import|from|as|class|"
    r"try|except|raise|with|lambda|and|or|not|True|False|None|break|continue)\b)",
    re.MULTILINE,
)
_STATUS_LABELS = {
    "solved": "SOLVED", "ok": "OK", "needs_input": "NEEDS INPUT",
    "partial": "PARTIAL", "error": "ERROR", "internal_error": "ERROR",
    "unsupported": "UNSUPPORTED",
}
_STATUS_ROLE = {
    "solved": "success", "ok": "success", "supported": "success",
    "needs_input": "warning", "partial": "warning",
    "error": "error", "internal_error": "error", "unsupported": "error",
}
_PALETTES = {
    "dark": {
        "success": "1;32", "warning": "1;33", "error": "1;31",
        "header": "1;36", "keyword": "1;35", "number": "1;33",
        "string": "1;32", "comment": "2", "dim": "2", "answer": "1;32",
    },
    "light": {
        "success": "92;1", "warning": "93;1", "error": "91;1",
        "header": "96;1", "keyword": "95;1", "number": "93",
        "string": "92", "comment": "2", "dim": "2", "answer": "92;1",
    },
    "mono": {},
}


def enable_windows_ansi(stream: Any = None) -> bool:
    """Enable Win10 VT processing; otherwise let the caller use plain output."""
    if os.name != "nt":
        return True
    try:
        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)
        mode = ctypes.c_uint()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            if kernel32.SetConsoleMode(handle, mode.value | 0x0004):
                return True
    except (AttributeError, OSError, TypeError):
        pass
    try:
        return os.system("") == 0
    except OSError:
        return False


def should_render_rich(
    stream: Any = None,
    color_mode: str = "auto",
    plain: bool = False,
    environ: dict[str, str] | None = None,
) -> bool:
    """Rich layout is TTY-only; explicit plain, never and NO_COLOR always win."""
    if plain or color_mode == "never" or color_mode not in {"auto", "always", "never"}:
        return False
    env = os.environ if environ is None else environ
    if "NO_COLOR" in env:
        return False
    target = sys.stdout if stream is None else stream
    try:
        if not target.isatty():
            return False
    except (AttributeError, OSError):
        return False
    if os.name == "nt" and not enable_windows_ansi(target):
        return False
    return True


def terminal_width(width: int | None = None, stream: Any = None) -> int:
    if width is not None:
        if width < 40:
            raise ValueError("--width должен быть не меньше 40")
        return min(width, 180)
    try:
        return max(40, min(180, shutil.get_terminal_size((100, 24)).columns))
    except OSError:
        return 100


def wrap_text(value: str, width: int) -> list[str]:
    """Wrap visible text without inserting terminal escapes."""
    if width < 1:
        raise ValueError("Ширина переноса должна быть положительной")
    if not value:
        return [""]
    result: list[str] = []
    for line in value.splitlines() or [""]:
        wrapped = textwrap.wrap(
            line, width=width, break_long_words=True, break_on_hyphens=False,
            replace_whitespace=False, drop_whitespace=True,
        )
        result.extend(wrapped or [""])
    return result


def _visible_len(value: str) -> int:
    return len(_ANSI_RE.sub("", value))


def _paint(value: str, role: str, enabled: bool, theme: str) -> str:
    code = _PALETTES.get(theme, _PALETTES["dark"]).get(role)
    return f"\x1b[{code}m{value}\x1b[0m" if enabled and code else value


def highlight_code(source: str, force_color: bool = False, theme: str = "dark") -> str:
    """Conservative stdlib regex syntax highlighting; plain mode returns source verbatim."""
    if not force_color or theme == "mono":
        return source

    def paint_match(match: re.Match[str]) -> str:
        return _paint(match.group(0), match.lastgroup or "", True, theme)

    return _TOKEN_RE.sub(paint_match, source)


def _frame(lines: Sequence[str], width: int, ascii_mode: bool) -> str:
    left, right, horizontal = ("+", "+", "-") if ascii_mode else ("┌", "┐", "─")
    bottom_left, bottom_right = ("+", "+") if ascii_mode else ("└", "┘")
    vertical = "|" if ascii_mode else "│"
    inner = width - 4
    output = [left + horizontal * (width - 2) + right]
    for line in lines:
        visible = _ANSI_RE.sub("", line)
        parts = wrap_text(visible, inner)
        for part in parts:
            display = line if len(parts) == 1 else part
            output.append(
                vertical + " " + display +
                " " * max(0, inner - _visible_len(display)) + " " + vertical
            )
    output.append(bottom_left + horizontal * (width - 2) + bottom_right)
    return "\n".join(output)


def render_plain(result: Any) -> str:
    """Byte-compatible legacy text renderer; do not normalize or decorate its output."""
    from .engine import render_solution
    return render_solution(result)


def render_rich(
    result: Any,
    *,
    recognized_text: str | None = None,
    ascii_mode: bool = False,
    theme: str = "dark",
    width: int | None = None,
    force_color: bool = False,
    stream: Any = None,
) -> str:
    """Render a result card without changing the solver's data model."""
    width = terminal_width(width, stream)
    color = force_color and theme != "mono"
    if not force_color and stream is not None:
        try:
            color = bool(stream.isatty()) and "NO_COLOR" not in os.environ and theme != "mono"
        except (AttributeError, OSError):
            color = False
    status = str(result.status)
    status_label = _STATUS_LABELS.get(status, status.upper())
    role = _STATUS_ROLE.get(status, "dim")
    confidence = max(0, min(100, int(getattr(result, "confidence", 0) or 0)))
    filled = max(0, min(10, round(confidence / 10)))
    cell_on, cell_off = ("#", ".") if ascii_mode else ("█", "░")
    bar = cell_on * filled + cell_off * (10 - filled)
    exam = getattr(result, "parameters", {}).get("exam", "ЕГЭ-2027")
    title = f"EGE2027 V4 · №{result.task if result.task is not None else '?'} · {result.family} · {exam}"
    lines: list[str] = [_paint(title, "header", color, theme)]
    lines.append(_paint(f"Статус: {status_label}   Разбор: [{bar}] {confidence}%", role, color, theme))
    lines.append(_paint("─ Ответ ─", "header", color, theme))
    answer = getattr(result, "answer", None)
    answer_text = "Ожидаются недостающие данные." if answer is None else str(answer)
    lines.extend(_paint(part, "answer", color, theme) for part in wrap_text(answer_text, width - 8))

    if recognized_text:
        lines.append(_paint("Распознано:", "header", color, theme))
        lines.extend(wrap_text(recognized_text, width - 8))
    if getattr(result, "steps", None):
        lines.append(_paint("─ Ход решения ─", "header", color, theme))
        for index, step in enumerate(result.steps, 1):
            lines.extend(wrap_text(f"{index}. {step}", width - 8))
    if getattr(result, "formulas", None):
        lines.append(_paint("─ Формулы ─", "header", color, theme))
        for formula in result.formulas:
            lines.extend(wrap_text(f"• {formula}", width - 8))
    lines.append(_paint("─ Проверка ─", "header", color, theme))
    verified = getattr(result, "code_verified", None)
    if verified is True:
        lines.append(_paint("Код исполнен; внутренняя проверка отмечена как пройденная.", "success", color, theme))
    elif verified is False:
        lines.append(_paint("Код не прошёл проверку.", "error", color, theme))
    else:
        lines.append("Исполнение generated code в этой сессии не подтверждено.")
    for item in getattr(result, "checks", []) or []:
        lines.extend(wrap_text(f"• {item}", width - 8))
    if getattr(result, "code", ""):
        lines.append(_paint("─ Python-код ─", "header", color, theme))
        for code_line in result.code.rstrip().splitlines():
            for part in wrap_text(code_line, width - 10):
                lines.append("  " + highlight_code(part, force_color=color, theme=theme))
    for title_key, attr in (("Предупреждения", "warnings"), ("Нужны данные", "missing")):
        values = getattr(result, attr, []) or []
        if values:
            lines.append(_paint(f"─ {title_key} ─", "header", color, theme))
            for value in values:
                lines.extend(wrap_text(f"• {value}", width - 8))
    lines.append(_paint("Enter — меню", "dim", color, theme))
    return _frame(lines, width, ascii_mode)


def _legacy_menu() -> str:
    return "\n".join([
        "1. Ввести условие задачи вручную (номер или AUTO; файлы №9/10/22/24/26/27)",
        "2. Демонстрация №7: объём аудиозаписи",
        "3. Демонстрация №7: экономия трафика изображений",
        "4. Демонстрация №7: время передачи изображения",
        "5. Демонстрация №11: максимальная мощность алфавита",
        "6. Демонстрация №14: неизвестная цифра в системе счисления",
        "7. Демонстрация №14: подсчёт нулевых цифр",
        "8. Демонстрация №14: поиск максимального параметра x",
        "9. Выполнить все демонстрации №7, №11 и №14",
        "10. Каталог заданий 1–27 и статус поддержки",
        "11. Запустить автоматические тесты",
        "0. Выход",
    ])


def render_menu(
    *, ascii_mode: bool = False, theme: str = "dark",
    width: int | None = None, force_color: bool = False,
) -> str:
    width = terminal_width(width)
    color = force_color and theme != "mono"
    compact = width < 76
    heading = "EGE2027 V4 · главное меню"
    sections = [
        _paint("СТАРТ", "header", color, theme),
        "  1  Решить задачу · номер 1–27 или AUTO",
        _paint("ДЕМОНСТРАЦИИ", "header", color, theme),
        "  2–8  Примеры №7, №11 и №14" if compact else "  2–8  Аудио, изображение, передача данных, алфавит и системы счисления",
        "  9  Все демонстрации",
        _paint("ИНСТРУМЕНТЫ", "header", color, theme),
        "  10  Каталог заданий",
        "  11  Автоматические тесты",
        "  0  Выход",
        _paint("ЛЕГЕНДА", "header", color, theme),
        _paint("  solved / ok — готов ответ", "success", color, theme),
        _paint("  needs_input / partial — требуются данные", "warning", color, theme),
        _paint("  error / unsupported — ошибка или нет решения", "error", color, theme),
        "Пример: solve --task 10 --text \"Сеть задана IP и маской...\"",
        _paint("Введите номер пункта. Для решения можно вставить условие целиком.", "dim", color, theme),
    ]
    return _frame([_paint(heading, "header", color, theme), *sections], width, ascii_mode)


def render_catalog_rich(
    exam: str = "2027", *, ascii_mode: bool = False,
    theme: str = "dark", width: int | None = None, force_color: bool = False,
) -> str:
    width = terminal_width(width)
    color = force_color and theme != "mono"
    mapping = catalog_for_exam(exam)
    compact = width < 86
    number_w, status_w, test_w = 4, (16 if compact else 18), 10
    family_w = max(12, min(56, width - number_w - status_w - test_w - 10))
    separator = "-" if ascii_mode else "─"
    lines = [_paint(f"КАТАЛОГ ЕГЭ · {exam}", "header", color, theme),
             f"{'№':<{number_w}} {'Семейство':<{family_w}} {'Статус':<{status_w}} {'Тесты':<{test_w}}",
             separator * min(width - 4, number_w + family_w + status_w + test_w + 3)]
    for number, (family, status) in mapping.items():
        parts = wrap_text(family, family_w)
        first = f"{number:02d}   {parts[0]:<{family_w}} "
        test_label = "T3 CASE OK" if status == "supported" else "T3 pending"
        status_text = f"{status.upper():<{status_w}} {test_label:<{test_w}}"
        lines.append(first + _paint(status_text, _STATUS_ROLE.get(status, "dim"), color, theme))
        lines.extend("     " + part for part in parts[1:])
    lines.append("Легенда: " + "; ".join(f"{key} — {value}" for key, value in LABELS.items()))
    lines.append("T3 pending: полный текущий прогон тестов для строки не подтверждён.")
    return _frame(lines, width, ascii_mode)


def render_catalog_plain(exam: str = "2027") -> str:
    from .catalog import render_catalog
    return render_catalog(exam)
