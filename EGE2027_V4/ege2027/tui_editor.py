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
            key = stdscr.getch()
            if key in (ord("q"), ord("Q"), 3):
                return 0
            if key in (10, 13, 27):
                return 0

    try:
        return int(curses.wrapper(screen))
    except KeyboardInterrupt:
        return 0
