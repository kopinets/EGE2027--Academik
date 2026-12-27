"""Интерактивный редактор исходных данных задания №1."""
from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
import json
import locale
import os
from pathlib import Path
import shutil
import time
import zipfile
import xml.etree.ElementTree as ET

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
    autosave_path: str = ".tui_autosave.json"
    save_file: str | None = None
    diagnostic_mode: bool = False
    graph_fixture: dict[str, object] | None = None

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


def load_task1_fixture_state(path: str | Path | None = None) -> TUIState:
    """Создаёт редактор №1 из эталонной графовой фикстуры варианта ИН2610201."""
    fixture_path = Path(path) if path is not None else (
        Path(__file__).resolve().parents[1] / "tests" / "fixtures"
        / "variant_IN2610201" / "task01_graph.json"
    )
    data = json.loads(fixture_path.read_text(encoding="utf-8"))
    matrix = data.get("table_adjacency")
    vertices = data.get("scheme_vertices")
    edges = data.get("scheme_edges")
    query = data.get("query_vertices")
    if not isinstance(matrix, list) or not matrix or any(not isinstance(row, list) for row in matrix):
        raise ValueError("Фикстура №1 не содержит матрицу смежности.")
    size = len(matrix)
    if size != 7 or any(len(row) != size for row in matrix):
        raise ValueError("Эталонная фикстура №1 должна содержать матрицу 7×7.")
    state = create_state(size)
    state.matrix = [
        ["-" if row == column or not matrix[row][column] else "1" for column in range(size)]
        for row in range(size)
    ]
    scheme_degrees = data.get("scheme_degrees")
    if not isinstance(scheme_degrees, list) or len(scheme_degrees) != size:
        scheme_degrees = [sum(1 for edge in edges if label in edge) for label in vertices]
    state.degrees = [str(value) for value in scheme_degrees]
    query_text = " и ".join(str(value) for value in (query or ("E", "F")))
    state.question = f"Определить номера таблицы для вершин {query_text}."
    state.diagnostic_mode = True
    state.graph_fixture = {
        "scheme_vertices": list(vertices),
        "scheme_edges": [list(edge) for edge in edges],
        "query_vertices": list(query),
        "asymmetric_printed_star_pairs": data.get("asymmetric_printed_star_pairs", []),
    }
    state.message = "Загружена эталонная матрица ИН2610201. Исправьте данные при необходимости и нажмите F9."
    state.dirty = False
    return state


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
    ]
    lines.extend((state.error or state.message).splitlines() or [""])
    if state.result is not None:
        status = str(getattr(state.result, "status", "unknown")).upper()
        lines.extend(["", f"СТАТУС РЕШЕНИЯ: {status}"])
        answer = getattr(state.result, "answer", None)
        if answer is not None:
            lines.append(f"ОТВЕТ: {answer}")
        parameters = getattr(state.result, "parameters", {})
        if status == "DIAGNOSTIC":
            if "table_degree_sequence" in parameters:
                lines.append(f"СТЕПЕНИ ТАБЛИЦЫ: {parameters['table_degree_sequence']}")
            if "scheme_degree_sequence" in parameters:
                lines.append(f"СТЕПЕНИ СХЕМЫ: {parameters['scheme_degree_sequence']}")
            if "table_edge_count" in parameters and "scheme_edge_count" in parameters:
                lines.append(
                    f"РЁБРА: таблица {parameters['table_edge_count']} · схема {parameters['scheme_edge_count']}"
                )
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
        state.edit_buffer = ""
    elif state.focus_area == "degrees":
        index = state.cursor_pos[0]
        state.edit_buffer = ""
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
            if state.focus_area == "question":
                state.cursor_pos = (0, len(state.edit_buffer))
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
    try:
        save_autosave_json(state)
        if not state.save_file:
            state.dirty = False
    except OSError as exc:
        state.error = f"Автосохранение не удалось: {exc}"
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
        if state.diagnostic_mode and state.graph_fixture:
            from .order63_variant_solvers import (
                solve_order63_task1_mapping,
                solve_order64_task1_diagnostic,
            )
            adjacency = []
            for row in state.matrix:
                parsed_row = []
                for value in row:
                    raw = "" if value is None else str(value).strip()
                    if raw in {"", "-", "—", "–", "0"}:
                        parsed_row.append(0)
                    elif raw == "1":
                        parsed_row.append(1)
                    else:
                        raise ValueError("В диагностическом режиме матрица должна содержать только 1 или прочерк.")
                adjacency.append(parsed_row)
            fixture = state.graph_fixture
            vertices = fixture["scheme_vertices"]
            edges = fixture["scheme_edges"]
            query = fixture["query_vertices"]
            result = solve_order63_task1_mapping(adjacency, vertices, edges, query)
            if str(result.status).lower() == "contradiction":
                result = solve_order64_task1_diagnostic(
                    adjacency, vertices, edges, query,
                    fixture.get("asymmetric_printed_star_pairs", ()),
                )
        else:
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
    if status == "solved" and state.save_file:
        if save_current_state(state):
            state.message = f"Solved и сохранено в {state.save_file}."
    try:
        save_autosave_json(state)
    except OSError as exc:
        state.error = f"Автосохранение не удалось: {exc}"
    return result


_TUI_AUTOSAVE_SCHEMA = "ege2027.task1.tui.v1"
_TUI_ODS_MARKER = "EGE2027_TASK1_TUI_V1"
_ODS_MIME = "application/vnd.oasis.opendocument.spreadsheet"
_ODS_NS = {
    "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
    "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    "manifest": "urn:oasis:names:tc:opendocument:xmlns:manifest:1.0",
}
for _prefix, _uri in _ODS_NS.items():
    ET.register_namespace(_prefix, _uri)


def _atomic_write_text(path: str | Path, text: str) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    temporary.write_text(text, encoding="utf-8", newline="\n")
    temporary.replace(target)


def save_autosave_json(state: TUIState, path: str | Path | None = None) -> Path:
    """Сохраняет состояние редактора атомарно, без фоновых потоков."""
    target = Path(path or state.autosave_path)
    payload = {
        "schema": _TUI_AUTOSAVE_SCHEMA,
        "size": state.size,
        "matrix": state.matrix,
        "degrees": state.degrees,
        "question": state.question,
    }
    _atomic_write_text(target, json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    return target


def load_autosave_json(path: str | Path = ".tui_autosave.json") -> TUIState:
    """Загружает и проверяет JSON-автосохранение редактора."""
    source = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(source, dict) or source.get("schema") != _TUI_AUTOSAVE_SCHEMA:
        raise ValueError("Формат файла автосохранения не поддерживается.")
    size = int(source.get("size", 0))
    state = create_state(size)
    matrix = source.get("matrix")
    degrees = source.get("degrees")
    question = source.get("question")
    if not isinstance(matrix, list) or not isinstance(degrees, list) or not isinstance(question, str):
        raise ValueError("Автосохранение содержит некорректные поля.")
    if len(matrix) != size or any(not isinstance(row, list) or len(row) != size for row in matrix):
        raise ValueError("Автосохранение содержит матрицу неверного размера.")
    if len(degrees) != size:
        raise ValueError("Автосохранение содержит неверное число степеней.")
    state.matrix = [[None if value is None else str(value) for value in row] for row in matrix]
    state.degrees = [None if value is None else str(value) for value in degrees]
    state.question = question
    state.autosave_path = str(path)
    state.dirty = False
    state.result = None
    state.message = f"Автосохранение загружено: {target_name(path)}."
    return state


def target_name(path: str | Path) -> str:
    """Возвращает только имя файла для сообщения редактора."""
    return Path(path).name


def _ods_cell_value(value: object) -> object:
    if value is None:
        return None
    if isinstance(value, bool):
        return "1" if value else "0"
    return value


def _append_ods_cell(row_node: ET.Element, value: object) -> None:
    table_tag = "{" + _ODS_NS["table"] + "}table-cell"
    office_value_type = "{" + _ODS_NS["office"] + "}value-type"
    office_value = "{" + _ODS_NS["office"] + "}value"
    text_p = "{" + _ODS_NS["text"] + "}p"
    cell = ET.SubElement(row_node, table_tag)
    raw = _ods_cell_value(value)
    if raw is None:
        return
    text_value = str(raw)
    if text_value.isdigit():
        cell.set(office_value_type, "float")
        cell.set(office_value, text_value)
    else:
        cell.set(office_value_type, "string")
        paragraph = ET.SubElement(cell, text_p)
        paragraph.text = text_value


def _ods_document_xml(state: TUIState) -> bytes:
    office = "{" + _ODS_NS["office"] + "}"
    table = "{" + _ODS_NS["table"] + "}"
    root = ET.Element(office + "document-content", {office + "version": "1.2"})
    ET.SubElement(root, office + "automatic-styles")
    body = ET.SubElement(root, office + "body")
    spreadsheet = ET.SubElement(body, office + "spreadsheet")
    sheet = ET.SubElement(spreadsheet, table + "table", {table + "name": "Task1"})

    def add_row(values: list[object]) -> None:
        row = ET.SubElement(sheet, table + "table-row")
        for value in values:
            _append_ods_cell(row, value)

    add_row([_TUI_ODS_MARKER])
    add_row(["SIZE", state.size])
    for row in state.matrix:
        add_row(list(row))
    add_row(["DEGREES", *state.degrees])
    add_row(["QUESTION", state.question])
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def _ods_support_files() -> dict[str, bytes]:
    office = "{" + _ODS_NS["office"] + "}"
    manifest_ns = "{" + _ODS_NS["manifest"] + "}"
    styles = ET.Element(office + "document-styles", {office + "version": "1.2"})
    ET.SubElement(styles, office + "styles")
    ET.SubElement(styles, office + "automatic-styles")
    ET.SubElement(styles, office + "master-styles")
    meta = ET.Element(office + "document-meta", {office + "version": "1.2"})
    ET.SubElement(meta, office + "meta")
    settings = ET.Element(office + "document-settings", {office + "version": "1.2"})
    ET.SubElement(settings, office + "settings")

    manifest = ET.Element(manifest_ns + "manifest", {manifest_ns + "version": "1.2"})
    ET.SubElement(manifest, manifest_ns + "file-entry", {
        manifest_ns + "full-path": "/",
        manifest_ns + "version": "1.2",
        manifest_ns + "media-type": _ODS_MIME,
    })
    for name in ("content.xml", "styles.xml", "meta.xml", "settings.xml"):
        ET.SubElement(manifest, manifest_ns + "file-entry", {
            manifest_ns + "full-path": name,
            manifest_ns + "media-type": "text/xml",
        })
    return {
        "styles.xml": ET.tostring(styles, encoding="utf-8", xml_declaration=True),
        "meta.xml": ET.tostring(meta, encoding="utf-8", xml_declaration=True),
        "settings.xml": ET.tostring(settings, encoding="utf-8", xml_declaration=True),
        "META-INF/manifest.xml": ET.tostring(manifest, encoding="utf-8", xml_declaration=True),
    }


def save_tui_ods(state: TUIState, path: str | Path) -> Path:
    """Записывает полноценный ODS-файл с матрицей, степенями и вопросом."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    temporary = target.with_name(target.name + ".tmp")
    support = _ods_support_files()
    try:
        with zipfile.ZipFile(temporary, "w") as archive:
            archive.writestr("mimetype", _ODS_MIME, compress_type=zipfile.ZIP_STORED)
            archive.writestr("content.xml", _ods_document_xml(state), compress_type=zipfile.ZIP_DEFLATED)
            for name, content in support.items():
                archive.writestr(name, content, compress_type=zipfile.ZIP_DEFLATED)
        temporary.replace(target)
    except Exception:
        try:
            temporary.unlink(missing_ok=True)
        except OSError:
            pass
        raise
    return target


def _display_cell(value: object) -> str | None:
    if value is None:
        return None
    return str(value).strip()


def _symmetrize_loaded_matrix(state: TUIState) -> bool:
    """Warns and applies max(left,right) when a loaded distance matrix is asymmetric."""
    changed = False
    state.matrix = [
        [None if value is None else str(value).strip() for value in row]
        for row in state.matrix
    ]
    for index in range(state.size):
        state.matrix[index][index] = "-"

    def weight(value: str | None) -> Decimal:
        if value is None or value in {"", "-", "—", "–"}:
            return Decimal("-1")
        try:
            number = Decimal(value.replace(",", "."))
        except InvalidOperation as exc:
            raise ValueError(f"ODS содержит нечисловое значение дороги: {value!r}.") from exc
        if not number.is_finite() or number < 0:
            raise ValueError("Длина дороги в ODS должна быть конечной и неотрицательной.")
        return number

    for row in range(state.size):
        for column in range(row + 1, state.size):
            left = state.matrix[row][column]
            right = state.matrix[column][row]
            left_weight = weight(left)
            right_weight = weight(right)
            if left_weight != right_weight:
                changed = True
            maximum = max(left_weight, right_weight)
            value = "-" if maximum < 0 else format(maximum.normalize(), "f")
            state.matrix[row][column] = value
            state.matrix[column][row] = value
    if changed:
        state.message = "Предупреждение: ODS был несимметричен; пары ячеек симметризованы по максимуму."
        state.dirty = True
    return changed


def _state_from_marked_ods(rows: list[list[object]]) -> TUIState | None:
    if not rows or not rows[0] or str(rows[0][0]).strip() != _TUI_ODS_MARKER:
        return None
    if len(rows) < 4 or len(rows[1]) < 2 or str(rows[1][0]).strip().upper() != "SIZE":
        raise ValueError("ODS-маркер найден, но отсутствует строка SIZE.")
    size = int(rows[1][1])
    state = create_state(size)
    matrix_rows = rows[2:2 + size]
    if len(matrix_rows) != size:
        raise ValueError("ODS содержит неполную матрицу.")
    matrix: list[list[str | None]] = []
    for row in matrix_rows:
        values = list(row[:size])
        values.extend([None] * (size - len(values)))
        matrix.append([_display_cell(value) for value in values])
    degree_row = rows[2 + size] if len(rows) > 2 + size else []
    if degree_row and str(degree_row[0]).strip().upper() == "DEGREES":
        raw_degrees = list(degree_row[1:1 + size])
        raw_degrees.extend([None] * (size - len(raw_degrees)))
    else:
        raw_degrees = [None] * size
    question_row = rows[3 + size] if len(rows) > 3 + size else []
    question = ""
    if question_row and str(question_row[0]).strip().upper() == "QUESTION":
        question = str(question_row[1]) if len(question_row) > 1 and question_row[1] is not None else ""
    state.matrix = matrix
    state.degrees = [_display_cell(value) for value in raw_degrees]
    state.question = question
    state.message = "Данные загружены из ODS."
    return state


def _state_from_plain_ods(rows: list[list[object]], expected_size: int | None) -> TUIState:
    """Reads a simple square matrix with optional row/column labels."""
    if expected_size is not None:
        size = expected_size
    else:
        candidates = [len(row) for row in rows if row]
        if not candidates:
            raise ValueError("ODS не содержит строк таблицы.")
        size = min(candidates)
    if not 2 <= size <= 12:
        raise ValueError("Размер матрицы в ODS должен находиться в диапазоне 2..12.")

    for start, header in enumerate(rows):
        label_sets = (
            [f"П{index + 1}" for index in range(size)],
            [str(index + 1) for index in range(size)],
        )
        raw_header = [_display_cell(value) for value in header]
        for expected_labels in label_sets:
            if len(header) == size + 1 and raw_header[1:] == expected_labels:
                block = rows[start + 1:start + size + 1]
                column_offset = 1
            elif len(header) == size and raw_header == expected_labels:
                block = rows[start + 1:start + size + 1]
                column_offset = 1
            else:
                continue
            if len(block) != size or any(len(row) < size + column_offset for row in block):
                continue
            row_labels = [_display_cell(row[0]) for row in block]
            if row_labels != expected_labels:
                continue
            state = create_state(size)
            state.matrix = [
                [_display_cell(value) for value in row[column_offset:column_offset + size]]
                for row in block
            ]
            for index in range(size):
                if state.matrix[index][index] in {"0", "0.0", None, ""}:
                    state.matrix[index][index] = "-"
                if state.matrix[index][index] not in {"-", "—", "–"}:
                    break
                state.matrix[index][index] = "-"
            else:
                state.message = "Матрица с подписями загружена; степени и вопрос необходимо ввести вручную."
                return state

    for start in range(max(1, len(rows) - size + 1)):
        block = rows[start:start + size]
        if len(block) != size or any(len(row) < size for row in block):
            continue
        matrix = [[_display_cell(value) for value in row[:size]] for row in block]
        try:
            state = create_state(size)
            state.matrix = matrix
            # Diagonal is a fixed dash in this editor; source files may use 0.
            for index in range(size):
                if state.matrix[index][index] in {"0", "0.0", None, ""}:
                    state.matrix[index][index] = "-"
                if state.matrix[index][index] not in {"-", "—", "–"}:
                    raise ValueError("Диагональная ячейка ODS должна быть '-'.")
                state.matrix[index][index] = "-"
            state.message = "Матрица загружена из обычного ODS; степени и вопрос необходимо ввести вручную."
            return state
        except ValueError:
            continue
    raise ValueError("Не найдена квадратная матрица расстояний в ODS. Ожидается формат Task1 или простая матрица N×N.")


def load_tui_ods(path: str | Path, expected_size: int | None = None) -> TUIState:
    """Loads this editor's ODS format or a plain square distance matrix."""
    from .ioformats import read_workbook

    sheets = read_workbook(path)
    if "Task1" in sheets:
        selected = sheets["Task1"]
    elif len(sheets) == 1:
        selected = next(iter(sheets.values()))
    else:
        raise ValueError("ODS содержит несколько листов. Лист Task1 не найден.")
    rows = [list(row) for row in selected]
    marked = _state_from_marked_ods(rows)
    state = marked if marked is not None else _state_from_plain_ods(rows, expected_size)
    _symmetrize_loaded_matrix(state)
    return state


def save_current_state(state: TUIState) -> bool:
    """Сохраняет JSON-автокопию и, при наличии --save, ODS."""
    try:
        save_autosave_json(state)
        if state.save_file:
            save_tui_ods(state, state.save_file)
        state.dirty = False
        state.error = ""
        state.message = "Состояние сохранено" + (f" в {state.save_file}" if state.save_file else " в .tui_autosave.json") + "."
        return True
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        state.error = f"Ошибка сохранения: {exc}"
        return False


def _transliterate_ascii(value: str) -> str:
    """Fallback for terminals that cannot encode Cyrillic."""
    mapping = {
        "А":"A","Б":"B","В":"V","Г":"G","Д":"D","Е":"E","Ё":"Yo","Ж":"Zh","З":"Z","И":"I",
        "Й":"Y","К":"K","Л":"L","М":"M","Н":"N","О":"O","П":"P","Р":"R","С":"S","Т":"T",
        "У":"U","Ф":"F","Х":"Kh","Ц":"Ts","Ч":"Ch","Ш":"Sh","Щ":"Shch","Ъ":"","Ы":"Y",
        "Ь":"","Э":"E","Ю":"Yu","Я":"Ya",
    }
    mapping.update({key.lower(): value.lower() for key, value in list(mapping.items())})
    return "".join(mapping.get(character, character if ord(character) < 128 else "?") for character in value)


def _safe_addstr(stdscr, row: int, column: int, text: str, attr: int = 0, max_width: int | None = None) -> None:
    if curses is None:
        return
    height, width = stdscr.getmaxyx()
    if row < 0 or row >= height or column < 0 or column >= width:
        return
    allowed = max(0, width - column - 1)
    if max_width is not None:
        allowed = min(allowed, max_width)
    if allowed <= 0:
        return
    try:
        stdscr.addnstr(row, column, text, allowed, attr)
    except (UnicodeError, curses.error):
        fallback = _transliterate_ascii(text)
        try:
            stdscr.addnstr(row, column, fallback, allowed, attr)
        except curses.error:
            return


def _init_colors() -> dict[str, int]:
    """Initializes a conservative terminal palette and returns style attributes."""
    if curses is None:
        return {}
    attrs = {
        "title": curses.A_BOLD,
        "header": curses.A_BOLD,
        "filled": curses.A_NORMAL,
        "empty": curses.A_NORMAL,
        "diagonal": curses.A_DIM,
        "cursor": curses.A_REVERSE | curses.A_BOLD,
        "navigation": curses.A_BOLD,
        "error": curses.A_BOLD,
    }
    try:
        if not curses.has_colors():
            return attrs
        curses.start_color()
        try:
            curses.use_default_colors()
        except curses.error:
            pass
        palette = {
            1: (curses.COLOR_BLACK, curses.COLOR_WHITE),
            2: (curses.COLOR_YELLOW, -1),
            3: (curses.COLOR_WHITE, -1),
            4: (curses.COLOR_BLUE, -1),
            5: (curses.COLOR_RED, -1),
            6: (curses.COLOR_BLACK, -1),
        }
        for pair, (foreground, background) in palette.items():
            try:
                curses.init_pair(pair, foreground, background)
            except curses.error:
                continue
        attrs.update({
            "cursor": curses.color_pair(1) | curses.A_BOLD,
            "empty": curses.color_pair(2),
            "filled": curses.color_pair(3),
            "navigation": curses.color_pair(4) | curses.A_BOLD,
            "error": curses.color_pair(5) | curses.A_BOLD,
            "diagonal": curses.color_pair(6) | curses.A_DIM,
        })
    except curses.error:
        return attrs
    return attrs


def _draw_initial_screen(stdscr, state: TUIState, attrs: dict[str, int] | None = None) -> None:
    """Перерисовывает весь экран с фиксированными ячейками, цветом и курсором."""
    if curses is None:
        return
    styles = attrs or {}
    stdscr.erase()
    height, width = stdscr.getmaxyx()
    lines = render_screen_lines(state)
    matrix_lines = render_matrix_lines(state)
    required_width = max(len(line) for line in matrix_lines)
    if width < required_width + 2 or height < len(lines) + 1:
        _safe_addstr(stdscr, 0, 0, "Уменьшите N или увеличьте окно терминала.", styles.get("error", 0))
        stdscr.refresh()
        return

    for row, line in enumerate(lines[:height - 1]):
        attr = 0
        if row == 0 or row == 3 or line in {"СТЕПЕНИ ВЕРШИН (из рисунка):", "ВОПРОС:"}:
            attr = styles.get("title", curses.A_BOLD)
        elif line.startswith("Навигация:") or line.startswith("Ctrl+S:"):
            attr = styles.get("navigation", 0)
        elif state.error and (line in state.error.splitlines() or line.startswith(("SOLVED:", "AMBIGUOUS:", "CONTRADICTION:"))):
            attr = styles.get("error", 0)
        _safe_addstr(stdscr, row, 0, line, attr, width - 1)

    grid_start = 2
    cell_width = 5
    row_prefix = len(f"| {('П1').center(cell_width)} |")
    for row_index, row_values in enumerate(state.matrix):
        y = grid_start + 3 + 2 * row_index
        if y >= height - 1:
            break
        for column_index, value in enumerate(row_values):
            x = row_prefix + column_index * (cell_width + 3)
            shown = "" if value is None else str(value)
            if row_index == column_index:
                attr = styles.get("diagonal", curses.A_DIM)
            elif state.focus_area == "matrix" and state.cursor_pos == (row_index, column_index):
                attr = styles.get("cursor", curses.A_REVERSE)
            elif value is None:
                attr = styles.get("empty", 0)
            else:
                attr = styles.get("filled", 0)
            _safe_addstr(stdscr, y, x, f" {shown.center(cell_width)} |", attr, cell_width + 3)

    degree_line = grid_start + len(matrix_lines) + 2
    if state.focus_area == "degrees" and degree_line < height - 1:
        segments = [
            f"{chr(65 + index)} = [{value if value is not None else ' '}]"
            for index, value in enumerate(state.degrees)
        ]
        x = 0
        for index, segment in enumerate(segments):
            attr = styles.get("cursor", curses.A_REVERSE) if state.cursor_pos[0] == index else 0
            _safe_addstr(stdscr, degree_line, x, segment, attr, len(segment))
            x += len(segment) + 3

    question_line = grid_start + len(matrix_lines) + 5
    if state.focus_area == "question" and question_line < height - 1:
        question = state.question or "[ вопрос пока не заполнен ]"
        cursor = min(state.cursor_pos[1], len(question))
        if cursor < len(question):
            _safe_addstr(stdscr, question_line, cursor, question[cursor], styles.get("cursor", curses.A_REVERSE), 1)
        else:
            _safe_addstr(stdscr, question_line, cursor, " ", styles.get("cursor", curses.A_REVERSE), 1)
    if state.edit_mode and question_line + 1 < height - 1:
        _safe_addstr(stdscr, question_line + 1, 0, "ВВОД: " + state.edit_buffer, styles.get("cursor", curses.A_REVERSE), width - 1)
    stdscr.refresh()


def run_tui(
    task_number: int = 1,
    size: int = 7,
    load_file: str | None = None,
    save_file: str | None = None,
    *,
    initial_state: TUIState | None = None,
    result_sink: list | None = None,
) -> int:
    """Запускает кроссплатформенный редактор задания №1."""
    if task_number != 1:
        raise ValueError("TUI-редактор реализован только для задания №1.")
    if not 2 <= size <= 12:
        raise ValueError("--size должен находиться в диапазоне 2..12.")
    if curses is None:
        print("Для TUI на Windows установите зависимость: py -3.12 -m pip install windows-curses")
        return 2

    try:
        locale.setlocale(locale.LC_ALL, "")
    except (locale.Error, OSError):
        pass
    if initial_state is not None:
        state = initial_state
    elif load_file:
        try:
            state = load_tui_ods(load_file, expected_size=size)
        except (OSError, ValueError, KeyError, zipfile.BadZipFile, ET.ParseError) as exc:
            state = create_state(size)
            state.error = f"Не удалось загрузить ODS: {exc}"
    else:
        state = create_state(size)
    state.save_file = save_file

    def screen(stdscr) -> int:
        nonlocal state
        stdscr.keypad(True)
        try:
            curses.curs_set(0)
        except curses.error:
            pass
        attrs = _init_colors()
        stdscr.timeout(200)

        if not load_file and Path(state.autosave_path).is_file():
            _safe_addstr(stdscr, 0, 0, "Найдено автосохранение .tui_autosave.json. Загрузить? [Y/N]", attrs.get("navigation", 0))
            stdscr.refresh()
            while True:
                try:
                    choice = stdscr.get_wch()
                except curses.error:
                    continue
                if isinstance(choice, str) and choice.lower() in {"y", "н"}:
                    try:
                        loaded = load_autosave_json(state.autosave_path)
                        loaded.save_file = save_file
                        state = loaded
                        state.message = "Автосохранение восстановлено."
                    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
                        state.error = f"Автосохранение повреждено: {exc}"
                    break
                if isinstance(choice, str) and choice.lower() in {"n", "т"}:
                    break

        last_size = stdscr.getmaxyx()
        last_resize_poll = time.monotonic()
        while True:
            _draw_initial_screen(stdscr, state, attrs)
            try:
                key = stdscr.get_wch()
            except curses.error:
                key = None
            now = time.monotonic()
            if key is None:
                current_size = stdscr.getmaxyx()
                if current_size != last_size:
                    last_size = current_size
                    _draw_initial_screen(stdscr, state, attrs)
                elif os.name == "nt" and now - last_resize_poll >= 0.5:
                    last_resize_poll = now
                    terminal = shutil.get_terminal_size((current_size[1], current_size[0]))
                    requested = (terminal.lines, terminal.columns)
                    if requested != current_size and requested[0] > 0 and requested[1] > 0:
                        resize = getattr(curses, "resizeterm", None)
                        if resize is not None:
                            try:
                                resize(*requested)
                                last_size = stdscr.getmaxyx()
                            except curses.error:
                                pass
                continue
            if isinstance(key, int) and key == getattr(curses, "KEY_RESIZE", -9999):
                update = getattr(curses, "update_lines_cols", None)
                if update is not None:
                    try:
                        update()
                    except curses.error:
                        pass
                last_size = stdscr.getmaxyx()
                continue
            if state.edit_mode:
                process_edit_key(state, key)
                continue
            if key in ("\x03", 3):
                try:
                    save_autosave_json(state)
                except OSError:
                    pass
                return 0
            if key in ("q", "Q", "\x11", 17):
                if state.dirty:
                    _safe_addstr(stdscr, max(0, stdscr.getmaxyx()[0] - 2), 0,
                                 "Есть несохранённые изменения. Выйти? [Y/N]",
                                 attrs.get("error", 0))
                    stdscr.refresh()
                    try:
                        answer = stdscr.get_wch()
                    except curses.error:
                        continue
                    if not (isinstance(answer, str) and answer.lower() in {"y", "н"}):
                        continue
                return 0
            if key in ("\n", "\r", 10, 13):
                begin_edit(state)
                continue
            if key in ("\x13", 19):
                save_current_state(state)
                continue
            if key in ("\x12", 18) or (isinstance(key, int) and key == getattr(curses, "KEY_F9", -9998)):
                solve_current_state(state)
                continue
            handle_navigation(state, key)

    try:
        exit_code = int(curses.wrapper(screen))
        if result_sink is not None and state.result is not None:
            result_sink.append(state.result)
        return exit_code
    except KeyboardInterrupt:
        try:
            save_autosave_json(state)
        except OSError:
            pass
        if result_sink is not None and state.result is not None:
            result_sink.append(state.result)
        return 0

