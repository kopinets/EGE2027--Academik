"""Интерактивный редактор исходных данных задания №1."""
from __future__ import annotations

from dataclasses import dataclass, field

from .solvers_v4_tasks import solve_task1_graph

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
    edit_buffer: str = ""
    dirty: bool = False
    result: object | None = None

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
    lines = [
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
    if state.result is not None:
        status = str(getattr(state.result, "status", "unknown")).upper()
        lines.extend(["", f"СТАТУС РЕШЕНИЯ: {status}"])
        answer = getattr(state.result, "answer", None)
        if answer is not None:
            lines.append(f"ОТВЕТ: {answer}")
        parameters = getattr(state.result, "parameters", {})
        for item in parameters.get("indistinguishable_pairs", []):
            lines.append(str(item))
        for warning in getattr(state.result, "warnings", []):
            lines.append(str(warning))
    return lines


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


def begin_edit(state: TUIState) -> bool:
    """Начинает редактирование активной ячейки, степени или вопроса."""
    if state.focus_area == "matrix":
        row, column = state.cursor_pos
        if row == column:
            state.error = "Диагональ нельзя редактировать."
            return False
        value = state.matrix[row][column]
        state.edit_buffer = "" if value is None else str(value)
    elif state.focus_area == "degrees":
        index = state.cursor_pos[0]
        value = state.degrees[index]
        state.edit_buffer = "" if value is None else str(value)
    else:
        state.edit_buffer = state.question
        state.cursor_pos = (0, len(state.edit_buffer))
    state.edit_mode = True
    state.error = ""
    state.message = "Редактирование: Enter — подтвердить, Esc — отменить."
    return True


def cancel_edit(state: TUIState) -> None:
    """Отменяет ввод без изменения исходных данных."""
    state.edit_mode = False
    state.edit_buffer = ""
    state.error = ""
    state.message = "Изменения отменены."


def apply_edit_character(state: TUIState, character: str) -> bool:
    """Применяет один символ к буферу с проверкой допустимых символов."""
    if not state.edit_mode:
        return False
    if character in {"BACKSPACE", "\b", "\x7f"}:
        if state.edit_buffer:
            state.edit_buffer = state.edit_buffer[:-1]
            state.error = ""
            return True
        return False

    if state.focus_area == "matrix":
        if character == "-":
            if not state.edit_buffer:
                state.edit_buffer = "-"
                state.error = ""
                return True
            state.error = "Для отсутствующей дороги сначала очистите ячейку."
            return False
        if not character.isdigit() or len(character) != 1:
            state.error = "Только цифры или -."
            return False
        if state.edit_buffer == "-":
            state.error = "Длина дороги не может быть отрицательной."
            return False
        if len(state.edit_buffer) >= 3:
            state.error = "Слишком большое число: максимум 999."
            return False
        state.edit_buffer += character
        state.error = ""
        return True

    if state.focus_area == "degrees":
        if not character.isdigit() or len(character) != 1:
            state.error = "Степень вершины: только цифры."
            return False
        if len(state.edit_buffer) >= 2:
            state.error = "Степень вершины не может быть больше 99."
            return False
        state.edit_buffer += character
        state.error = ""
        return True

    if len(character) != 1 or not character.isprintable():
        state.error = "Недопустимый символ вопроса."
        return False
    state.edit_buffer += character
    state.cursor_pos = (0, len(state.edit_buffer))
    state.error = ""
    return True


def commit_edit(state: TUIState) -> bool:
    """Проверяет и применяет буфер; неверное значение оставляет редактор открытым."""
    raw = state.edit_buffer.strip()
    if state.focus_area == "matrix":
        row, column = state.cursor_pos
        if row == column:
            state.error = "Диагональ нельзя редактировать."
            return False
        if raw == "":
            value: str | None = None
        elif raw == "-":
            value = "-"
        elif raw.isdigit():
            number = int(raw)
            if number > 999:
                state.error = "Слишком большое число: максимум 999."
                return False
            value = str(number)
        else:
            state.error = "Только цифры или -."
            return False
        state.matrix[row][column] = value
        state.matrix[column][row] = value
        if value == "0":
            state.message = "Длина дороги 0 допустима; проверьте исходные данные."
        else:
            state.message = f"Ячейки П{row + 1}–П{column + 1} и П{column + 1}–П{row + 1} обновлены."
    elif state.focus_area == "degrees":
        index = state.cursor_pos[0]
        if raw == "":
            state.degrees[index] = None
        elif raw.isdigit():
            degree = int(raw)
            if degree > state.size - 1:
                state.error = f"Степень не может превышать {state.size - 1} для графа размера {state.size}."
                return False
            state.degrees[index] = str(degree)
            state.message = f"Степень вершины {chr(65 + index)} сохранена."
        else:
            state.error = "Степень вершины: только цифры."
            return False
    else:
        state.question = raw
        state.cursor_pos = (0, len(state.question))
        state.message = "Вопрос сохранён."
    state.edit_mode = False
    state.edit_buffer = ""
    state.dirty = True
    state.result = None
    state.error = ""
    return True


def process_edit_key(state: TUIState, key: object) -> bool:
    """Маршрутизирует Enter, Esc, Backspace и печатные клавиши в режиме редактирования."""
    if not state.edit_mode:
        return False
    if key in (10, 13, "\n", "\r") or (
        isinstance(key, int) and curses is not None and key == curses.KEY_ENTER
    ):
        return commit_edit(state)
    if key in (27, "\x1b"):
        cancel_edit(state)
        return True
    if key in (8, 127, "\b", "\x7f") or (
        isinstance(key, int) and curses is not None and key == curses.KEY_BACKSPACE
    ):
        return apply_edit_character(state, "BACKSPACE")
    if isinstance(key, str):
        return apply_edit_character(state, key)
    return False


def validate_state(state: TUIState) -> list[str]:
    """Проверяет заполненность, симметрию, степени и формальную допустимость графа."""
    errors: list[str] = []
    size = state.size
    if len("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:size]) != size:
        errors.append("Количество букв должно совпадать с количеством пунктов.")
    for row in range(size):
        for column in range(size):
            value = state.matrix[row][column]
            if row == column:
                if value != "-":
                    errors.append(f"Диагональ П{row + 1} должна быть '-'.")
                continue
            if value is None or value == "":
                errors.append(f"Не заполнена ячейка П{row + 1}–П{column + 1}.")
            if value != state.matrix[column][row]:
                errors.append(f"Матрица несимметрична в ячейках П{row + 1}–П{column + 1}.")
    numeric_degrees: list[int] = []
    for index, value in enumerate(state.degrees):
        if value is None or str(value).strip() == "":
            errors.append(f"Не заполнена степень вершины {chr(65 + index)}.")
            continue
        if not str(value).isdigit():
            errors.append(f"Степень вершины {chr(65 + index)} должна быть целым неотрицательным числом.")
            continue
        degree = int(value)
        if degree > size - 1:
            errors.append(f"Степень вершины {chr(65 + index)} превышает {size - 1}.")
        numeric_degrees.append(degree)
    if len(numeric_degrees) == size and sum(numeric_degrees) % 2:
        errors.append("Сумма степеней вершин должна быть чётной.")
    if not state.question.strip():
        errors.append("Вопрос не заполнен.")
    return errors


def solve_current_state(state: TUIState):
    """Validates editor data and invokes the task №1 solver without crashing the TUI."""
    errors = validate_state(state)
    if errors:
        state.result = None
        state.error = "\n".join(errors[:8])
        state.message = "Исправьте ошибки перед запуском решателя."
        return None
    try:
        result = solve_task1_graph(state.matrix, state.degrees, state.question)
    except Exception as exc:
        state.result = None
        state.error = f"Ошибка решателя: {type(exc).__name__}: {exc}"
        return None
    state.result = result
    status = str(result.status).lower()
    if status == "solved":
        state.error = ""
        state.message = f"SOLVED: ответ {result.answer}"
    elif status == "ambiguous":
        pairs = getattr(result, "parameters", {}).get("indistinguishable_pairs", [])
        state.error = "AMBIGUOUS: найдено несколько допустимых сопоставлений."
        if pairs:
            state.error += "\n" + "\n".join(str(pair) for pair in pairs)
    elif status == "contradiction":
        warnings = getattr(result, "warnings", [])
        state.error = "CONTRADICTION: " + ("; ".join(warnings) if warnings else "данные несовместимы.")
    else:
        messages = getattr(result, "warnings", [])
        state.error = f"{status.upper()}: " + ("; ".join(messages) if messages else "проверьте входные данные.")
    return result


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
            key = stdscr.get_wch()
            if state.edit_mode:
                process_edit_key(state, key)
                continue
            if key in ("q", "Q", "\x03", 3):
                return 0
            if key in ("\n", "\r", 10, 13):
                begin_edit(state)
                continue
            if key in ("\x12", 18) or (isinstance(key, int) and curses is not None and key == curses.KEY_F9):
                solve_current_state(state)
                continue
            handle_navigation(state, key)

    try:
        return int(curses.wrapper(screen))
    except KeyboardInterrupt:
        return 0
