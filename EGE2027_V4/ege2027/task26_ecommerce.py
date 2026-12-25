"""Задача №26: интернет-магазин, комиссии, зарплата и трёхмесячное окно."""
from __future__ import annotations

from datetime import date
from decimal import Decimal
from io import StringIO
from pathlib import Path
import re
from typing import Iterable, TextIO

from .model import Solution

_SCALE = 100_000
_TIME_RE = re.compile(r"^(\d{2}):(\d{2}):(\d{2})$")


def _parse_header(line: str) -> tuple[int, int, int]:
    fields = line.split()
    if len(fields) != 3 or any(not item.isdecimal() for item in fields):
        raise ValueError("Первая строка должна содержать R N K.")
    rate, expected_rows, minimum_salary = map(int, fields)
    if not 1 <= rate <= 100:
        raise ValueError("R должен быть целым процентом в диапазоне 1..100.")
    if not 1 <= expected_rows <= 1_000_000:
        raise ValueError("N должен быть натуральным числом не больше 1 000 000.")
    if minimum_salary <= 0:
        raise ValueError("K — положительная минимальная зарплата.")
    return rate, expected_rows, minimum_salary


def _parse_transaction(line: str, line_number: int) -> tuple[int, int, int, int, int, int]:
    fields = line.split()
    if len(fields) != 6:
        raise ValueError(f"Строка {line_number}: ожидались T ID DATE TIME S C.")
    transaction_id, client_id = int(fields[0]), int(fields[1])
    date_fields = fields[2].split(".")
    if len(date_fields) != 3 or any(not part.isdecimal() for part in date_fields):
        raise ValueError(f"Строка {line_number}: дата должна иметь формат DD.MM.YYYY.")
    day, month, year = map(int, date_fields)
    if year != 2024:
        raise ValueError(f"Строка {line_number}: ожидается транзакция 2024 года.")
    transaction_date = date(year, month, day)
    time_match = _TIME_RE.fullmatch(fields[3])
    if time_match is None:
        raise ValueError(f"Строка {line_number}: время должно иметь формат HH:MM:SS.")
    hour, minute, second = map(int, time_match.groups())
    if hour > 23 or minute > 59 or second > 59:
        raise ValueError(f"Строка {line_number}: время вне диапазона суток.")
    amount, channel = int(fields[4]), int(fields[5])
    if transaction_id <= 0 or client_id <= 0 or amount <= 0:
        raise ValueError(f"Строка {line_number}: T, ID и S должны быть положительными.")
    if channel not in (0, 1):
        raise ValueError(f"Строка {line_number}: C должен быть 0 (карта) или 1 (QR).")
    seconds_from_epoch = transaction_date.toordinal() * 86400 + hour * 3600 + minute * 60 + second
    return transaction_id, client_id, month, amount, channel, seconds_from_epoch


def _solve_stream(lines: Iterable[str], source_file: str | None = None) -> Solution:
    iterator = iter(lines)
    try:
        first_line = next(iterator)
    except StopIteration:
        raise ValueError("Файл №26 пуст.")
    rate, expected_rows, minimum_salary = _parse_header(first_line)

    net_thousandths_by_month = [0] * 12
    gross_by_month = [0] * 12
    row_counts = [0] * 12
    card_counts = [0] * 12
    qr_counts = [0] * 12
    last_card_by_month: list[tuple[tuple[int, int, int], int, int, int] | None] = [None] * 12
    rows_seen = 0

    for line_number, raw_line in enumerate(iterator, start=2):
        if not raw_line.strip():
            continue
        transaction_id, client_id, month, amount, channel, timestamp = _parse_transaction(raw_line, line_number)
        rows_seen += 1
        factor = 984 if channel == 0 else 993
        net_thousandths_by_month[month - 1] += amount * factor
        gross_by_month[month - 1] += amount
        row_counts[month - 1] += 1
        if channel == 0:
            card_counts[month - 1] += 1
            candidate = ((timestamp, transaction_id, rows_seen), client_id, transaction_id, timestamp)
            current = last_card_by_month[month - 1]
            if current is None or candidate[0] > current[0]:
                last_card_by_month[month - 1] = candidate
        else:
            qr_counts[month - 1] += 1

    if rows_seen != expected_rows:
        raise ValueError(f"В заголовке N={expected_rows}, фактически найдено {rows_seen} транзакций.")

    salary_scaled = [
        max(minimum_salary * _SCALE, net_thousandths_by_month[index] * rate)
        for index in range(12)
    ]
    max_month_salary = max(salary_scaled)
    max_salary_months = [index + 1 for index, value in enumerate(salary_scaled) if value == max_month_salary]
    if len(max_salary_months) != 1:
        return Solution(
            26, "internet_shop", "monthly_salary_client_and_three_month_maximum", "ambiguous",
            parameters={
                "file": source_file,
                "rows": rows_seen,
                "R_percent": rate,
                "K_minimum_salary": minimum_salary,
                "max_salary_months": max_salary_months,
                "salary_scaled": salary_scaled,
            },
            warnings=["Максимальная месячная зарплата получилась одинаковой в нескольких месяцах; месяц нельзя выбрать однозначно."],
            missing=["Уточнение правила выбора месяца при равенстве максимальных зарплат"],
            confidence=80,
            why_algorithm="Точные целочисленные суммы после комиссий и зарплаты в масштабе 1/100000 руб.",
        )

    selected_month = max_salary_months[0]
    last_card = last_card_by_month[selected_month - 1]
    if last_card is None:
        return Solution(
            26, "internet_shop", "monthly_salary_client_and_three_month_maximum", "needs_input",
            parameters={
                "file": source_file,
                "max_salary_month": selected_month,
                "salary_scaled": salary_scaled,
            },
            warnings=[f"В месяце {selected_month} нет ни одной оплаты картой (C=0)."],
            missing=["Клиент, совершивший последнюю оплату картой в месяце максимальной зарплаты"],
            confidence=80,
        )

    three_month_sums = [
        salary_scaled[index] + salary_scaled[index + 1] + salary_scaled[index + 2]
        for index in range(10)
    ]
    max_three_month_scaled = max(three_month_sums)
    best_windows = [index + 1 for index, value in enumerate(three_month_sums) if value == max_three_month_scaled]
    floor_three_month_sum = max_three_month_scaled // _SCALE
    last_card_client_id = last_card[1]
    answer = f"{last_card_client_id} {floor_three_month_sum}"

    # The independent Decimal verifier is invoked by the public entry points.
    monthly_salary_strings = [
        f"{Decimal(value) / Decimal(_SCALE):.5f}" for value in salary_scaled
    ]
    month_rows = [
        {
            "month": index + 1,
            "transactions": row_counts[index],
            "gross_revenue": gross_by_month[index],
            "net_revenue": f"{Decimal(net_thousandths_by_month[index]) / Decimal(1000):.3f}",
            "salary": monthly_salary_strings[index],
            "card_transactions": card_counts[index],
            "qr_transactions": qr_counts[index],
        }
        for index in range(12)
    ]
    day = date.fromordinal(last_card[3] // 86400)
    seconds_in_day = last_card[3] % 86400
    hour, remainder = divmod(seconds_in_day, 3600)
    minute, second = divmod(remainder, 60)
    last_card_timestamp = f"{day:%Y-%m-%d} {hour:02d}:{minute:02d}:{second:02d}"

    return Solution(
        26,
        "internet_shop",
        "monthly_salary_client_and_three_month_maximum",
        "solved",
        answer,
        {
            "file": source_file,
            "R_percent": rate,
            "rows": rows_seen,
            "K_minimum_salary": minimum_salary,
            "max_salary_month": selected_month,
            "max_month_salary": monthly_salary_strings[selected_month - 1],
            "last_card_client_id": last_card_client_id,
            "last_card_transaction_id": last_card[2],
            "last_card_timestamp": last_card_timestamp,
            "salary_by_month": monthly_salary_strings,
            "monthly_breakdown": month_rows,
            "maximum_three_month_window_start": best_windows[0],
            "all_maximum_three_month_window_starts": best_windows,
            "maximum_three_month_salary": f"{Decimal(max_three_month_scaled) / Decimal(_SCALE):.5f}",
            "maximum_three_month_salary_floor": floor_three_month_sum,
        },
        [
            f"Проверено транзакций: {rows_seen}.",
            f"Максимальная зарплата получилась в месяце №{selected_month}.",
            f"Последняя оплата картой (C=0): клиент {last_card_client_id}, транзакция T={last_card[2]}, {last_card_timestamp}.",
            f"Максимальное окно из трёх соседних месяцев начинается с месяца №{best_windows[0]}.",
            f"Целая часть суммы зарплат за окно: {floor_three_month_sum}.",
        ],
        [
            "Чистая выручка месяца = сумма S×0.984 для C=0 плюс S×0.993 для C=1.",
            "Зарплата месяца = max(R% от чистой выручки, K).",
            "Последняя карта определяется по дате и времени; при совпадении времени используется больший T, затем более поздняя строка файла.",
            "Трёхмесячная сумма считается по всем 12 календарным месяцам 2024 года.",
        ],
        code="",
        checks=[
            "Чистые суммы и зарплаты вычисляются точно целочисленно в масштабе 1/100000 руб.",
            "Алгоритм основного расчёта: один проход по N транзакциям и просмотр 10 трёхмесячных окон.",
        ],
        confidence=98,
        why_algorithm="Потоковая агрегация по 12 месяцам за O(N), затем O(12) для зарплат и скользящего окна.",
    )


def solve_task26_ecommerce_text(text: str, source_file: str | None = None) -> Solution:
    from io import StringIO
    try:
        result = _solve_stream(StringIO(text), source_file)
    except (OSError, ValueError, StopIteration) as exc:
        return Solution(
            26, "internet_shop", "monthly_salary_client_and_three_month_maximum", "needs_input",
            warnings=[str(exc)],
            missing=["Проверьте R N K и шесть полей каждой строки T ID DATE TIME S C."],
            confidence=0,
        )
    if result.status == "solved":
        verified = verify_task26_ecommerce_bruteforce(text, str(result.answer))
        if not verified:
            return Solution(
                26, "internet_shop", "monthly_salary_client_and_three_month_maximum", "error",
                warnings=["Независимая проверка на Decimal не совпала с основным расчётом."],
                checks=["Decimal brute-force verifier: FAIL"],
                confidence=0,
            )
        result.checks.append("Независимая проверка Decimal для всех транзакций: PASS.")
        result.code_verified = True
    return result


def solve_task26_ecommerce_file(path: str | Path) -> Solution:
    file_path = Path(path)
    text = file_path.read_text(encoding="utf-8-sig")
    result = solve_task26_ecommerce_text(text, str(file_path))
    result.parameters["file_size_bytes"] = file_path.stat().st_size
    return result


def verify_task26_ecommerce_bruteforce(text: str, expected_answer: str) -> bool:
    """Независимо проверяет маленькие и реальные файлы через Decimal."""
    from decimal import Decimal
    lines = [line.split() for line in text.splitlines() if line.strip()]
    if not lines or len(lines[0]) != 3:
        return False
    rate, expected_rows, minimum = map(int, lines[0])
    rows = lines[1:]
    if len(rows) != expected_rows:
        return False
    net = [Decimal(0) for _ in range(12)]
    last_card: list[tuple[tuple[str, str, int], int] | None] = [None] * 12
    for position, row in enumerate(rows):
        if len(row) != 6:
            return False
        transaction_id, client_id, date_text, time_text, amount_text, channel_text = row
        try:
            day, month, year = map(int, date_text.split("."))
            if year != 2024 or not 1 <= month <= 12:
                return False
            date(year, month, day)
            if _TIME_RE.fullmatch(time_text) is None:
                return False
            hour, minute, second = map(int, time_text.split(":"))
            if hour > 23 or minute > 59 or second > 59:
                return False
            transaction, client, amount, channel = (
                int(transaction_id), int(client_id), int(amount_text), int(channel_text)
            )
        except (ValueError, TypeError):
            return False
        if amount <= 0 or channel not in (0, 1):
            return False
        net[month - 1] += Decimal(amount) * (Decimal("0.984") if channel == 0 else Decimal("0.993"))
        if channel == 0:
            key = (f"{year:04d}-{month:02d}-{day:02d}", time_text, transaction, position)
            if last_card[month - 1] is None or key > last_card[month - 1][0]:
                last_card[month - 1] = (key, client)
    salaries = [max(Decimal(minimum), Decimal(rate) * value / Decimal(100)) for value in net]
    max_salary = max(salaries)
    winning_months = [index for index, salary in enumerate(salaries) if salary == max_salary]
    if len(winning_months) != 1:
        return False
    selected_month = winning_months[0]
    if last_card[selected_month] is None:
        return False
    windows = [sum(salaries[i:i + 3], Decimal(0)) for i in range(10)]
    max_three = max(windows)
    client_id = last_card[selected_month][1]
    floor_value = int(max_three)
    return expected_answer == f"{client_id} {floor_value}"
