"""Three-table retail revenue solver for the confectionery variant of task 3."""
from __future__ import annotations

from datetime import date, datetime
from fractions import Fraction
from typing import Any

from .model import Solution
from .task3_relational import Relation


def _normal(value: Any) -> str:
    return "".join(ch for ch in str(value or "").casefold().replace("ё", "е")
                   if ch.isalnum())


def _column(relation: Relation, predicate) -> str | None:
    matches = [name for name in relation.columns if predicate(_normal(name))]
    return matches[0] if len(matches) == 1 else None


def _needs_input(message: str, missing: list[str] | None = None) -> Solution:
    return Solution(
        3, "relational_database", "retail_three_table_join", "needs_input",
        warnings=[message],
        missing=missing or ["Однозначные таблицы, ключи JOIN и условия фильтрации"],
        confidence=30,
    )


def _as_date(value: Any) -> date:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    raw = str(value).strip()
    for pattern in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, pattern).date()
        except ValueError:
            pass
    try:
        return datetime.fromisoformat(raw).date()
    except ValueError as exc:
        raise ValueError(f"Некорректная дата в таблице движения товаров: {value!r}") from exc


def _number(value: Any) -> Fraction:
    if isinstance(value, bool) or value is None or value == "":
        raise ValueError(f"Ожидалось числовое значение, получено {value!r}")
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int):
        return Fraction(value)
    return Fraction(str(value).strip().replace(" ", "").replace(",", "."))


def _is_target_product(name: Any) -> bool:
    normalized = _normal(name)
    return (
        ("заяц" in normalized and "шоколад" in normalized)
        or ("печень" in normalized and "овсян" in normalized)
    )


def solve_confectionery_variant(tables: dict[str, Relation]) -> Solution:
    """Auto-detects movement/product/store schemas, joins their primary keys and filters sales."""
    movement_candidates = []
    product_candidates = []
    store_candidates = []

    for relation in tables.values():
        date_col = _column(relation, lambda h: h == "дата")
        store_id_col = _column(relation, lambda h: h == "idмагазина")
        article_col = _column(relation, lambda h: h == "артикул")
        quantity_col = _column(relation, lambda h: h.startswith("количествоупаковок"))
        operation_col = _column(relation, lambda h: h == "типоперации")
        if all((date_col, store_id_col, article_col, quantity_col, operation_col)):
            movement_candidates.append(
                (relation, date_col, store_id_col, article_col, quantity_col, operation_col)
            )

        product_article = _column(relation, lambda h: h == "артикул")
        product_name = _column(relation, lambda h: h == "наименованиетовара")
        price_col = _column(relation, lambda h: h.startswith("ценазаупаковку"))
        if all((product_article, product_name, price_col)):
            product_candidates.append((relation, product_article, product_name, price_col))

        store_id = _column(relation, lambda h: h == "idмагазина")
        district_col = _column(relation, lambda h: h == "район")
        if store_id and district_col:
            store_candidates.append((relation, store_id, district_col))

    if not (len(movement_candidates) == len(product_candidates) == len(store_candidates) == 1):
        return _needs_input(
            "Не удалось однозначно определить таблицы движения товаров, товаров и магазинов.",
            [
                "Движение: дата, ID магазина, артикул, количество упаковок, тип операции",
                "Товар: артикул, наименование товара, цена за упаковку",
                "Магазин: ID магазина, район",
            ],
        )

    movement, date_col, movement_store_id, movement_article, quantity_col, operation_col = movement_candidates[0]
    products, product_article, product_name, price_col = product_candidates[0]
    stores, store_id, district_col = store_candidates[0]

    if len({id(movement), id(products), id(stores)}) != 3:
        return _needs_input("Для трёхтабличного JOIN нужны три различные таблицы.")
    if _normal(movement_store_id) != _normal(store_id):
        return _needs_input("Ключ ID магазина в таблицах движения и магазина не совпадает.")
    if _normal(movement_article) != _normal(product_article):
        return _needs_input("Ключ артикула в таблицах движения и товара не совпадает.")

    products_by_article: dict[Any, dict[str, Any]] = {}
    for row in products.rows:
        key = row[product_article]
        if key in products_by_article:
            return _needs_input(f"Ключ товара {key!r} не уникален.")
        products_by_article[key] = row

    stores_by_id: dict[Any, dict[str, Any]] = {}
    for row in stores.rows:
        key = row[store_id]
        if key in stores_by_id:
            return _needs_input(f"Ключ магазина {key!r} не уникален.")
        stores_by_id[key] = row

    start_date, end_date = date(2023, 8, 9), date(2023, 8, 15)
    total = Fraction(0)
    matched_records: list[tuple[Fraction, Fraction]] = []
    matched_articles: set[Any] = set()
    matched_stores: set[Any] = set()
    filtered_sales = 0
    joined_sales = 0

    for sale in movement.rows:
        if str(sale[operation_col]).strip().casefold() != "продажа":
            continue
        sale_date = _as_date(sale[date_col])
        if not start_date <= sale_date <= end_date:
            continue
        filtered_sales += 1
        store_row = stores_by_id.get(sale[movement_store_id])
        product_row = products_by_article.get(sale[movement_article])
        if store_row is None or product_row is None:
            continue
        joined_sales += 1
        if _normal(store_row[district_col]) != "прибрежный":
            continue
        if not _is_target_product(product_row[product_name]):
            continue
        quantity = _number(sale[quantity_col])
        unit_price = _number(product_row[price_col])
        total += quantity * unit_price
        matched_records.append((quantity, unit_price))
        matched_articles.add(sale[movement_article])
        matched_stores.add(sale[movement_store_id])

    if not matched_records:
        return _needs_input(
            "После JOIN и фильтров не найдено ни одной продажи целевых товаров.",
            ["Проверьте даты, тип операции, названия товаров и район магазинов."],
        )

    # Independent verifier: a direct three-way scan without production indexes.
    independent_total = Fraction(0)
    independent_count = 0
    for sale in movement.rows:
        if str(sale[operation_col]).strip().casefold() != "продажа":
            continue
        sale_date = _as_date(sale[date_col])
        if not start_date <= sale_date <= end_date:
            continue
        for product in products.rows:
            if sale[movement_article] != product[product_article]:
                continue
            if not _is_target_product(product[product_name]):
                continue
            for store in stores.rows:
                if sale[movement_store_id] != store[store_id]:
                    continue
                if _normal(store[district_col]) != "прибрежный":
                    continue
                independent_total += _number(sale[quantity_col]) * _number(product[price_col])
                independent_count += 1

    answer = str(total.numerator) if total.denominator == 1 else str(total)
    independent_answer = (
        str(independent_total.numerator)
        if independent_total.denominator == 1 else str(independent_total)
    )
    if independent_total != total or independent_count != len(matched_records):
        return Solution(
            3, "relational_database", "retail_three_table_join", "error",
            warnings=[
                f"Независимый тройной перебор дал {independent_answer} "
                f"({independent_count} строк), production JOIN дал {answer} "
                f"({len(matched_records)} строк)."
            ],
            confidence=0,
        )

    code = (
        "from fractions import Fraction\n"
        f"matched = {matched_records!r}\n"
        "total = sum((quantity * price for quantity, price in matched), Fraction(0))\n"
        "print(total.numerator if total.denominator == 1 else total)"
    )
    # Imported lazily to keep this module independent of the pipeline at import time.
    from .core import verify_code
    code_ok, code_detail = verify_code(code, answer)

    result = Solution(
        3,
        "relational_database",
        "retail_three_table_join",
        "solved" if code_ok else "error",
        answer,
        parameters={
            "tables": [movement.name, products.name, stores.name],
            "joins": [
                f"{movement.name}.{movement_store_id} = {stores.name}.{store_id}",
                f"{movement.name}.{movement_article} = {products.name}.{product_article}",
            ],
            "filters": {
                "operation": "Продажа",
                "date_from": start_date.isoformat(),
                "date_to": end_date.isoformat(),
                "district": "Прибрежный",
                "products": ["шоколадный заяц", "овсяное печенье"],
            },
            "filtered_sales": filtered_sales,
            "joined_sales": joined_sales,
            "matched_rows": len(matched_records),
            "matched_articles": sorted(matched_articles, key=str),
            "matched_stores": sorted(matched_stores, key=str),
            "independent_answer": independent_answer,
            "independent_rows": independent_count,
        },
        steps=[
            f"Автоматически определены три таблицы: {movement.name}, {products.name}, {stores.name}.",
            f"JOIN по магазину: {movement.name}.{movement_store_id} = {stores.name}.{store_id}.",
            f"JOIN по артикулу: {movement.name}.{movement_article} = {products.name}.{product_article}.",
            "Отобраны операции «Продажа» с 09.08.2023 по 15.08.2023 включительно.",
            "Оставлены магазины Прибрежного района и шоколадные зайцы / овсяное печенье.",
            f"Сумма количества упаковок × цены упаковки: {answer} руб.",
        ],
        formulas=[
            "SUM(Количество упаковок × Цена за упаковку)",
            "Продажа AND 09.08.2023 ≤ Дата ≤ 15.08.2023",
            "Район = Прибрежный AND (шоколадный заяц OR овсяное печенье)",
        ],
        code=code,
        checks=[
            f"Независимый тройной перебор: {independent_answer} по {independent_count} строкам.",
            f"Codegen-exec: {code_detail}",
        ],
        warnings=[] if code_ok else ["Сгенерированный код не воспроизвёл итоговую сумму."],
        confidence=96 if code_ok else 0,
        why_algorithm="Индексированный трёхтабличный JOIN за O(N + P + S) и независимая прямая проверка.",
        code_verified=code_ok,
    )
    return result
