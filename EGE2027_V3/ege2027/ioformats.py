"""Чтение табличных форматов без сети и сторонних библиотек."""
from __future__ import annotations

import csv
import io
import posixpath
import re
import zipfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timedelta
from fractions import Fraction
from pathlib import Path


MAX_ARCHIVE_BYTES = 128 * 1024 * 1024
MAX_ARCHIVE_MEMBERS = 4096
MAX_ARCHIVE_MEMBER_BYTES = 64 * 1024 * 1024
MAX_ARCHIVE_EXPANDED_BYTES = 256 * 1024 * 1024
MAX_ARCHIVE_COMPRESSION_RATIO = 200


def _open_limited_archive(path: str | Path) -> zipfile.ZipFile:
    """Открывает ZIP только после проверки размера, состава и коэффициента распаковки."""
    archive_path = Path(path)
    if archive_path.stat().st_size > MAX_ARCHIVE_BYTES:
        raise ValueError("ZIP превышает лимит сжатого размера")
    archive = zipfile.ZipFile(archive_path)
    try:
        members = archive.infolist()
        if len(members) > MAX_ARCHIVE_MEMBERS:
            raise ValueError("ZIP содержит больше допустимого числа элементов")
        names: set[str] = set()
        expanded_total = 0
        for member in members:
            normalized = member.filename.replace("\\", "/")
            parts = normalized.split("/")
            if normalized.startswith("/") or any(part == ".." for part in parts):
                raise ValueError(f"ZIP содержит небезопасный путь: {member.filename}")
            if normalized in names:
                raise ValueError(f"ZIP содержит повторяющийся путь: {member.filename}")
            names.add(normalized)
            if member.flag_bits & 0x1:
                raise ValueError("Зашифрованные ZIP-элементы не поддерживаются")
            if member.file_size > MAX_ARCHIVE_MEMBER_BYTES:
                raise ValueError(f"ZIP-элемент превышает лимит размера: {member.filename}")
            expanded_total += member.file_size
            if expanded_total > MAX_ARCHIVE_EXPANDED_BYTES:
                raise ValueError("Общий распакованный размер ZIP превышает лимит")
            ratio = member.file_size / max(1, member.compress_size)
            if ratio > MAX_ARCHIVE_COMPRESSION_RATIO:
                raise ValueError(f"Подозрительный коэффициент сжатия ZIP: {member.filename}")
        return archive
    except Exception:
        archive.close()
        raise


@dataclass
class SpreadsheetRows(list[list[object]]):
    """Строки листа с сохранёнными адресами и метаданными структуры."""

    formulas: dict[str, str]
    merged_ranges: list[str]
    cell_addresses: dict[str, object]
    tables: list[dict[str, str]]
    dimension: str | None

    def __init__(self, rows: list[list[object]], formulas: dict[str, str] | None = None,
                 merged_ranges: list[str] | None = None,
                 cell_addresses: dict[str, object] | None = None,
                 tables: list[dict[str, str]] | None = None,
                 dimension: str | None = None) -> None:
        super().__init__(rows)
        self.formulas = formulas or {}
        self.merged_ranges = merged_ranges or []
        self.cell_addresses = cell_addresses or {}
        self.tables = tables or []
        self.dimension = dimension


@dataclass(frozen=True)
class WorkbookReadResult:
    """Безопасный результат чтения книги без исключения в CLI-слое."""

    status: str
    sheets: dict[str, SpreadsheetRows]
    error: str = ""


def _col_index(cell_ref: str) -> int:
    """Преобразует буквенную часть A1-адреса в нулевой индекс столбца."""
    match = re.match(r"([A-Z]+)", cell_ref.upper())
    if not match:
        return 0
    value = 0
    for char in match.group(1):
        value = value * 26 + ord(char) - 64
    return value - 1


def _row_index(cell_ref: str) -> int:
    """Возвращает нулевой индекс строки из A1-адреса."""
    match = re.search(r"(\d+)$", cell_ref)
    return max(0, int(match.group(1)) - 1) if match else 0


def _a1(row: int, col: int) -> str:
    """Строит A1-адрес по нулевым индексам."""
    value = col + 1
    letters = ""
    while value:
        value, remainder = divmod(value - 1, 26)
        letters = chr(65 + remainder) + letters
    return f"{letters}{row + 1}"


def _exact_number(raw: str) -> object:
    """Преобразует десятичную запись без промежуточного float."""
    value = Fraction(raw)
    return value.numerator if value.denominator == 1 else value


def _element_text(node: ET.Element, namespace: str) -> str:
    return "".join(part.text or "" for part in node.findall(f".//{{{namespace}}}t"))


def _xlsx_date_styles(archive: zipfile.ZipFile) -> set[int]:
    """Определяет индексы стилей Excel, чьи форматы являются датами."""
    if "xl/styles.xml" not in archive.namelist():
        return set()
    root = ET.fromstring(archive.read("xl/styles.xml"))
    custom: set[int] = set()
    for node in root.findall(".//{*}numFmt"):
        code = node.attrib.get("formatCode", "")
        cleaned = re.sub(r'"[^"]*"|\\.', "", code).lower()
        if re.search(r"(y{1,4}|d{1,2}|h{1,2}|s{1,2})", cleaned) and re.search(r"[ymd]", cleaned):
            custom.add(int(node.attrib.get("numFmtId", "0")))
    date_ids = set(range(14, 23)) | {45, 46, 47} | custom
    xfs = root.find("{*}cellXfs")
    if xfs is None:
        return set()
    return {i for i, xf in enumerate(xfs) if int(xf.attrib.get("numFmtId", "0")) in date_ids}


def _excel_serial_date(raw: str) -> object:
    """Преобразует серийную дату Excel с точностью до микросекунды."""
    value = Fraction(raw)
    whole = value.numerator // value.denominator
    fraction = value - whole
    base = datetime(1899, 12, 30)
    result = base + timedelta(days=whole, microseconds=(fraction * 86400000000).__round__())
    return result.date() if result.time() == datetime.min.time() else result


def _relationship_map(root: ET.Element) -> dict[str, str]:
    return {node.attrib["Id"]: node.attrib["Target"] for node in root if "Id" in node.attrib and "Target" in node.attrib}


def _xlsx_sheets(path: Path) -> dict[str, SpreadsheetRows]:
    """Читает sharedStrings, inlineStr, типы ячеек, формулы и слияния XLSX."""
    main = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    rel = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    with _open_limited_archive(path) as archive:
        names = set(archive.namelist())
        if "xl/workbook.xml" not in names or "xl/_rels/workbook.xml.rels" not in names:
            raise ValueError("файл повреждён/структура XLSX не поддержана: отсутствует workbook или relationships")
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            strings = ET.fromstring(archive.read("xl/sharedStrings.xml"))
            shared = [_element_text(si, main) for si in strings.findall(f"{{{main}}}si")]
        date_styles = _xlsx_date_styles(archive)
        workbook = ET.fromstring(archive.read("xl/workbook.xml"))
        rels = ET.fromstring(archive.read("xl/_rels/workbook.xml.rels"))
        rel_map = _relationship_map(rels)
        result: dict[str, SpreadsheetRows] = {}
        for sheet in workbook.findall(f".//{{{main}}}sheet"):
            name = sheet.attrib.get("name", "Лист")
            rid = sheet.attrib.get(f"{{{rel}}}id", "")
            target = rel_map.get(rid)
            if not target:
                raise ValueError(f"файл повреждён/структура XLSX не поддержана: нет relationship листа {name}")
            sheet_path = posixpath.normpath(target.lstrip("/") if target.startswith("/") else posixpath.join("xl", target))
            if sheet_path not in names:
                raise ValueError(f"файл повреждён/структура XLSX не поддержана: отсутствует {sheet_path}")
            root = ET.fromstring(archive.read(sheet_path))
            dimension_node = root.find(f"{{{main}}}dimension")
            dimension = dimension_node.attrib.get("ref") if dimension_node is not None else None
            cells_by_row: dict[int, dict[int, object]] = {}
            formulas: dict[str, str] = {}
            addresses: dict[str, object] = {}
            max_row = max_col = -1
            for row_node in root.findall(f".//{{{main}}}sheetData/{{{main}}}row"):
                row_number = int(row_node.attrib.get("r", str(max_row + 2))) - 1
                for cell in row_node.findall(f"{{{main}}}c"):
                    address = cell.attrib.get("r", _a1(row_number, 0))
                    row_idx, col_idx = _row_index(address), _col_index(address)
                    max_row, max_col = max(max_row, row_idx), max(max_col, col_idx)
                    kind = cell.attrib.get("t", "n")
                    value_node = cell.find(f"{{{main}}}v")
                    formula_node = cell.find(f"{{{main}}}f")
                    if formula_node is not None:
                        formulas[address] = formula_node.text or ""
                    raw = value_node.text if value_node is not None else None
                    if kind == "inlineStr":
                        value: object = _element_text(cell, main) or None
                    elif raw is None:
                        value = None
                    elif kind == "s":
                        index = int(raw)
                        if not 0 <= index < len(shared):
                            raise ValueError(f"файл повреждён/структура XLSX не поддержана: sharedStrings index {index}")
                        value = shared[index]
                    elif kind == "b":
                        value = raw == "1"
                    elif kind == "e":
                        value = f"#ERROR:{raw}"
                    elif kind == "str":
                        value = raw
                    elif kind == "d":
                        value = datetime.fromisoformat(raw.replace("Z", "+00:00"))
                        if value.time() == datetime.min.time():
                            value = value.date()
                    else:
                        style = int(cell.attrib.get("s", "0"))
                        value = _excel_serial_date(raw) if style in date_styles else _exact_number(raw)
                    cells_by_row.setdefault(row_idx, {})[col_idx] = value
                    addresses[address] = value
            merged: list[str] = []
            merge_node = root.find(f"{{{main}}}mergeCells")
            if merge_node is not None:
                for item in merge_node.findall(f"{{{main}}}mergeCell"):
                    reference = item.attrib.get("ref", "")
                    if not reference:
                        continue
                    merged.append(reference)
                    start, end = reference.split(":") if ":" in reference else (reference, reference)
                    r1, c1, r2, c2 = _row_index(start), _col_index(start), _row_index(end), _col_index(end)
                    if r2 < r1 or c2 < c1:
                        raise ValueError(f"лист {name}: некорректный диапазон объединения {reference}")
                    next_rows, next_cols = max(max_row, r2) + 1, max(max_col, c2) + 1
                    if next_rows * next_cols > 1_000_000:
                        raise ValueError(f"лист {name}: диапазон объединения превышает лимит 1 000 000 ячеек")
                    max_row, max_col = next_rows - 1, next_cols - 1
                    for row_idx in range(r1, r2 + 1):
                        for col_idx in range(c1, c2 + 1):
                            if (row_idx, col_idx) != (r1, c1):
                                cells_by_row.setdefault(row_idx, {})[col_idx] = None
                                addresses[_a1(row_idx, col_idx)] = None
            if max_row >= 0 and (max_row + 1) * (max_col + 1) > 1_000_000:
                raise ValueError(f"лист {name}: фактическая область превышает лимит 1 000 000 ячеек")
            rows = [[cells_by_row.get(r, {}).get(c) for c in range(max_col + 1)] for r in range(max_row + 1)]
            sheet_tables: list[dict[str, str]] = []
            sheet_rels_path = posixpath.join(posixpath.dirname(sheet_path), "_rels", posixpath.basename(sheet_path) + ".rels")
            if sheet_rels_path in names:
                sheet_rels = ET.fromstring(archive.read(sheet_rels_path))
                table_rel_map = _relationship_map(sheet_rels)
                for part in root.findall(f".//{{{main}}}tablePart"):
                    table_target = table_rel_map.get(part.attrib.get(f"{{{rel}}}id", ""))
                    if not table_target:
                        continue
                    table_path = posixpath.normpath(posixpath.join(posixpath.dirname(sheet_path), table_target))
                    if table_path in names:
                        table_root = ET.fromstring(archive.read(table_path))
                        sheet_tables.append({key: table_root.attrib.get(key, "") for key in ("name", "displayName", "ref")})
            result[name] = SpreadsheetRows(rows, formulas, merged, addresses, sheet_tables, dimension)
        return result


def _ods_value(cell: ET.Element, ns: dict[str, str]) -> object:
    """Извлекает значение ячейки ODS в точном типе."""
    office = "{" + ns["office"] + "}"
    value_type = cell.attrib.get(office + "value-type", "")
    raw = cell.attrib.get(office + "value")
    if value_type == "boolean":
        boolean_raw = cell.attrib.get(office + "boolean-value", raw)
        return boolean_raw == "true"
    if value_type in ("float", "currency", "percentage") and raw is not None:
        return _exact_number(raw)
    if value_type == "date" and cell.attrib.get(office + "date-value"):
        value = cell.attrib[office + "date-value"]
        parsed = datetime.fromisoformat(value)
        return parsed.date() if parsed.time() == datetime.min.time() else parsed
    if value_type == "time" and cell.attrib.get(office + "time-value"):
        return cell.attrib[office + "time-value"]
    text = "".join((node.text or "") for node in cell.findall(".//{" + ns["text"] + "}p"))
    return raw if raw is not None else text if text else None


def _ods_sheets(path: Path) -> dict[str, SpreadsheetRows]:
    """Разворачивает ODS-повторы с ограничением и обрезкой хвостовых пустот."""
    ns = {"table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
          "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
          "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0"}
    table_ns = "{" + ns["table"] + "}"
    with _open_limited_archive(path) as archive:
        if "content.xml" not in archive.namelist():
            raise ValueError("файл повреждён/структура ODS не поддержана: отсутствует content.xml")
        root = ET.fromstring(archive.read("content.xml"))
    result: dict[str, SpreadsheetRows] = {}
    for table in root.findall(".//table:table", ns):
        name = table.attrib.get(table_ns + "name", "Лист")
        records: list[tuple[int, list[object], list[str]]] = []
        row_cursor = 0
        for row_node in table.findall("table:table-row", ns):
            row_repeat = max(1, int(row_node.attrib.get(table_ns + "number-rows-repeated", "1")))
            segments: list[tuple[object, int]] = []
            merge_refs: list[str] = []
            for cell in list(row_node):
                if cell.tag not in (table_ns + "table-cell", table_ns + "covered-table-cell"):
                    continue
                repeat = max(1, int(cell.attrib.get(table_ns + "number-columns-repeated", "1")))
                value = _ods_value(cell, ns) if cell.tag == table_ns + "table-cell" else None
                segments.append((value, repeat))
                col_span = int(cell.attrib.get(table_ns + "number-columns-spanned", "1"))
                row_span = int(cell.attrib.get(table_ns + "number-rows-spanned", "1"))
                if col_span > 1 or row_span > 1:
                    col_start = sum(count for _, count in segments[:-1])
                    row_end = row_cursor + row_span - 1
                    col_end = col_start + col_span - 1
                    merge_refs.append(f"{_a1(row_cursor, col_start)}:{_a1(row_end, col_end)}")
            while segments and segments[-1][0] is None:
                segments.pop()
            row_width = sum(repeat for _, repeat in segments)
            if row_width > 1_000_000:
                raise ValueError(f"лист {name}: повтор столбцов превышает лимит 1 000 000 ячеек")
            values = [value for value, repeat in segments for _ in range(repeat)]
            records.append((row_repeat, values, merge_refs))
            row_cursor += row_repeat
        last_nonempty = max((i for i, (_, values, _) in enumerate(records) if values), default=-1)
        rows: list[list[object]] = []
        merges: list[str] = []
        addresses: dict[str, object] = {}
        max_width = 0
        if last_nonempty >= 0:
            for repeat_rows, values, merge_refs in records[:last_nonempty + 1]:
                if len(rows) + repeat_rows > 1_000_000:
                    raise ValueError(f"лист {name}: число строк ODS превышает лимит")
                max_width = max(max_width, len(values))
                if (len(rows) + repeat_rows) * max(1, max_width) > 1_000_000:
                    raise ValueError(f"лист {name}: область ODS превышает лимит 1 000 000 ячеек")
                for _ in range(repeat_rows):
                    rows.append(list(values))
                merges.extend(merge_refs)
            width = max((len(row) for row in rows), default=0)
            if len(rows) * width > 1_000_000:
                raise ValueError(f"лист {name}: область ODS превышает лимит 1 000 000 ячеек")
            for r, row in enumerate(rows):
                row.extend([None] * (width - len(row)))
                for c, value in enumerate(row):
                    if value is not None:
                        addresses[_a1(r, c)] = value
        result[name] = SpreadsheetRows(rows, {}, merges, addresses, [], None)
    return result


def _decode_text(path: Path) -> str:
    """Декодирует UTF-8 BOM, UTF-16 BOM или legacy cp1251 без потери байтов."""
    data = path.read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        try:
            return data.decode("utf-16")
        except UnicodeDecodeError:
            pass
    for encoding in ("utf-8-sig", "cp1251"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise ValueError("кодировка файла не поддерживается (ожидается UTF-8, UTF-16 или cp1251)")


def _parse_csv_value(item: str, delimiter: str) -> object:
    value = item.strip()
    if not value:
        return None
    if re.fullmatch(r"[+-]?\d+", value):
        return int(value)
    decimal = value
    if delimiter != "," and value.count(",") == 1 and re.fullmatch(r"[+-]?\d+,\d+", value):
        fraction_digits = len(value.rsplit(",", 1)[1])
        if fraction_digits != 3:
            decimal = value.replace(",", ".")
    if re.fullmatch(r"[+-]?\d+\.\d+", decimal):
        return _exact_number(decimal)
    return value


def _text_table(path: Path) -> dict[str, SpreadsheetRows]:
    """Читает CSV/TSV/TXT с определением кодировки и разделителя."""
    text = _decode_text(path)
    sample = text[:8192]
    try:
        delimiter = csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        delimiter = "\t" if path.suffix.lower() == ".tsv" or "\t" in sample else ";" if sample.count(";") > sample.count(",") else ","
    if path.suffix.lower() == ".txt" and not any(mark in sample for mark in (",", ";", "\t", "|")):
        records = [re.split(r"\s+", line.strip()) for line in text.splitlines() if line.strip()]
        delimiter = " "
    else:
        records = list(csv.reader(io.StringIO(text, newline=""), delimiter=delimiter))
    rows = [[_parse_csv_value(value, delimiter) for value in row] for row in records if row]
    addresses: dict[str, object] = {}
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            if value is not None:
                addresses[_a1(r, c)] = value
    return {"Лист1": SpreadsheetRows(rows, cell_addresses=addresses)}


def read_odt_paragraphs(path: str | Path) -> list[str]:
    """Извлекает абзацы и заголовки из ODT без сторонних библиотек."""
    ns = {"text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0", "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0"}
    def extract(node: ET.Element) -> str:
        pieces = [node.text or ""]
        for child in node:
            if child.tag == "{" + ns["text"] + "}s":
                pieces.append(" " * max(1, min(int(child.attrib.get("{" + ns["text"] + "}c", "1")), 10000)))
            elif child.tag == "{" + ns["text"] + "}tab":
                pieces.append("\t")
            elif child.tag == "{" + ns["text"] + "}line-break":
                pieces.append("\n")
            else:
                pieces.append(extract(child))
            pieces.append(child.tail or "")
        return "".join(pieces)
    with _open_limited_archive(Path(path)) as archive:
        if "content.xml" not in archive.namelist():
            raise ValueError("В ODT-архиве отсутствует content.xml")
        root = ET.fromstring(archive.read("content.xml"))
    body = root.find(".//office:body", ns)
    if body is None:
        raise ValueError("В ODT не найден текстовый документ")
    paragraphs = [extract(node).strip() for node in body.iter() if node.tag in ("{" + ns["text"] + "}p", "{" + ns["text"] + "}h")]
    result = [value for value in paragraphs if value]
    if not result:
        raise ValueError("В ODT не найдено текстовых абзацев")
    return result


def read_workbook_safe(path: str | Path) -> WorkbookReadResult:
    """Возвращает status=error вместо traceback при повреждённом файле."""
    p = Path(path)
    try:
        ext = p.suffix.lower()
        if ext == ".xlsx":
            sheets = _xlsx_sheets(p)
        elif ext == ".ods":
            sheets = _ods_sheets(p)
        elif ext in (".csv", ".tsv", ".txt"):
            sheets = _text_table(p)
        else:
            return WorkbookReadResult("error", {}, f"Формат {ext or '(без расширения)'} не поддерживается")
        return WorkbookReadResult("ok", sheets)
    except (OSError, zipfile.BadZipFile, KeyError, ET.ParseError, ValueError, IndexError, OverflowError) as exc:
        return WorkbookReadResult("error", {}, f"файл повреждён/структура не поддержана: {exc}")


def read_workbook(path: str | Path) -> dict[str, SpreadsheetRows]:
    """Читает XLSX, ODS, CSV, TSV или TXT; пустые клетки возвращает как None."""
    result = read_workbook_safe(path)
    if result.status != "ok":
        raise ValueError(result.error)
    return result.sheets


def first_sheet_rows(path: str | Path, sheet: str | None = None) -> list[list[object]]:
    """Возвращает строки одного листа; многолистовую книгу не выбирает наугад."""
    sheets = read_workbook(path)
    if sheet:
        if sheet not in sheets:
            raise ValueError(f"Лист {sheet!r} не найден. Доступные листы: {', '.join(sheets)}")
        return sheets[sheet]
    if len(sheets) != 1:
        raise ValueError(f"В книге несколько листов: {', '.join(sheets)}. Укажите лист явно.")
    return next(iter(sheets.values()))
