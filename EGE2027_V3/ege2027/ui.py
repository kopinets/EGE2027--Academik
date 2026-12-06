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
    "solved": "SOLVED", "ok": "OK", "supported": "SUPPORTED",
    "needs_input": "NEEDS INPUT", "partial": "PARTIAL",
    "file_partial": "FILE PARTIAL", "helper_only": "HELPER ONLY",
    "not_ready": "NOT READY", "error": "ERROR", "internal_error": "ERROR",
    "unsupported": "UNSUPPORTED",
}
_STATUS_ROLE = {
    "solved": "success", "ok": "success", "supported": "success",
    "needs_input": "warning", "partial": "warning",
    "file_partial": "warning", "helper_only": "warning",
    "not_ready": "error", "error": "error", "internal_error": "error",
    "unsupported": "error",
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


def current_width(stream: Any = None) -> int:
    """Read the visible terminal width on every call; never cache it."""
    columns: int | None = None
    if os.name == "nt":
        try:
            class _COORD(ctypes.Structure):
                _fields_ = [("X", ctypes.c_short), ("Y", ctypes.c_short)]

            class _SMALL_RECT(ctypes.Structure):
                _fields_ = [
                    ("Left", ctypes.c_short), ("Top", ctypes.c_short),
                    ("Right", ctypes.c_short), ("Bottom", ctypes.c_short),
                ]

            class _CONSOLE_SCREEN_BUFFER_INFO(ctypes.Structure):
                _fields_ = [
                    ("dwSize", _COORD),
                    ("dwCursorPosition", _COORD),
                    ("wAttributes", ctypes.c_ushort),
                    ("srWindow", _SMALL_RECT),
                    ("dwMaximumWindowSize", _COORD),
                ]

            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.GetStdHandle.restype = ctypes.c_void_p
            kernel32.GetStdHandle.argtypes = [ctypes.c_ulong]
            kernel32.GetConsoleScreenBufferInfo.restype = ctypes.c_int
            kernel32.GetConsoleScreenBufferInfo.argtypes = [
                ctypes.c_void_p, ctypes.POINTER(_CONSOLE_SCREEN_BUFFER_INFO)
            ]
            handle = kernel32.GetStdHandle(ctypes.c_ulong(-11).value)
            info = _CONSOLE_SCREEN_BUFFER_INFO()
            if kernel32.GetConsoleScreenBufferInfo(handle, ctypes.byref(info)):
                visible = int(info.srWindow.Right - info.srWindow.Left + 1)
                columns = visible if visible > 0 else int(info.dwSize.X)
        except (AttributeError, OSError, TypeError, ValueError):
            columns = None
    if columns is None:
        try:
            columns = int(shutil.get_terminal_size((100, 24)).columns)
        except (OSError, ValueError, TypeError):
            columns = 100
    return max(64, min(140, columns))


def terminal_width(width: int | None = None, stream: Any = None) -> int:
    """Resolve an explicit test/CLI width or measure the current console anew."""
    if width is not None:
        if width < 40:
            raise ValueError("--width должен быть не меньше 40")
        return max(64, min(140, int(width)))
    return current_width(stream)


def menu_width_changed(previous_width: int | None, current: int) -> bool:
    """Return whether a previously drawn menu must be cleared and redrawn."""
    return previous_width is not None and previous_width != current


def wrap_text(value: str, width: int) -> list[str]:
    """Wrap visible content text, never an already assembled frame."""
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


def _color_enabled(force_color: bool, theme: str) -> bool:
    return bool(force_color and theme != "mono" and "NO_COLOR" not in os.environ)


def _paint(value: str, role: str, enabled: bool, theme: str) -> str:
    code = _PALETTES.get(theme, _PALETTES["dark"]).get(role)
    return f"\x1b[{code}m{value}\x1b[0m" if enabled and code else value


def _exam_label(exam: Any) -> str:
    value = str(exam or "2027")
    if value in {"2027", "approved2027", "ЕГЭ-2027"}:
        return "ЕГЭ-2027"
    if value in {"legacy2026", "2026", "ЕГЭ-2026"}:
        return "ЕГЭ-2026"
    if value == "perspective":
        return "perspective"
    return value


def _status_bar(exam: Any, color: bool, theme: str, ascii_mode: bool = False) -> str:
    label = _exam_label(exam)
    python_version = f"{sys.version_info.major}.{sys.version_info.minor}"
    separator = " | " if ascii_mode else " · "
    return (
        _paint("EGE2027 V4", "header", color, theme)
        + _paint(f"{separator}4.0.0-dev{separator}карта: ", "dim", color, theme)
        + _paint(label, "header", color, theme)
        + _paint(f"{separator}offline{separator}Python {python_version}", "dim", color, theme)
    )


def _section_header(title: str, width: int, ascii_mode: bool) -> str:
    if ascii_mode:
        prefix, suffix, horizontal = "+- ", " -", "-"
    else:
        prefix, suffix, horizontal = "├─ ", " ─", "─"
    label = prefix + title + suffix
    if len(label) >= width:
        return _fit_line(label, width)
    return label + horizontal * (width - len(label))


def _fit_line(value: str, width: int) -> str:
    """Keep structural headings on one line; truncate text, not the frame."""
    visible = _ANSI_RE.sub("", value)
    if len(visible) <= width:
        return value
    return visible[:max(0, width - 1)] + "…"


def _append_wrapped(
    lines: list[str], value: str, width: int, *,
    role: str | None = None, color: bool = False, theme: str = "dark",
    prefix: str = "",
) -> None:
    available = max(1, width - len(prefix))
    for part in wrap_text(value, available):
        rendered = prefix + part
        lines.append(_paint(rendered, role, color, theme) if role else rendered)


def _frame(lines: Sequence[str], width: int, ascii_mode: bool) -> str:
    """Build fresh borders around pre-wrapped content; never wrap rendered lines."""
    left, right, horizontal = ("+", "+", "-") if ascii_mode else ("┌", "┐", "─")
    bottom_left, bottom_right = ("+", "+") if ascii_mode else ("└", "┘")
    vertical = "|" if ascii_mode else "│"
    inner = width - 4
    output = [left + horizontal * (width - 2) + right]
    for line in lines:
        visible_length = _visible_len(line)
        if visible_length > inner:
            raise ValueError(
                f"UI content line exceeds frame width: {visible_length}>{inner}"
            )
        output.append(
            vertical + " " + line +
            " " * (inner - visible_length) + " " + vertical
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
    elapsed_seconds: float | None = None,
    interactive: bool = False,
) -> str:
    """Render a result card without changing the solver's data model."""
    width = terminal_width(width, stream)
    color = _color_enabled(force_color, theme)
    if not force_color and stream is not None:
        try:
            color = bool(stream.isatty()) and "NO_COLOR" not in os.environ and theme != "mono"
        except (AttributeError, OSError):
            color = False
    status = str(result.status)
    status_label = _STATUS_LABELS.get(status, status.upper())
    role = _STATUS_ROLE.get(status, "dim")
    confidence = max(0, min(100, int(getattr(result, "confidence", 0) or 0)))
    filled = max(0, min(10, confidence // 10))
    cell_on, cell_off = ("#", ".") if ascii_mode else ("█", "░")
    bar = cell_on * filled + cell_off * (10 - filled)
    exam = getattr(result, "parameters", {}).get("exam", "2027")
    content_width = width - 8
    inner_width = width - 4
    title = f"№{result.task if result.task is not None else '?'} · {result.family} · {_exam_label(exam)}"

    lines: list[str] = [_fit_line(title, content_width)]
    status_line = (
        _paint("Статус:", "dim", color, theme) + " "
        + _paint(status_label, role, color, theme)
        + "   "
        + _paint("Уверенность:", "dim", color, theme) + " "
        + _paint(f"[{bar}] {confidence}%", role, color, theme)
    )
    lines.append(status_line)

    answer = getattr(result, "answer", None)
    answer_text = "Ожидаются недостающие данные." if answer is None else str(answer)
    lines.append(_section_header("Ответ", inner_width, ascii_mode))
    _append_wrapped(
        lines, answer_text, content_width,
        role="answer", color=color, theme=theme, prefix="  ",
    )

    if recognized_text:
        lines.append(_section_header("Распознано", inner_width, ascii_mode))
        _append_wrapped(lines, recognized_text, content_width, prefix="  ")
    if getattr(result, "steps", None):
        lines.append(_section_header("Ход решения", inner_width, ascii_mode))
        for index, step in enumerate(result.steps, 1):
            _append_wrapped(lines, f"{index}. {step}", content_width, prefix="  ")
    if getattr(result, "formulas", None):
        lines.append(_section_header("Формулы", inner_width, ascii_mode))
        for formula in result.formulas:
            _append_wrapped(lines, f"• {formula}", content_width, prefix="  ")

    lines.append(_section_header("Проверка", inner_width, ascii_mode))
    verified = getattr(result, "code_verified", None)
    if verified is True:
        _append_wrapped(
            lines, "Код исполнен; внутренняя проверка отмечена как пройденная.",
            content_width, role="success", color=color, theme=theme, prefix="  ",
        )
    elif verified is False:
        _append_wrapped(
            lines, "Код не прошёл проверку.", content_width,
            role="error", color=color, theme=theme, prefix="  ",
        )
    else:
        _append_wrapped(
            lines, "Исполнение generated code в этой сессии не подтверждено.",
            content_width, prefix="  ",
        )
    if elapsed_seconds is not None:
        elapsed = max(0.0, float(elapsed_seconds))
        lines.append(
            _paint("Время выполнения:", "dim", color, theme) + " "
            + _paint(f"{elapsed:.3f} с", "success", color, theme)
        )
    for item in getattr(result, "checks", []) or []:
        _append_wrapped(lines, f"• {item}", content_width, prefix="  ")

    if getattr(result, "code", ""):
        lines.append(_section_header("Python-код", inner_width, ascii_mode))
        for code_line in result.code.rstrip().splitlines():
            for part in wrap_text(code_line, max(1, content_width - 2)):
                lines.append("  " + highlight_code(part, force_color=color, theme=theme))

    for title_key, attr in (("Предупреждения", "warnings"), ("Нужны данные", "missing")):
        values = getattr(result, attr, []) or []
        if values:
            lines.append(_section_header(title_key, inner_width, ascii_mode))
            for value in values:
                _append_wrapped(lines, f"• {value}", content_width, prefix="  ")

    footer = ("Enter — вернуться в меню" if interactive
              else "Команда завершена · справка: EGE2027.py --help")
    lines.append(_paint(footer, "dim", color, theme))
    return _status_bar(exam, color, theme, ascii_mode) + "\n" + _frame(lines, width, ascii_mode)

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
    color = _color_enabled(force_color, theme)
    content_width = width - 8
    exam = "2027"
    compact = width < 76
    heading = "Главное меню"
    lines: list[str] = [_fit_line(heading, content_width)]

    for item, role in (
        ("СТАРТ", "header"),
        ("  1  Решить задачу · номер 1–27 или AUTO", None),
        ("ДЕМОНСТРАЦИИ", "header"),
        (
            "  2–8  Примеры №7, №11 и №14" if compact
            else "  2–8  Аудио, изображение, передача данных, алфавит и системы счисления",
            None,
        ),
        ("  9  Все демонстрации", None),
        ("ИНСТРУМЕНТЫ", "header"),
        ("  10  Каталог заданий", None),
        ("  11  Автоматические тесты", None),
        ("  0  Выход", None),
        ("ЛЕГЕНДА", "header"),
        ("  solved / ok — готов ответ", "success"),
        ("  needs_input / partial — требуются данные", "warning"),
        ("  error / unsupported — ошибка или нет решения", "error"),
        ("Пример: solve --task 13 --text \"Сеть задана IP и маской...\"", None),
    ):
        _append_wrapped(lines, item, content_width, role=role, color=color, theme=theme)

    lines.append(_paint("Enter — обновить экран · номер — выбрать пункт", "dim", color, theme))
    return _status_bar(exam, color, theme, ascii_mode) + "\n" + _frame(lines, width, ascii_mode)

def render_catalog_rich(
    exam: str = "2027", *, ascii_mode: bool = False,
    theme: str = "dark", width: int | None = None, force_color: bool = False,
    interactive: bool = False,
) -> str:
    width = terminal_width(width)
    color = _color_enabled(force_color, theme)
    mapping = catalog_for_exam(exam)
    inner_width = width - 4
    number_w, status_w, test_w = 2, (16 if width < 86 else 18), 10
    family_w = max(8, min(56, inner_width - number_w - status_w - test_w - 6))
    separator = "-" if ascii_mode else "─"
    display_exam = _exam_label(exam)
    header = (
        f"{'№':>{number_w}} {'Семейство':<{family_w}} "
        f"{'Статус':<{status_w}} {'Тесты':<{test_w}}"
    )
    lines = [
        _section_header(f"Каталог {display_exam}", inner_width, ascii_mode),
        header,
        separator * inner_width,
    ]
    for number, (family, status) in mapping.items():
        parts = wrap_text(family, family_w)
        test_label = "T3 CASE OK" if status == "supported" else "T3 pending"
        for index, part in enumerate(parts):
            first_cell = f"{number:>{number_w}}" if index == 0 else " " * number_w
            status_cell = status.upper() if index == 0 else ""
            test_cell = test_label if index == 0 else ""
            row = (
                f"{first_cell}  {part:<{family_w}} "
                f"{status_cell:<{status_w}} {test_cell:<{test_w}}"
            )
            lines.append(_paint(row, _STATUS_ROLE.get(status, "dim"), color, theme))
    legend = "Легенда: " + "; ".join(f"{key} — {value}" for key, value in LABELS.items())
    _append_wrapped(lines, legend, inner_width)
    _append_wrapped(
        lines, "T3 pending: полный текущий прогон тестов для строки не подтверждён.",
        inner_width,
    )
    footer = ("Enter — назад · номер задания указан в первой колонке" if interactive
              else "Каталог выведен · справка: EGE2027.py --help")
    _append_wrapped(lines, footer, inner_width, role="dim", color=color, theme=theme)
    return _status_bar(exam, color, theme, ascii_mode) + "\n" + _frame(lines, width, ascii_mode)

def render_catalog_plain(exam: str = "2027") -> str:
    from .catalog import render_catalog
    return render_catalog(exam)


def highlight_code(source: str, force_color: bool = False, theme: str = "dark") -> str:
    """Conservative stdlib regex syntax highlighting; plain mode returns source verbatim."""
    if not force_color or theme == "mono":
        return source

    def paint_match(match: re.Match[str]) -> str:
        return _paint(match.group(0), match.lastgroup or "", True, theme)

    return _TOKEN_RE.sub(paint_match, source)
