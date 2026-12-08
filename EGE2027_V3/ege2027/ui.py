"""Terminal presentation layer. Plain output delegates to the legacy renderer."""
from __future__ import annotations

import ctypes
import io
import keyword
import os
import re
import shutil
import sys
import time
import textwrap
import tokenize
from typing import Any, Callable, Sequence

from .catalog import LABELS, catalog_for_exam

_ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
SCREEN_MODE_MENU = "menu"
SCREEN_MODE_CONTENT = "content"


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


def enable_vt_mode(stream: Any = None) -> bool:
    """Enable ENABLE_VIRTUAL_TERMINAL_PROCESSING for the selected Windows stream."""
    if os.name != "nt":
        return True
    target = sys.stdout if stream is None else stream
    try:
        from ctypes import wintypes
        try:
            import msvcrt
            handle = wintypes.HANDLE(msvcrt.get_osfhandle(target.fileno()))
        except (AttributeError, OSError, TypeError, ValueError):
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            kernel32.GetStdHandle.restype = wintypes.HANDLE
            kernel32.GetStdHandle.argtypes = (wintypes.DWORD,)
            handle = kernel32.GetStdHandle(wintypes.DWORD(-11).value)

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.GetConsoleMode.argtypes = (
            wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)
        )
        kernel32.GetConsoleMode.restype = wintypes.BOOL
        kernel32.SetConsoleMode.argtypes = (wintypes.HANDLE, wintypes.DWORD)
        kernel32.SetConsoleMode.restype = wintypes.BOOL

        mode = wintypes.DWORD()
        if not handle or not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False
        enabled_mode = mode.value | 0x0004
        if enabled_mode == mode.value:
            return True
        return bool(kernel32.SetConsoleMode(handle, enabled_mode))
    except Exception:
        return False


def enable_windows_ansi(stream: Any = None) -> bool:
    """Backward-compatible name for the Windows VT-mode initializer."""
    return enable_vt_mode(stream)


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
        return bool(target.isatty())
    except (AttributeError, OSError):
        return False


def should_clear_screen(
    current_mode: str,
    next_mode: str,
    resize: bool = False,
) -> bool:
    """Return whether a screen transition should clear the visible terminal."""
    if resize:
        return True
    if current_mode == SCREEN_MODE_MENU and next_mode == SCREEN_MODE_CONTENT:
        return False
    if current_mode == SCREEN_MODE_CONTENT and next_mode == SCREEN_MODE_MENU:
        return True
    if current_mode == SCREEN_MODE_MENU and next_mode == SCREEN_MODE_MENU:
        return True
    return False


def clear_screen(
    stream: Any = None,
    *,
    plain: bool = False,
    color_mode: str = "auto",
    environ: dict[str, str] | None = None,
    preserve_scrollback: bool = False,
) -> bool:
    """Clear the viewport, optionally moving its visible rows into scrollback."""
    target = sys.stdout if stream is None else stream
    if not should_render_rich(
        stream=target, color_mode=color_mode, plain=plain, environ=environ
    ):
        return False

    vt_ok = enable_vt_mode(target)
    if vt_ok:
        try:
            if preserve_scrollback:
                try:
                    screen_height = shutil.get_terminal_size(fallback=(80, 24)).lines
                except OSError:
                    screen_height = 24
                screen_height = max(1, min(500, int(screen_height)))
                target.write(f"\x1b[{screen_height};1H")
                target.write("\n" * screen_height)
            target.write("\x1b[2J\x1b[H")
            target.flush()
            return True
        except Exception:
            pass

    if os.name == "nt":
        try:
            return os.system("cls") == 0
        except Exception:
            return False
    return False


def write_rich_screen(
    content: str,
    stream: Any = None,
    *,
    plain: bool = False,
    color_mode: str = "auto",
    environ: dict[str, str] | None = None,
    current_mode: str = SCREEN_MODE_MENU,
    next_mode: str = SCREEN_MODE_MENU,
    resize: bool = False,
) -> bool:
    """Apply transition-aware clearing, then write one rich screen."""
    target = sys.stdout if stream is None else stream
    if should_clear_screen(current_mode, next_mode, resize=resize):
        preserve_scrollback = resize or (
            current_mode == SCREEN_MODE_CONTENT
            and next_mode == SCREEN_MODE_MENU
        )
        if not clear_screen(
            stream=target,
            plain=plain,
            color_mode=color_mode,
            environ=environ,
            preserve_scrollback=preserve_scrollback,
        ):
            return False
    try:
        target.write(content)
        if not content.endswith("\n"):
            target.write("\n")
        target.flush()
        return True
    except Exception:
        return False


def wait_for_action_or_resize(
    prompt: str,
    current_width: int,
    *,
    stream: Any = None,
    color_mode: str = "auto",
    plain: bool = False,
    environ: dict[str, str] | None = None,
) -> tuple[str, int | None]:
    """Wait for Enter/a key or return when an interactive Windows TTY is resized."""
    target = sys.stdout if stream is None else stream
    rich = should_render_rich(
        stream=target,
        color_mode=color_mode,
        plain=plain,
        environ=environ,
    )
    if not (rich and os.name == "nt" and sys.stdin.isatty()):
        value = input(prompt).strip()
        return ("KEY", value) if value else ("ENTER", None)

    import msvcrt

    buffer = ""
    active_width = current_width
    target.write(prompt)
    target.flush()
    while True:
        if not msvcrt.kbhit():
            time.sleep(0.05)
            measured_width = get_terminal_width(stream=target)
            if menu_width_changed(active_width, measured_width):
                return "RESIZE", measured_width
            continue

        character = msvcrt.getwch()
        if character in ("\x00", "\xe0"):
            msvcrt.getwch()
            continue
        if character in ("\r", "\n"):
            target.write("\n")
            target.flush()
            return ("KEY", buffer.strip()) if buffer.strip() else ("ENTER", None)
        if character == "\x03":
            raise KeyboardInterrupt
        if character == "\b":
            if buffer:
                buffer = buffer[:-1]
                target.write("\b \b")
                target.flush()
            continue
        if character.isprintable():
            buffer += character
            target.write(character)
            target.flush()


def show_screen(
    renderer: Callable[[int], str],
    prompt: str,
    *,
    stream: Any = None,
    color_mode: str = "auto",
    plain: bool = False,
    width: int | None = None,
    wait: bool = True,
    environ: dict[str, str] | None = None,
    current_mode: str = SCREEN_MODE_MENU,
) -> tuple[str, str | None]:
    """
    Render one logical screen and keep it resize-safe until Enter/a key.

    Rich TTYs clear and rebuild after every detected width change. Plain and
    redirected streams only print once and never receive terminal escapes.
    """
    target = sys.stdout if stream is None else stream
    rich = should_render_rich(
        stream=target,
        color_mode=color_mode,
        plain=plain,
        environ=environ,
    )
    active_width = terminal_width(width, stream=target)

    if not rich:
        rendered = renderer(active_width)
        target.write(rendered)
        if not rendered.endswith("\n"):
            target.write("\n")
        target.flush()
        if not wait:
            return "ENTER", None
        value = input(prompt).strip()
        return ("KEY", value) if value else ("ENTER", None)

    resize = False
    while True:
        rendered = renderer(active_width)
        if not write_rich_screen(
            rendered,
            stream=target,
            color_mode=color_mode,
            plain=plain,
            environ=environ,
            current_mode=current_mode,
            next_mode=SCREEN_MODE_CONTENT,
            resize=resize,
        ):
            return "UNAVAILABLE", None
        resize = False
        if not wait:
            return "ENTER", None

        action, new_width = wait_for_action_or_resize(
            prompt,
            active_width,
            stream=target,
            color_mode=color_mode,
            plain=plain,
            environ=environ,
        )
        if action == "RESIZE" and new_width is not None:
            active_width = terminal_width(new_width, stream=target)
            resize = True
            continue
        return action, new_width if action == "KEY" else None


def current_width(stream: Any = None) -> int:
    """Measure the visible terminal window (not the backing screen buffer)."""
    columns: int | None = None
    target = sys.stdout if stream is None else stream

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

            try:
                import msvcrt
                handle = ctypes.c_void_p(msvcrt.get_osfhandle(target.fileno()))
            except (AttributeError, OSError, TypeError, ValueError):
                handle = kernel32.GetStdHandle(ctypes.c_ulong(-11).value)

            info = _CONSOLE_SCREEN_BUFFER_INFO()
            if handle and kernel32.GetConsoleScreenBufferInfo(handle, ctypes.byref(info)):
                visible = int(info.srWindow.Right - info.srWindow.Left + 1)
                columns = visible if visible > 0 else None
        except (AttributeError, OSError, TypeError, ValueError, OverflowError):
            columns = None

    if columns is None:
        try:
            columns = int(os.get_terminal_size(target.fileno()).columns)
        except (AttributeError, OSError, TypeError, ValueError):
            try:
                columns = int(shutil.get_terminal_size((80, 24)).columns)
            except (OSError, ValueError, TypeError):
                columns = 80

    return max(64, min(200, columns))


def get_terminal_width(
    override: int | None = None, stream: Any = None,
) -> int:
    """Return the current visible console width, clamped to 64–200 columns."""
    if override is not None:
        requested = int(override)
        if requested < 40:
            raise ValueError("--width должен быть не меньше 40")
        return max(64, min(200, requested))
    return current_width(stream)


def terminal_width(width: int | None = None, stream: Any = None) -> int:
    """Resolve a test/CLI override or measure the visible terminal window."""
    if width is not None:
        requested = int(width)
        if requested < 40:
            raise ValueError("--width должен быть не меньше 40")
        return max(64, min(200, requested))
    return get_terminal_width(stream=stream)


def menu_width_changed(previous_width: int | None, current: int) -> bool:
    """Return whether a previously drawn menu must be cleared and redrawn."""
    return previous_width is not None and previous_width != current


def wrap_text(value: str, width: int) -> list[str]:
    """Wrap text at a fixed width; retained for code fragments and compatibility."""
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


def wrap_words(value: str, width: int) -> list[str]:
    """Wrap prose at whitespace boundaries without truncating or splitting words."""
    if width < 1:
        raise ValueError("Ширина переноса должна быть положительной")
    if not value:
        return [""]
    output: list[str] = []
    for source_line in value.splitlines() or [""]:
        words = source_line.split()
        if not words:
            output.append("")
            continue
        current = ""
        for word in words:
            candidate = word if not current else current + " " + word
            if current and len(candidate) > width:
                output.append(current)
                current = word
            else:
                current = candidate
        output.append(current)
    return output


def _visible_len(value: str) -> int:
    return len(_ANSI_RE.sub("", value))


def _color_enabled(force_color: bool, theme: str) -> bool:
    return bool(force_color and theme != "mono" and "NO_COLOR" not in os.environ)


def _paint(value: str, role: str, enabled: bool, theme: str) -> str:
    code = _PALETTES.get(theme, _PALETTES["dark"]).get(role)
    return f"\x1b[{code}m{value}\x1b[0m" if enabled and code else value


class ColorTheme:
    """Semantic ANSI theme with optional truecolor accents and strict plain fallback."""

    RGB = {
        "header": (80, 190, 255),
        "success": (92, 210, 135),
        "warning": (245, 190, 70),
        "error": (245, 95, 95),
        "answer": (105, 235, 145),
        "dim": (135, 145, 160),
        "keyword": (210, 130, 255),
        "string": (120, 220, 145),
        "number": (245, 190, 90),
        "comment": (125, 135, 150),
    }

    def __init__(
        self, enabled: bool = True, theme: str = "dark",
        truecolor: bool | None = None,
    ) -> None:
        self.enabled = bool(enabled and theme != "mono" and "NO_COLOR" not in os.environ)
        terminal_hint = (
            os.environ.get("COLORTERM", "").lower() in {"truecolor", "24bit"}
            or bool(os.environ.get("WT_SESSION"))
        )
        self.truecolor = bool(self.enabled and (terminal_hint if truecolor is None else truecolor))
        self.theme = theme

    def paint(self, value: str, role: str, *, bold: bool = False) -> str:
        if not self.enabled or not value:
            return value
        rgb = self.RGB.get(role)
        if self.truecolor and rgb is not None:
            prefix = "1;" if bold else ""
            r, g, b = rgb
            return f"\x1b[{prefix}38;2;{r};{g};{b}m{value}\x1b[0m"
        return _paint(value, role, True, self.theme)


class TerminalWidth:
    """Small facade for live terminal width measurements."""

    @staticmethod
    def get(stream: Any = None) -> int:
        return get_terminal_width(stream=stream)

    @staticmethod
    def resolve(width: int | None = None, stream: Any = None) -> int:
        return terminal_width(width, stream)


def _exam_label(exam: Any) -> str:
    value = str(exam or "2027")
    if value in {"2027", "approved2027", "ЕГЭ-2027"}:
        return "ЕГЭ-2027"
    if value in {"legacy2026", "2026", "ЕГЭ-2026"}:
        return "ЕГЭ-2026"
    if value == "perspective":
        return "perspective"
    return value


def prepare_status_bar(
    width: int, exam: Any = "2027", version: str = "4.0.0-dev",
    python_version: str | None = None, ascii_mode: bool = False,
) -> str:
    """Choose the status-bar detail level from the outer terminal width."""
    label = _exam_label(exam)
    separator = " | " if ascii_mode else " · "
    py_version = python_version or f"{sys.version_info.major}.{sys.version_info.minor}"
    if width >= 120:
        return (
            f"EGE2027 V4{separator}{version}{separator}карта: {label}"
            f"{separator}offline{separator}Python {py_version}"
        )
    if width >= 80:
        return f"EGE2027 V4{separator}{version}{separator}{label}{separator}offline"
    return f"EGE2027 V4{separator}offline"


def _status_bar(
    exam: Any, color: bool, theme: str, ascii_mode: bool = False,
    version: str = "4.0.0-dev", python_version: str | None = None,
    width: int | None = None,
) -> str:
    resolved = get_terminal_width() if width is None else width
    label = _exam_label(exam)
    py_version = python_version or f"{sys.version_info.major}.{sys.version_info.minor}"
    separator = " | " if ascii_mode else " · "
    accent = ColorTheme(color, theme)

    if resolved >= 120:
        bar = (
            accent.paint("EGE2027 V4", "header", bold=True)
            + _paint(f"{separator}{version}{separator}карта: ", "dim", color, theme)
            + accent.paint(label, "header", bold=True)
            + _paint(f"{separator}offline{separator}Python {py_version}", "dim", color, theme)
        )
    elif resolved >= 80:
        bar = (
            accent.paint("EGE2027 V4", "header", bold=True)
            + _paint(f"{separator}{version}{separator}", "dim", color, theme)
            + accent.paint(label, "header", bold=True)
            + _paint(f"{separator}offline", "dim", color, theme)
        )
    else:
        bar = (
            accent.paint("EGE2027 V4", "header", bold=True)
            + _paint(f"{separator}offline", "dim", color, theme)
        )

    visible_length = len(prepare_status_bar(
        resolved, exam, version, py_version, ascii_mode,
    ))
    inner_width = max(0, resolved - 4)
    return bar + (" " * max(0, inner_width - visible_length))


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
    for part in wrap_words(value, available):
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
        padded = line + " " * (inner - visible_length)
        if _visible_len(padded) != inner:
            raise AssertionError("UI frame content width invariant violated")
        output.append(vertical + " " + padded + " " + vertical)
    output.append(bottom_left + horizontal * (width - 2) + bottom_right)
    return "\n".join(output)


class PanelBuilder:
    """Frame builder; wraps source content before the frame is composed."""

    @staticmethod
    def build_frame(
        content: Sequence[str], title: str, width: int,
        *, ascii_mode: bool = False, color: bool = False, theme: str = "dark",
    ) -> str:
        resolved = terminal_width(width)
        inner = resolved - 4
        lines = [_section_header(title, inner, ascii_mode)]
        for value in content:
            _append_wrapped(lines, str(value), inner, prefix="  ")
        return _frame(lines, resolved, ascii_mode)


def build_frame(
    content: Sequence[str], title: str, width: int,
    *, ascii_mode: bool = False, color: bool = False, theme: str = "dark",
) -> str:
    return PanelBuilder.build_frame(
        content, title, width, ascii_mode=ascii_mode, color=color, theme=theme,
    )


def _answer_spotlight(
    value: str, inner_width: int, ascii_mode: bool, color: bool, theme: str,
) -> list[str]:
    if ascii_mode:
        top_left, top_right, bottom_left, bottom_right = "+", "+", "+", "+"
        horizontal, vertical = "=", "|"
    else:
        top_left, top_right, bottom_left, bottom_right = "╔", "╗", "╚", "╝"
        horizontal, vertical = "═", "║"
    border_width = max(8, inner_width)
    top = top_left + horizontal * (border_width - 2) + top_right
    bottom = bottom_left + horizontal * (border_width - 2) + bottom_right
    raw_lines: list[str] = []
    header = "ОТВЕТ"
    raw_lines.append(vertical + header.center(border_width - 2) + vertical)
    available = max(1, border_width - 10)
    answer_parts = wrap_words(value, available)
    for part in answer_parts:
        display = f">>> {part} <<<"
        raw_lines.append(vertical + display.center(border_width - 2) + vertical)
    if color:
        emphasis = "[1;32;7m"
        highlighted: list[str] = []
        for line in raw_lines:
            if ">>>" not in line:
                highlighted.append(line)
                continue
            text = line[1:-1].strip()
            padding = max(0, border_width - 2 - len(text))
            left_padding = padding // 2
            right_padding = padding - left_padding
            highlighted.append(
                vertical + " " * left_padding + emphasis + text + "[0m"
                + " " * right_padding + vertical
            )
        raw_lines = highlighted
    return [top, *raw_lines, bottom]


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

    lines: list[str] = []
    _append_wrapped(lines, title, content_width)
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
    lines.extend(_answer_spotlight(answer_text, inner_width, ascii_mode, color, theme))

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
        lines.append(_section_header("PYTHON-КОД", inner_width, ascii_mode))
        code_width = max(1, min(80, content_width - 10))
        for line_number, code_line in enumerate(result.code.rstrip().splitlines(), 1):
            parts = wrap_text(code_line, code_width)
            for part_index, part in enumerate(parts):
                number = f"{line_number:02d}" if part_index == 0 else "  "
                prefix = _paint(f"  {number} | ", "dim", color, theme)
                lines.append(prefix + highlight_code(part, force_color=color, theme=theme))

    for title_key, attr in (("Предупреждения", "warnings"), ("Нужны данные", "missing")):
        values = getattr(result, attr, []) or []
        if values:
            lines.append(_section_header(title_key, inner_width, ascii_mode))
            for value in values:
                _append_wrapped(lines, f"• {value}", content_width, prefix="  ")

    footer = ("Enter — вернуться в меню" if interactive
              else "Команда завершена · справка: EGE2027.py --help")
    lines.append(_paint(footer, "dim", color, theme))
    lines.insert(
        0, _status_bar(exam, color, theme, ascii_mode, width=width)
    )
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


def _menu_line(
    item: str, role: str | None, color: bool, theme: str,
) -> str:
    match = re.match(r"^(\s*\[[^]]+\])(\s*)(.*)$", item)
    if not match:
        return _paint(item, role or "dim", color, theme)
    command, spacing, description = match.groups()
    return (
        _paint(command, "header", color, theme)
        + spacing
        + _paint(description, role or "dim", color, theme)
    )


def _menu_item_lines(item: str, width: int) -> list[str]:
    """Wrap one menu entry before applying its semantic colour."""
    match = re.match(r"^(\s*\[[^]]+\]\s*)(.*)$", item)
    if match is None:
        return wrap_words(item, width)
    prefix, body = match.groups()
    return [
        prefix + part if index == 0 else " " * len(prefix) + part
        for index, part in enumerate(wrap_words(body, max(1, width - len(prefix))))
    ]


def _merge_menu_columns(
    left_items: Sequence[tuple[str, str | None]],
    right_items: Sequence[tuple[str, str | None]],
    column_width: int, color: bool, theme: str, separator: str,
) -> list[str]:
    """Wrap each column independently, then merge matching physical rows."""
    prepared = []
    for items in (left_items, right_items):
        column = []
        for value, role in items:
            parts = wrap_words(value, column_width) if role == "header" else _menu_item_lines(value, column_width)
            column.append((parts, role))
        prepared.append(column)

    lines: list[str] = []
    for index in range(max(len(prepared[0]), len(prepared[1]))):
        left_parts, left_role = prepared[0][index] if index < len(prepared[0]) else ([], None)
        right_parts, right_role = prepared[1][index] if index < len(prepared[1]) else ([], None)
        for row_index in range(max(len(left_parts), len(right_parts), 1)):
            left = left_parts[row_index] if row_index < len(left_parts) else ""
            right = right_parts[row_index] if row_index < len(right_parts) else ""
            left_rendered = _menu_line(left, left_role, color, theme) if left else ""
            right_rendered = _menu_line(right, right_role, color, theme) if right else ""
            left_rendered += " " * max(0, column_width - _visible_len(left_rendered))
            right_rendered += " " * max(0, column_width - _visible_len(right_rendered))
            lines.append(left_rendered + separator + right_rendered)
    return lines


def render_menu(
    *, ascii_mode: bool = False, theme: str = "dark",
    width: int | None = None, force_color: bool = False,
    plain: bool = False,
) -> str:
    if plain:
        return _legacy_menu()

    width = terminal_width(width)
    color = _color_enabled(force_color, theme)
    inner_width = width - 4
    lines = wrap_words("Главное меню", inner_width)

    left_items = (
        ("СТАРТ", "header"),
        ("[1] Решить задачу", None),
        ("ДЕМОНСТРАЦИИ", "header"),
        ("[2–8] Аудио, изображение, алфавит", None),
        ("[9] Все демонстрации", None),
        ("ЛЕГЕНДА", "header"),
        ("SOLVED / OK — готов ответ", "success"),
        ("NEEDS INPUT — нужны данные", "warning"),
        ("ERROR — ошибка / нет решения", "error"),
    )
    right_items = (
        ("АНАЛИЗ", "header"),
        ("[10] Каталог заданий", None),
        ("[11] Автоматические тесты", None),
        ("ИСТОРИЯ", "header"),
        ("[12] История решений", None),
        ("УПРАВЛЕНИЕ", "header"),
        ("[0] Выход", None),
        ("РЕЖИМ", "header"),
        ("Локальная обработка", "dim"),
        ("Без сетевых запросов", "dim"),
        ("Карта: ЕГЭ-2027", "dim"),
    )

    if width >= 100:
        column_width = (inner_width - 3) // 2
        lines.extend(_merge_menu_columns(
            left_items, right_items, column_width, color, theme,
            " | " if ascii_mode else " │ ",
        ))
    else:
        single_items = (
            ("СТАРТ", "header"),
            ("[1] Решить задачу", None),
            ("ДЕМОНСТРАЦИИ", "header"),
            ("[2–8] Аудио, изображение, алфавит", None),
            ("[9] Все демонстрации", None),
            ("АНАЛИЗ", "header"),
            ("[10] Каталог заданий", None),
            ("[11] Автоматические тесты", None),
            ("ИСТОРИЯ", "header"),
            ("[12] История решений", None),
            ("УПРАВЛЕНИЕ", "header"),
            ("[0] Выход", None),
            ("ЛЕГЕНДА", "header"),
            ("SOLVED / OK — готов ответ", "success"),
            ("NEEDS INPUT — нужны данные", "warning"),
            ("ERROR — ошибка / нет решения", "error"),
            ("РЕЖИМ", "header"),
            ("Локальная обработка", "dim"),
            ("Без сетевых запросов", "dim"),
            ("Карта: ЕГЭ-2027", "dim"),
        )
        for item, role in single_items:
            for part in _menu_item_lines(item, inner_width):
                if part.lstrip().startswith("["):
                    lines.append(_menu_line(part, role, color, theme))
                else:
                    lines.append(_paint(part, role or "dim", color, theme))

    lines.extend(render_footer(
        "Enter — обновить экран · номер — выбрать · 12 — история · 0 — выход",
        width=width, ascii_mode=ascii_mode, color=color, theme=theme,
    ).splitlines())
    lines.insert(0, _status_bar("2027", color, theme, ascii_mode, width=width))
    return _frame(lines, width, ascii_mode)


def render_menu_rich(
    width: int | None = None, *, ascii_mode: bool = False,
    theme: str = "dark", force_color: bool = False, plain: bool = False,
) -> str:
    """Explicit rich-menu API retained alongside the render_menu facade."""
    return render_menu(
        ascii_mode=ascii_mode, theme=theme, width=width,
        force_color=force_color, plain=plain,
    )


def render_catalog_rich(
    exam: str = "2027", *, ascii_mode: bool = False,
    theme: str = "dark", width: int | None = None, force_color: bool = False,
    interactive: bool = False,
) -> str:
    width = terminal_width(width)
    color = _color_enabled(force_color, theme)
    mapping = catalog_for_exam(exam)
    inner_width = width - 4
    number_w, status_w, test_w = 3, 12, 8
    family_w = max(1, inner_width - number_w - status_w - test_w - 3)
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
        parts = wrap_words(family, family_w)
        test_label = "T3 OK" if status == "supported" else "PENDING"
        for index, part in enumerate(parts):
            first_cell = f"{number:>{number_w}}" if index == 0 else " " * number_w
            status_cell = status.upper() if index == 0 else ""
            test_cell = test_label if index == 0 else ""
            row = (
                f"{first_cell} {part:<{family_w}} "
                f"{status_cell:<{status_w}} {test_cell:<{test_w}}"
            )
            lines.append(_paint(row, _STATUS_ROLE.get(status, "dim"), color, theme))
    legend = "Легенда: " + "; ".join(f"{key} — {value}" for key, value in LABELS.items())
    _append_wrapped(lines, legend, inner_width)
    _append_wrapped(
        lines, "PENDING означает, что текущий полный T3 для строки ещё не подтверждён.",
        inner_width,
    )
    footer = ("Enter — назад · номер задания указан в первой колонке" if interactive
              else "Каталог выведен · справка: EGE2027.py --help")
    _append_wrapped(lines, footer, inner_width, role="dim", color=color, theme=theme)
    lines.insert(
        0, _status_bar(exam, color, theme, ascii_mode, width=width)
    )
    return _frame(lines, width, ascii_mode)

def render_catalog_plain(exam: str = "2027") -> str:
    from .catalog import render_catalog
    return render_catalog(exam)


class TableRenderer:
    """Stable fixed-column catalog renderer facade."""

    @staticmethod
    def render(
        exam: str = "2027", *, width: int | None = None,
        ascii_mode: bool = False, theme: str = "dark",
        force_color: bool = False, plain: bool = False,
    ) -> str:
        if plain:
            return render_catalog_plain(exam)
        return render_catalog_rich(
            exam, width=width, ascii_mode=ascii_mode,
            theme=theme, force_color=force_color,
        )


class CodeHighlighter:
    """Python token highlighter implemented exclusively with stdlib tokenize."""

    @staticmethod
    def highlight(source: str, force_color: bool = False, theme: str = "dark") -> str:
        return highlight_code(source, force_color=force_color, theme=theme)


class ProgressBar:
    """Deterministic progress bar using only measured completion counts."""

    @staticmethod
    def render(
        completed: int, total: int, *, width: int = 16,
        ascii_mode: bool = False,
    ) -> str:
        safe_total = max(0, int(total))
        done = max(0, min(safe_total, int(completed)))
        percent = int(done * 100 / safe_total) if safe_total else 100
        filled = round(width * percent / 100)
        on, off = ("#", ".") if ascii_mode else ("█", "░")
        return f"[{on * filled}{off * (width - filled)}] {percent:3d}%"


class Sparkline:
    """Tiny history plot based on real elapsed durations."""

    GLYPHS = "▁▂▃▄▅▆▇█"
    ASCII = "._-:=+#"

    @classmethod
    def render(
        cls, records: Sequence[tuple[str, float]],
        *, ascii_mode: bool = False, limit: int = 6,
    ) -> list[str]:
        valid = [(str(name), max(0.0, float(seconds))) for name, seconds in records]
        if not valid:
            return []
        selected = sorted(valid, key=lambda item: item[1], reverse=True)[:max(1, limit)]
        peak = max((seconds for _, seconds in selected), default=0.0) or 1.0
        glyphs = cls.ASCII if ascii_mode else cls.GLYPHS
        output = ["TEST RUNTIME · SLOWEST"]
        for name, seconds in selected:
            level = min(7, int(seconds / peak * 7))
            output.append(f"{name[:34]:<34} {seconds:7.3f}s  {glyphs[level]}")
        return output


def render_header(
    version: str = "4.0.0-dev", exam_map: str = "2027",
    python_version: str | None = None, *, plain: bool = False,
    ascii_mode: bool = False, theme: str = "dark",
) -> str:
    exam = _exam_label(exam_map)
    py_version = python_version or f"{sys.version_info.major}.{sys.version_info.minor}"
    if plain:
        return f"EGE2027 V4 | {version} | карта: {exam} | offline | Python {py_version}"
    return _status_bar(
        exam, _color_enabled(True, theme), theme, ascii_mode, version,
        python_version, width=get_terminal_width(),
    )


def render_footer(
    context: str, *, width: int | None = None,
    ascii_mode: bool = False, color: bool = False, theme: str = "dark",
    plain: bool = False,
) -> str:
    resolved = terminal_width(width)
    separator = "-" if ascii_mode else "─"
    message = context.strip()
    available = resolved - 4
    parts = wrap_text(message, available)
    line = separator * available
    footer = "\n".join([line, *parts, line])
    return footer if plain else _paint(footer, "dim", color, theme)


def render_solution_card(solution: Any, *, plain: bool = False, **kwargs: Any) -> str:
    return render_plain(solution) if plain else render_rich(solution, **kwargs)


def render_catalog(
    exam: str = "2027", *, plain: bool = False, **kwargs: Any,
) -> str:
    return render_catalog_plain(exam) if plain else render_catalog_rich(exam, **kwargs)


def render_selftest_progress(
    progress: dict[str, Any], *, width: int | None = None,
    ascii_mode: bool = False, theme: str = "dark",
    force_color: bool = False, plain: bool = False,
) -> str:
    resolved = terminal_width(width)
    event = str(progress.get("event", "progress"))
    total = int(progress.get("total", 0) or 0)
    completed = int(progress.get("completed", 0) or 0)
    counts = progress.get("counts", {}) or {}
    bar_width = 12 if resolved < 100 else 18
    bar = ProgressBar.render(completed, total, width=bar_width, ascii_mode=ascii_mode)
    counters = (
        f"P:{int(counts.get('PASS', 0))} "
        f"F:{int(counts.get('FAIL', 0))} "
        f"E:{int(counts.get('ERROR', 0))} "
        f"T:{int(counts.get('TIMEOUT', 0))}"
    )
    name = str(progress.get("name", ""))
    state = "RUNNING" if event == "start" else "LAST"
    suffix = f"{state}: {name}" if name else "RUNNING: test suite"
    base = f"SELFTEST {bar} {counters}  {suffix}"
    wrapped = wrap_words(base, resolved)
    if plain:
        return "\n".join(wrapped)
    color = _color_enabled(force_color, theme)
    status_role = "error" if any(int(counts.get(k, 0)) for k in ("FAIL", "ERROR", "TIMEOUT")) else "success"
    return "\n".join(_paint(line, status_role, color, theme) for line in wrapped)


def render_runtime_sparkline(
    records: Sequence[tuple[str, float]], *, ascii_mode: bool = False,
    plain: bool = False,
) -> str:
    lines = Sparkline.render(records, ascii_mode=ascii_mode)
    return "\n".join(lines)


def highlight_code(source: str, force_color: bool = False, theme: str = "dark") -> str:
    """Tokenize-based Python syntax highlighting; plain mode returns source verbatim."""
    enabled = _color_enabled(force_color, theme)
    if not enabled:
        return source
    source_lines = source.splitlines()
    if not source_lines:
        return source
    spans: list[list[tuple[int, int, str]]] = [[] for _ in source_lines]
    try:
        for item in tokenize.generate_tokens(io.StringIO(source).readline):
            role: str | None = None
            if item.type == tokenize.COMMENT:
                role = "comment"
            elif item.type == tokenize.STRING:
                role = "string"
            elif item.type == tokenize.NUMBER:
                role = "number"
            elif item.type == tokenize.NAME and keyword.iskeyword(item.string):
                role = "keyword"
            if role is None:
                continue
            (start_row, start_col), (end_row, end_col) = item.start, item.end
            for row in range(start_row, end_row + 1):
                if row < 1 or row > len(source_lines):
                    continue
                left = start_col if row == start_row else 0
                right = end_col if row == end_row else len(source_lines[row - 1])
                if right > left:
                    spans[row - 1].append((left, right, role))
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return source

    output: list[str] = []
    for line, line_spans in zip(source_lines, spans):
        pieces: list[str] = []
        cursor = 0
        for start, end, role in sorted(line_spans):
            start = max(cursor, min(len(line), start))
            end = max(start, min(len(line), end))
            if start > cursor:
                pieces.append(line[cursor:start])
            if end > start:
                pieces.append(_paint(line[start:end], role, True, theme))
                cursor = end
        pieces.append(line[cursor:])
        output.append("".join(pieces))
    return "\n".join(output)