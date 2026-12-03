"""Чтение табличных форматов без сети и сторонних библиотек."""
from __future__ import annotations
import csv
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path


def _col_index(cell_ref: str) -> int:
    letters = re.match(r"[A-Z]+", cell_ref.upper())
    if not letters:
        return 0
    value = 0
    for ch in letters.group(0):
        value = value * 26 + ord(ch) - 64
    return value - 1


def _xlsx_sheets(path: Path) -> dict[str, list[list[object]]]:
    ns = {
        "m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
        "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
        "p": "http://schemas.openxmlformats.org/package/2006/relationships",
    }
    with zipfile.ZipFile(path) as zf:
        shared = []
        if "xl/sharedStrings.xml" in zf.namelist():
            root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", ns):
                shared.append("".join(t.text or "" for t in si.findall(".//m:t", ns)))
        workbook = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rel_map = {rel.attrib["Id"]: rel.attrib["Target"] for rel in rels}
        result = {}
        for sheet in workbook.findall("m:sheets/m:sheet", ns):
            name = sheet.attrib.get("name", "Лист")
            rid = sheet.attrib.get("{" + ns["r"] + "}id")
            target = rel_map.get(rid, "worksheets/sheet1.xml")
            target = target.lstrip("/")
            if not target.startswith("xl/"):
                target = "xl/" + target
            root = ET.fromstring(zf.read(target))
            rows = []
            for row in root.findall(".//m:sheetData/m:row", ns):
                cells = {}
                max_col = -1
                for cell in row.findall("m:c", ns):
                    idx = _col_index(cell.attrib.get("r", "A1"))
                    max_col = max(max_col, idx)
                    typ = cell.attrib.get("t")
                    value_node = cell.find("m:v", ns)
                    if typ == "inlineStr":
                        value = "".join(t.text or "" for t in cell.findall(".//m:t", ns))
                    elif value_node is None:
                        value = ""
                    else:
                        raw = value_node.text or ""
                        if typ == "s":
                            value = shared[int(raw)]
                        else:
                            try:
                                num = float(raw)
                                value = int(num) if num.is_integer() else num
                            except ValueError:
                                value = raw
                    cells[idx] = value
                rows.append([cells.get(i, "") for i in range(max_col + 1)])
            result[name] = rows
        return result


def _ods_sheets(path: Path) -> dict[str, list[list[object]]]:
    ns = {
        "table": "urn:oasis:names:tc:opendocument:xmlns:table:1.0",
        "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
        "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
    }
    with zipfile.ZipFile(path) as zf:
        root = ET.fromstring(zf.read("content.xml"))
    result = {}
    for table in root.findall(".//table:table", ns):
        name = table.attrib.get("{" + ns["table"] + "}name", "Лист")
        rows = []
        for row_node in table.findall("table:table-row", ns):
            repeat_rows = int(row_node.attrib.get("{" + ns["table"] + "}number-rows-repeated", "1"))
            row = []
            for cell in list(row_node):
                if cell.tag.endswith("table-cell") or cell.tag.endswith("covered-table-cell"):
                    repeat_cols = int(cell.attrib.get("{" + ns["table"] + "}number-columns-repeated", "1"))
                    value_type = cell.attrib.get("{" + ns["office"] + "}value-type", "")
                    raw = cell.attrib.get("{" + ns["office"] + "}value")
                    if raw is None:
                        raw = "".join(p.text or "" for p in cell.findall(".//text:p", ns))
                    value: object = raw
                    if value_type in ("float", "currency", "percentage"):
                        try:
                            num = float(raw)
                            value = int(num) if num.is_integer() else num
                        except (TypeError, ValueError):
                            value = raw
                    elif value_type == "boolean":
                        value = raw == "true"
                    row.extend([value] * repeat_cols)
                else:
                    continue
            for _ in range(min(repeat_rows, 100000)):
                rows.append(list(row))
        result[name] = rows
    return result


def _odt_element_text(node: ET.Element, ns: dict[str, str]) -> str:
    """Восстанавливает обычные и повторные пробелы, табуляции и переносы ODT."""
    text_ns = ns["text"]
    pieces = [node.text or ""]
    for child in node:
        if child.tag == "{" + text_ns + "}s":
            count = int(child.attrib.get("{" + text_ns + "}c", "1"))
            pieces.append(" " * max(1, min(count, 10000)))
        elif child.tag == "{" + text_ns + "}tab":
            pieces.append("\t")
        elif child.tag == "{" + text_ns + "}line-break":
            pieces.append("\n")
        else:
            pieces.append(_odt_element_text(child, ns))
        pieces.append(child.tail or "")
    return "".join(pieces)


def read_odt_paragraphs(path: str | Path) -> list[str]:
    """Извлекает абзацы и заголовки из ODT без сторонних библиотек."""
    ns = {
        "text": "urn:oasis:names:tc:opendocument:xmlns:text:1.0",
        "office": "urn:oasis:names:tc:opendocument:xmlns:office:1.0",
    }
    with zipfile.ZipFile(path) as archive:
        if "content.xml" not in archive.namelist():
            raise ValueError("В ODT-архиве отсутствует content.xml")
        root = ET.fromstring(archive.read("content.xml"))
    body = root.find(".//office:body", ns)
    if body is None:
        raise ValueError("В ODT не найден текстовый документ")
    paragraphs = []
    for node in body.iter():
        if node.tag in ("{" + ns["text"] + "}p", "{" + ns["text"] + "}h"):
            value = _odt_element_text(node, ns).strip()
            if value:
                paragraphs.append(value)
    if not paragraphs:
        raise ValueError("В ODT не найдено текстовых абзацев")
    return paragraphs


def read_workbook(path: str | Path) -> dict[str, list[list[object]]]:
    p = Path(path)
    ext = p.suffix.lower()
    if ext == ".xlsx":
        return _xlsx_sheets(p)
    if ext == ".ods":
        return _ods_sheets(p)
    if ext in (".csv", ".tsv", ".txt"):
        text = p.read_text(encoding="utf-8-sig", errors="replace")
        if ext == ".tsv":
            delimiter = "\t"
        elif ext == ".csv":
            try:
                delimiter = csv.Sniffer().sniff(text[:8192], delimiters=",;\t").delimiter
            except csv.Error:
                delimiter = ";" if text.count(";") > text.count(",") else ","
        else:
            delimiter = "\t" if "\t" in text else None
        if delimiter:
            rows = [next(csv.reader([line], delimiter=delimiter)) for line in text.splitlines() if line.strip()]
        else:
            rows = [re.split(r"\s+", line.strip()) for line in text.splitlines() if line.strip()]
        converted = []
        for row in rows:
            values = []
            for item in row:
                item = item.strip()
                if not item:
                    values.append("")
                else:
                    try:
                        num = float(item.replace(",", "."))
                        values.append(int(num) if num.is_integer() else num)
                    except ValueError:
                        values.append(item)
            converted.append(values)
        return {"Лист1": converted}
    raise ValueError(f"Формат {ext or '(без расширения)'} не поддерживается. Поддерживаются TXT, CSV, TSV, XLSX и ODS.")


def first_sheet_rows(path: str | Path, sheet: str | None = None) -> list[list[object]]:
    sheets = read_workbook(path)
    if sheet:
        if sheet not in sheets:
            raise ValueError(f"Лист {sheet!r} не найден. Доступные листы: {', '.join(sheets)}")
        return sheets[sheet]
    if len(sheets) != 1:
        raise ValueError(f"В книге несколько листов: {', '.join(sheets)}. Укажите лист явно.")
    return next(iter(sheets.values()))
