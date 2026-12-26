"""ODS cell-border extraction for the five-launch Robot task."""
from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
import re
import xml.etree.ElementTree as ET

from .ioformats import _open_limited_archive, read_workbook
from .robot_grid import (
    Cell, Edge, solve_task18_robot_grid_five_launches,
    solve_task18_robot_grid_to_terminal_corners,
)


OFFICE_NS = "urn:oasis:names:tc:opendocument:xmlns:office:1.0"
TABLE_NS = "urn:oasis:names:tc:opendocument:xmlns:table:1.0"
STYLE_NS = "urn:oasis:names:tc:opendocument:xmlns:style:1.0"
FO_NS = "urn:oasis:names:tc:opendocument:xmlns:xsl-fo-compatible:1.0"
NS = {"office": OFFICE_NS, "table": TABLE_NS, "style": STYLE_NS, "fo": FO_NS}
TABLE = "{" + TABLE_NS + "}"
STYLE = "{" + STYLE_NS + "}"
FO = "{" + FO_NS + "}"


@dataclass(frozen=True)
class RobotGridWorkbook:
    weights: tuple[tuple[int, ...], ...]
    starts: tuple[Cell, ...]
    blocked_edges: frozenset[Edge]
    sheet_name: str
    blocked_edge_thicknesses_pt: tuple[tuple[Edge, float | None], ...] = ()


def _border_state(raw: str | None) -> tuple[bool, float | None]:
    if not raw:
        return False, None
    value = raw.strip().lower()
    if not value or "none" in value or "hidden" in value:
        return False, None
    if "thick" in value or "double" in value:
        return True, None
    match = re.search(r"(\d+(?:\.\d+)?)\s*(cm|mm|pt|px|in)\b", value)
    if not match:
        return False, None
    amount = float(match.group(1))
    unit = match.group(2)
    points = amount * {
        "cm": 72.0 / 2.54,
        "mm": 72.0 / 25.4,
        "pt": 1.0,
        "px": 0.75,
        "in": 72.0,
    }[unit]
    return points > 0.0, points if points > 0.0 else None


def _is_thick_border(raw: str | None) -> bool:
    """Keep the existing ODS wall interpretation; width diagnostics are separate."""
    # IN2610201: all 90 extracted internal boundaries measure exactly 4.0 pt.
    # No thin (<0.1 pt) versus thick (>=0.5 pt) populations exist in this
    # workbook, so a new width threshold would not distinguish walls from
    # formatting noise and would only risk changing the verified path graph.
    return _border_state(raw)[0]


def _style_border_definitions(
    roots: list[ET.Element],
) -> dict[str, dict[str, tuple[bool, float | None]]]:
    raw_styles: dict[str, tuple[str | None, dict[str, str]]] = {}
    default_raw: dict[str, str] = {}
    for root in roots:
        for node in root.findall(".//style:default-style", NS):
            if node.attrib.get(STYLE + "family") != "table-cell":
                continue
            props = node.find("style:table-cell-properties", NS)
            if props is not None:
                general = props.attrib.get(FO + "border")
                for side in ("left", "right", "top", "bottom"):
                    default_raw[side] = props.attrib.get(FO + "border-" + side, general or "")
        for node in root.findall(".//style:style", NS):
            if node.attrib.get(STYLE + "family") != "table-cell":
                continue
            name = node.attrib.get(STYLE + "name")
            if not name:
                continue
            props = node.find("style:table-cell-properties", NS)
            own: dict[str, str] = {}
            if props is not None:
                general = props.attrib.get(FO + "border")
                for side in ("left", "right", "top", "bottom"):
                    raw = props.attrib.get(FO + "border-" + side, general)
                    if raw is not None:
                        own[side] = raw
            raw_styles[name] = (node.attrib.get(STYLE + "parent-style-name"), own)

    resolved: dict[str, dict[str, tuple[bool, float | None]]] = {}
    visiting: set[str] = set()

    def resolve(name: str) -> dict[str, tuple[bool, float | None]]:
        if name in resolved:
            return resolved[name]
        if name in visiting:
            return {side: (False, None) for side in ("left", "right", "top", "bottom")}
        visiting.add(name)
        parent, own = raw_styles.get(name, (None, {}))
        inherited = resolve(parent) if parent and parent in raw_styles else {
            side: _border_state(default_raw.get(side))
            for side in ("left", "right", "top", "bottom")
        }
        merged = dict(inherited)
        for side, raw in own.items():
            merged[side] = _border_state(raw)
        visiting.remove(name)
        resolved[name] = merged
        return merged

    for name in raw_styles:
        resolve(name)
    return resolved


def read_robot_grid_ods(
    path: str | Path, sheet: str | None = None, *, allow_no_starts: bool = False
) -> RobotGridWorkbook:
    """Reads coin values and interprets thick ODS cell borders as walls."""
    file_path = Path(path)
    if file_path.suffix.lower() != ".ods":
        raise ValueError("Для автоматического извлечения стен требуется файл ODS")
    workbook = read_workbook(file_path)
    if sheet:
        if sheet not in workbook:
            raise ValueError(f"Лист {sheet!r} не найден; доступны: {', '.join(workbook)}")
        selected_name = sheet
    elif len(workbook) == 1:
        selected_name = next(iter(workbook))
    else:
        # Variant workbooks can contain instruction/reference tabs beside the
        # styled grid. Select the unique sheet with at least five legal starts.
        candidates = []
        diagnostics = []
        for candidate_name in workbook:
            try:
                candidate = read_robot_grid_ods(file_path, candidate_name)
            except (OSError, ValueError, KeyError, ET.ParseError, IndexError) as exc:
                diagnostics.append(f"{candidate_name}: {exc}")
                continue
            diagnostics.append(
                f"{candidate_name}: {len(candidate.weights)}x{len(candidate.weights[0])}, "
                f"starts={len(candidate.starts)}, walls={len(candidate.blocked_edges)}"
            )
            if len(candidate.starts) >= 5:
                candidates.append(candidate)
        if len(candidates) == 1:
            return candidates[0]
        if len(candidates) > 1:
            names = ", ".join(item.sheet_name for item in candidates)
            raise ValueError("В ODS несколько листов с подходящими роботами; укажите лист явно: " + names)
        raise ValueError(
            "Не найден единственный лист с таблицей робота и минимум пятью стартами; "
            "диагностика: " + " | ".join(diagnostics)
        )
    rows = workbook[selected_name]
    non_empty = [
        (r, c, value)
        for r, row in enumerate(rows)
        for c, value in enumerate(row)
        if value is not None
    ]
    if not non_empty:
        raise ValueError("В выбранном листе нет значений монет")
    row_min = min(item[0] for item in non_empty)
    row_max = max(item[0] for item in non_empty)
    col_min = min(item[1] for item in non_empty)
    col_max = max(item[1] for item in non_empty)
    size = row_max - row_min + 1
    if size != col_max - col_min + 1 or not 2 <= size <= 29:
        raise ValueError(
            f"Ожидалась квадратная таблица N×N, 2≤N≤29; найден диапазон "
            f"{size}×{col_max - col_min + 1}"
        )

    weights_list: list[tuple[int, ...]] = []
    for r in range(row_min, row_max + 1):
        row_values: list[int] = []
        for c in range(col_min, col_max + 1):
            value = rows[r][c] if c < len(rows[r]) else None
            if isinstance(value, Fraction) and value.denominator == 1:
                value = value.numerator
            if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 100:
                raise ValueError(
                    f"Ячейка таблицы ({r + 1},{c + 1}) должна содержать целую монету 1..100; получено {value!r}"
                )
            row_values.append(value)
        weights_list.append(tuple(row_values))
    weights = tuple(weights_list)

    with _open_limited_archive(file_path) as archive:
        if "content.xml" not in archive.namelist():
            raise ValueError("ODS не содержит content.xml")
        content_root = ET.fromstring(archive.read("content.xml"))
        roots = [content_root]
        if "styles.xml" in archive.namelist():
            roots.append(ET.fromstring(archive.read("styles.xml")))

    tables = content_root.findall(".//table:table", NS)
    selected_tables = [
        node for node in tables
        if node.attrib.get(TABLE + "name", "Лист") == selected_name
    ]
    if len(selected_tables) != 1:
        raise ValueError(f"Не удалось однозначно найти таблицу ODS {selected_name!r}")
    table = selected_tables[0]
    borders_by_style = _style_border_definitions(roots)

    # Read default styles only for the used rectangle: ODS files often repeat
    # thousands of empty trailing columns/rows.
    column_defaults: list[str | None] = []
    for column in table.findall("table:table-column", NS):
        count = int(column.attrib.get(TABLE + "number-columns-repeated", "1"))
        if count < 1 or count > 1_000_000:
            raise ValueError("Некорректный повтор столбцов ODS")
        style_name = column.attrib.get(TABLE + "default-cell-style-name")
        take = min(count, col_max + 1 - len(column_defaults))
        if take > 0:
            column_defaults.extend([style_name] * take)
        if len(column_defaults) >= col_max + 1:
            break

    cell_styles: dict[tuple[int, int], str] = {}
    row_index = 0
    for row_node in table.findall("table:table-row", NS):
        if row_index > row_max:
            break
        row_repeat = int(row_node.attrib.get(TABLE + "number-rows-repeated", "1"))
        if row_repeat < 1 or row_repeat > 1_000_000:
            raise ValueError("Некорректный повтор строк ODS")
        rows_to_map = min(row_repeat, row_max - row_index + 1)
        row_default = row_node.attrib.get(TABLE + "default-cell-style-name")
        column_index = 0
        for cell in list(row_node):
            if cell.tag not in (TABLE + "table-cell", TABLE + "covered-table-cell"):
                continue
            repeat = int(cell.attrib.get(TABLE + "number-columns-repeated", "1"))
            if repeat < 1 or repeat > 1_000_000:
                raise ValueError("Некорректный повтор ячеек ODS")
            style_name = cell.attrib.get(TABLE + "style-name") or row_default
            for offset in range(min(repeat, max(0, col_max + 1 - column_index))):
                absolute_col = column_index + offset
                active_style = style_name or (
                    column_defaults[absolute_col]
                    if absolute_col < len(column_defaults) else None
                )
                if active_style:
                    for row_offset in range(rows_to_map):
                        cell_styles[(row_index + row_offset, absolute_col)] = active_style
            column_index += repeat
            if column_index > col_max:
                break
        row_index += rows_to_map

    def wall_state(row: int, column: int, side: str) -> tuple[bool, float | None]:
        style_name = cell_styles.get((row, column))
        if style_name is None:
            return False, None
        return borders_by_style.get(style_name, {}).get(side, (False, None))

    def has_wall(row: int, column: int, side: str) -> bool:
        return wall_state(row, column, side)[0]

    starts: list[Cell] = []
    blocked_edges: set[Edge] = set()
    blocked_edge_thicknesses: dict[Edge, float | None] = {}
    for r in range(size):
        for c in range(size):
            absolute_r, absolute_c = row_min + r, col_min + c
            top_wall = has_wall(absolute_r, absolute_c, "top")
            if r > 0:
                top_wall = top_wall or has_wall(absolute_r - 1, absolute_c, "bottom")
            left_wall = has_wall(absolute_r, absolute_c, "left")
            if c > 0:
                left_wall = left_wall or has_wall(absolute_r, absolute_c - 1, "right")
            if top_wall and left_wall:
                starts.append((r, c))
            if c + 1 < size:
                right_states = (
                    wall_state(absolute_r, absolute_c, "right"),
                    wall_state(absolute_r, absolute_c + 1, "left"),
                )
                if any(blocked for blocked, _ in right_states):
                    edge = ((r, c), (r, c + 1))
                    blocked_edges.add(edge)
                    widths = [width for blocked, width in right_states if blocked and width is not None]
                    blocked_edge_thicknesses[edge] = max(widths) if widths else None
            if r + 1 < size:
                bottom_states = (
                    wall_state(absolute_r, absolute_c, "bottom"),
                    wall_state(absolute_r + 1, absolute_c, "top"),
                )
                if any(blocked for blocked, _ in bottom_states):
                    edge = ((r, c), (r + 1, c))
                    blocked_edges.add(edge)
                    widths = [width for blocked, width in bottom_states if blocked and width is not None]
                    blocked_edge_thicknesses[edge] = max(widths) if widths else None

    if not starts and not allow_no_starts:
        raise ValueError(
            "Не обнаружены стартовые клетки: в таблице не найдено ни одной клетки "
            "с явными границами сверху и слева"
        )
    thicknesses = tuple(
        (edge, blocked_edge_thicknesses.get(edge))
        for edge in sorted(blocked_edges)
    )
    return RobotGridWorkbook(
        weights, tuple(starts), frozenset(blocked_edges), selected_name, thicknesses
    )



def solve_task18_from_coin_43_ods(path: str | Path, sheet: str | None = None):
    """Solves the IN2610201 grid from the unique cell containing coin 43."""
    from .model import Solution

    try:
        grid = read_robot_grid_ods(path, sheet, allow_no_starts=True)
        locations = [
            (r, c)
            for r, row in enumerate(grid.weights)
            for c, value in enumerate(row)
            if value == 43
        ]
        if len(locations) != 1:
            return Solution(
                18, "robot_grid", "single_start_to_terminal_corners", "needs_input",
                warnings=[f"Монета 43 должна встречаться ровно один раз; найдено {len(locations)}."],
                missing=["Уникальная стартовая клетка с монетой 43"],
                parameters={
                    "source_file": str(path),
                    "sheet": grid.sheet_name,
                    "coin_43_locations": [list(cell) for cell in locations],
                    "wall_mode": "walls" if grid.blocked_edges else "no_walls",
                },
                confidence=25,
            )
        start = locations[0]
        if grid.weights[start[0]][start[1]] != 43:
            raise RuntimeError("Start coin lookup mismatch")
        wall_mode = "walls" if grid.blocked_edges else "no_walls"
        result = solve_task18_robot_grid_to_terminal_corners(
            grid.weights, grid.blocked_edges, start, wall_mode=wall_mode
        )
        result.parameters.update({
            "source_file": str(path),
            "sheet": grid.sheet_name,
            "coin_43_unique": True,
            "parser_start_cells": len(grid.starts),
            "blocked_edge_thicknesses_pt": [
                {
                    "from_1_based": [edge[0][0] + 1, edge[0][1] + 1],
                    "to_1_based": [edge[1][0] + 1, edge[1][1] + 1],
                    "thickness_pt": thickness,
                }
                for edge, thickness in grid.blocked_edge_thicknesses_pt
            ],
            "wall_detection": (
                f"{len(grid.blocked_edges)} запрещённых внутренних переходов"
                if grid.blocked_edges else "внутренних стен нет"
            ),
        })
        return result
    except (OSError, ValueError, KeyError, ET.ParseError, IndexError, RuntimeError) as exc:
        return Solution(
            18, "robot_grid", "single_start_to_terminal_corners", "needs_input",
            warnings=[str(exc)],
            missing=["ODS с квадратной таблицей монет и сохранённым форматированием толстых стен."],
            confidence=20,
        )



def solve_task18_from_ods(
    path: str | Path,
    sheet: str | None = None,
    launches: int = 5,
):
    """Loads ODS wall geometry and solves the five-distinct-start variant."""
    from .model import Solution

    try:
        grid = read_robot_grid_ods(path, sheet)
        result = solve_task18_robot_grid_five_launches(
            grid.weights, grid.starts, blocked_edges=set(grid.blocked_edges),
            launches=launches,
        )
        result.parameters["source_file"] = str(path)
        result.parameters["sheet"] = grid.sheet_name
        result.parameters["grid_size"] = len(grid.weights)
        result.parameters["candidate_start_count"] = len(grid.starts)
        result.parameters["blocked_edge_count"] = len(grid.blocked_edges)
        return result
    except (OSError, ValueError, KeyError, ET.ParseError, IndexError) as exc:
        return Solution(
            18, "robot_grid", "five_distinct_starts_to_bottom_right", "needs_input",
            warnings=[str(exc)],
            missing=["ODS с квадратной таблицей монет и сохранённым форматированием толстых стен."],
            confidence=20,
        )
