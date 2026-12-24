"""Интерактивный редактор исходных данных задания №1."""
from __future__ import annotations

from dataclasses import dataclass, field

try:
    import curses
except ImportError:  # Windows без установленного пакета windows-curses.
    curses = None


def _empty_matrix(size: int) -> list[list[str | None]]:
    return [["-" if row == column else None for column in range(size)] for row in range(size)]


@dataclass
class TUIState:
    """Изменяемое состояние редактора задания №1."""

    matrix: list[list[str | None]] = field(default_factory=list)
    degrees: list[str | None] = field(default_factory=list)
    question: str = ""
    cursor_pos: tuple[int, int] = (0, 0)
    focus_area: str = "matrix"
    edit_mode: bool = False
    message: str = "Матрица пока не заполнена."
    error: str = ""

    def __post_init__(self) -> None:
        if not self.matrix:
            size = len(self.degrees) or 7
            self.matrix = _empty_matrix(size)
        size = len(self.matrix)
        if not 2 <= size <= 12 or any(len(row) != size for row in self.matrix):
            raise ValueError("Размер матрицы должен быть квадратным и находиться в диапазоне 2..12.")
        for index in range(size):
            self.matrix[index][index] = "-"
        if not self.degrees:
            self.degrees = [None] * size
        if len(self.degrees) != size:
            raise ValueError("Число степеней должно совпадать с размером матрицы.")

    @property
    def size(self) -> int:
        return len(self.matrix)


def create_state(size: int = 7) -> TUIState:
    """Создаёт пустой редактор заданного размера."""
    if not 2 <= size <= 12:
        raise ValueError("--size должен находиться в диапазоне 2..12.")
    return TUIState(matrix=_empty_matrix(size), degrees=[None] * size)


def render_matrix_lines(state: TUIState, cell_width: int = 5) -> list[str]:
    """Рендерит матрицу с неизменной шириной столбцов и ячеек."""
    if cell_width < 5:
        raise ValueError("Ширина ячейки не может быть меньше пяти символов.")
    size = state.size
    border = "+" + "-" * (cell_width + 2) + ("+" + "-" * (cell_width + 2)) * size + "+"
    header = "|" + " " * (cell_width + 2) + "|" + "".join(
        f" {('П' + str(column + 1)).center(cell_width)} |" for column in range(size)
    )
    lines = [border, header, border]
    for row_index, row in enumerate(state.matrix):
        label = ("П" + str(row_index + 1)).center(cell_width)
        values = "".join(f" {str(value if value is not None else '').center(cell_width)} |" for value in row)
        lines.append(f"| {label} |{values}")
        lines.append(border)
    return lines


def render_screen_lines(state: TUIState) -> list[str]:
    """Формирует содержимое экрана без терминальных управляющих кодов."""
    letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    degrees = "   ".join(
        f"{letters[index]} = [{value if value is not None else ' '}]"
        for index, value in enumerate(state.degrees)
    )
    question = state.question or "[ вопрос пока не заполнен ]"
    return [
        "ЗАДАНИЕ №1: Граф и таблица расстояний",
        "",
        *render_matrix_lines(state),
        "",
        "СТЕПЕНИ ВЕРШИН (из рисунка):",
        degrees,
        "",
        "ВОПРОС:",
        question,
        "",
        "Навигация: стрелки | Ctrl+T: область | Enter: редактировать",
        "Ctrl+S: сохранить | F9/Ctrl+R: решить | Q: выход",
        state.error or state.message,
    ]


def switch_focus(state: TUIState) -> str:
    """Переключает активную область матрица → степени → вопрос."""
    areas = ("matrix", "degrees", "question")
    current = areas.index(state.focus_area) if state.focus_area in areas else 0
    state.focus_area = areas[(current + 1) % len(areas)]
    if state.focus_area == "matrix":
        row, column = state.cursor_pos
        state.cursor_pos = (min(max(row, 0), state.size - 1), min(max(column, 0), state.size - 1))
    elif state.focus_area == "degrees":
        index = state.cursor_pos[0]
        state.cursor_pos = (min(max(index, 0), state.size - 1), 0)
    else:
        caret = state.cursor_pos[1]
        state.cursor_pos = (0, min(max(caret, 0), len(state.question)))
    state.message = f"Активная область: {state.focus_area}."
    state.error = ""
    return state.focus_area


def _navigation_key_name(key: object) -> str | None:
    """Нормализует символьные и curses-коды клавиш для чистого обработчика."""
    if isinstance(key, str):
        symbolic = key.upper()
        if symbolic in {"UP", "DOWN", "LEFT", "RIGHT", "TAB"}:
            return symbolic
        if key == "\x14":
            return "CTRL_T"
        if key == "\t":
            return "TAB"
        return None
    if isinstance(key, int):
        if key == 20:
            return "CTRL_T"
        if key == 9:
            return "TAB"
        if curses is not None:
            mapping = {
                curses.KEY_UP: "UP",
                curses.KEY_DOWN: "DOWN",
                curses.KEY_LEFT: "LEFT",
                curses.KEY_RIGHT: "RIGHT",
            }
            return mapping.get(key)
    return None


def handle_navigation(state: TUIState, key: object) -> bool:
    """Обрабатывает стрелки и переключение области; True означает изменение состояния."""
    name = _navigation_key_name(key)
    if name in {"CTRL_T", "TAB"}:
        switch_focus(state)
        return True
    if name is None:
        return False

    before_position = state.cursor_pos
    if state.focus_area == "matrix":
        row, column = state.cursor_pos
        if name == "UP":
            row = max(0, row - 1)
        elif name == "DOWN":
            row = min(state.size - 1, row + 1)
        elif name == "LEFT":
            column = max(0, column - 1)
        elif name == "RIGHT":
            column = min(state.size - 1, column + 1)
        state.cursor_pos = (row, column)
    elif state.focus_area == "degrees":
        index = state.cursor_pos[0]
        if name == "UP" or name == "LEFT":
            index = max(0, index - 1)
        elif name == "DOWN" or name == "RIGHT":
            index = min(state.size - 1, index + 1)
        state.cursor_pos = (index, 0)
    else:
        caret = state.cursor_pos[1]
        if name == "LEFT":
            caret = max(0, caret - 1)
        elif name == "RIGHT":
            caret = min(len(state.question), caret + 1)
        state.cursor_pos = (0, caret)

    state.message = f"Область: {state.focus_area}; позиция: {state.cursor_pos}."
    state.error = ""
    return state.cursor_pos != before_position


def _draw_initial_screen(stdscr, state: TUIState) -> None:
    """Отрисовывает базовый экран; интерактивная навигация добавляется следующим этапом."""
    stdscr.erase()
    height, width = stdscr.getmaxyx()
    lines = render_screen_lines(state)
    required_width = max(len(line) for line in render_matrix_lines(state))
    if width < required_width + 2 or height < len(lines) + 1:
        stdscr.addnstr(0, 0, "Уменьшите N или увеличьте окно терминала.", max(1, width - 1))
        stdscr.refresh()
        return
    for row, line in enumerate(lines[:height - 1]):
        try:
            stdscr.addnstr(row, 0, line, max(1, width - 1))
        except (UnicodeError, curses.error if curses else Exception):
            safe = line.encode("ascii", "replace").decode("ascii")
            stdscr.addnstr(row, 0, safe, max(1, width - 1))
    stdscr.refresh()


def run_tui(
    task_number: int = 1,
    size: int = 7,
    load_file: str | None = None,
    save_file: str | None = None,
) -> int:
    """Запускает терминальный редактор задания №1."""
    if task_number != 1:
        raise ValueError("TUI-редактор реализован только для задания №1.")
    state = create_state(size)
    if load_file:
        state.message = f"Загрузка {load_file!r} будет доступна после подключения ODS."
    if save_file:
        state.message = f"Сохранение в {save_file!r} будет доступно после подключения ODS."
    if curses is None:
        print("Для TUI на Windows установите зависимость: py -3.12 -m pip install windows-curses")
        return 2

    def screen(stdscr) -> int:
        stdscr.keypad(True)
        _draw_initial_screen(stdscr, state)
        while True:
            _draw_initial_screen(stdscr, state)
            key = stdscr.getch()
            if key in (ord("q"), ord("Q"), 3):
                return 0
            if key in (10, 13, 27):
                continue
            handle_navigation(state, key)

    try:
        return int(curses.wrapper(screen))
    except KeyboardInterrupt:
        return 0
