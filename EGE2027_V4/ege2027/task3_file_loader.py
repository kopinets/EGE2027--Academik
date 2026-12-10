"""Convert a workbook with two or more sheets into named relations."""
from .task3_relational import relation_from_rows


def relations_from_workbook(sheets):
    if len(sheets) < 2:
        raise ValueError("Книга должна содержать не менее двух листов; ровно два листа нужны для бинарного JOIN")
    tables = {}
    for name, rows in sheets.items():
        key = str(name).strip().casefold()
        if not key or key in tables:
            raise ValueError("Имена листов должны быть непустыми и уникальными")
        if len(rows) < 2:
            raise ValueError(f"Лист {name!r}: нужны заголовки и хотя бы одна строка данных")
        headers = [str(value).strip() if value is not None else "" for value in rows[0]]
        values = []
        for number, row in enumerate(rows[1:], 2):
            if len(row) != len(headers):
                raise ValueError(f"Лист {name!r}, строка {number}: число ячеек не совпадает с заголовками")
            if all(value is None or value == "" for value in row):
                continue
            values.append(row)
        if not values:
            raise ValueError(f"Лист {name!r}: нет непустых строк данных")
        tables[key] = relation_from_rows(str(name).strip(), headers, values)
    return tables
