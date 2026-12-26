"""Deterministic subtype classification for EGE Informatics task 1."""
import re


def classify_task1_subtype(value):
    weighted = any(marker in value for marker in (
        "матрица расстояний", "матриц расстояний", "таблица расстояний",
        "таблиц расстояний", "запрошенные рёбра", "запрошенные ребра",
        "искомые рёбра", "искомые ребра", "топология",
    ))
    image = any(marker in value for marker in (
        "по рисунку", "на рисунке", "на изображении",
        "по изображению", "фотограф",
    ))
    if weighted or image:
        missing = ()
        if image and not weighted:
            missing = (
                "Нужны текстовые рёбра, матрица расстояний и два запрошенных ребра; "
                "пример: Рёбра: A-B, B-C; Матрица расстояний; Запрошенные рёбра: A-B; B-C",
            )
        return ("weighted_graph_mapping", {"input_mode": "structured_text"},
                ("graph_mapping", "weighted_distance_table", "structured_matrix"),
                92 if weighted else 55, missing)

    graph_sections = (
        ("граф 1" in value and "граф 2" in value)
        or ("схема a" in value and "схема b" in value)
        or ("схема 1" in value and "схема 2" in value)
    )
    csv_columns = (
        ("graph" in value or "граф" in value)
        and ("from" in value or "source" in value or "откуда" in value)
        and ("to" in value or "target" in value or "куда" in value)
    )
    edge_data = bool(re.search(
        r"(?m)^\s*[^\s,;|]+\s*(?:-|,|;|\t|\|)\s*[^\s,;|]+\s*$",
        value,
    ))
    if graph_sections or csv_columns or edge_data:
        return ("graph_edge_list_isomorphism",
                {"input_mode": "csv" if csv_columns else "text"},
                ("graph_mapping", "edge_list_extraction"), 78, ())
    if any(token in value for token in ("граф", "схем", "расстояни")):
        return ("weighted_graph_mapping", {},
                ("graph_mapping", "weighted_distance_table"), 55,
                ("Текстовый список рёбер с весами и таблица расстояний; пример: A,B,12; B,C,7",))
    return (None, {}, (), 0, ())
