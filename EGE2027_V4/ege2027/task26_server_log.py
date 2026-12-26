"""Решатель задания №26 ЕГЭ-2027: журнал запросов сервера и резервные копии."""
from __future__ import annotations
from collections import defaultdict
from pathlib import Path
import re
from typing import Iterable
from .model import Solution

_CUTOFF_SECONDS = 11 * 3600 + 59 * 60 + 59
_LINE_RE = re.compile(r"^(\d{2}):(\d{2}):(\d{2})\s+(\d+)\s+(\d+)$")


def time_to_seconds(time_str: str) -> int:
    """Преобразует HH:MM:SS в секунды от начала суток."""
    match = re.fullmatch(r"(\d{2}):(\d{2}):(\d{2})", time_str.strip())
    if match is None:
        raise ValueError(f"Некорректное время: {time_str!r}; ожидается HH:MM:SS")
    hours, minutes, seconds = map(int, match.groups())
    if hours > 23 or minutes > 59 or seconds > 59:
        raise ValueError(f"Время вне диапазона суток: {time_str!r}")
    return hours * 3600 + minutes * 60 + seconds


def parse_task26_line(line: str) -> tuple[str, int, int]:
    """Разбирает одну запись журнала: HH:MM:SS CLIENT_ID SIZE_KB."""
    match = _LINE_RE.fullmatch(line.strip())
    if match is None:
        raise ValueError(f"Некорректная запись журнала: {line!r}")
    time_str = ":".join(match.group(i) for i in (1, 2, 3))
    time_to_seconds(time_str)
    client_id, size_kb = int(match.group(4)), int(match.group(5))
    if not 0 < client_id < 1_000_000 or size_kb <= 0:
        raise ValueError("C должен быть в диапазоне 1..999999, S — натуральным числом")
    return time_str, client_id, size_kb


def _parse_journal(text: str) -> tuple[int, int, list[tuple[int, int, int, str]]]:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        raise ValueError("Пустой журнал")
    header = lines[0].split()
    if len(header) != 2 or not all(token.isdecimal() for token in header):
        raise ValueError("Первая строка должна содержать ровно два натуральных числа N и K")
    n, capacity = map(int, header)
    if not 0 < n < 1_000_000 or not 0 < capacity < 1_000_000:
        raise ValueError("Ожидаются ограничения 0 < N < 1 000 000 и 0 < K < 1 000 000")
    if len(lines) - 1 != n:
        raise ValueError(f"В заголовке указано {n} запросов, найдено {len(lines) - 1}")
    records: list[tuple[int, int, int, str]] = []
    previous_time = -1
    for line_number, line in enumerate(lines[1:], start=2):
        time_str, client_id, size_kb = parse_task26_line(line)
        seconds = time_to_seconds(time_str)
        if seconds < previous_time:
            raise ValueError(f"Журнал должен быть упорядочен по времени (строка {line_number})")
        if size_kb >= capacity:
            raise ValueError(f"Объём запроса в строке {line_number} должен быть меньше K")
        previous_time = seconds
        records.append((seconds, client_id, size_kb, time_str))
    return n, capacity, records


def _simulate(records: Iterable[tuple[int, int, int, str]], capacity: int) -> tuple[dict[int, int], list[tuple[int, int]]]:
    """Однопроходная симуляция запросов и резервных копий."""
    totals: dict[int, int] = defaultdict(int)
    backups: list[tuple[int, int]] = []
    used = 0
    for timestamp, client_id, size_kb, _ in records:
        totals[client_id] += size_kb
        if used + size_kb > capacity:
            backups.append((timestamp, used))
            used = 0
        used += size_kb
    return dict(totals), backups


def verify_task26_bruteforce(records: list[tuple[int, int, int, str]], capacity: int, expected_answer: str) -> bool:
    """Независимо пересчитывает малый журнал прямой пошаговой симуляцией."""
    client_totals: dict[int, int] = {}
    eligible_backup_sizes: list[int] = []
    memory_contents: list[int] = []
    for timestamp, client_id, size_kb, _ in records:
        client_totals[client_id] = client_totals.get(client_id, 0) + size_kb
        if sum(memory_contents) + size_kb > capacity:
            backup_size = sum(memory_contents)
            if timestamp <= _CUTOFF_SECONDS:
                eligible_backup_sizes.append(backup_size)
            memory_contents.clear()
        memory_contents.append(size_kb)
    best_client = max(client_totals, key=lambda client: (client_totals[client], client))
    eligible_backup_sizes.sort(reverse=True)
    return f"{best_client} {sum(eligible_backup_sizes[:2])}" == expected_answer


def solve_task26_text(text: str) -> Solution:
    """Решает задачу по содержимому журнала сервера."""
    n, capacity, records = _parse_journal(text)
    if not records:
        raise ValueError("Журнал должен содержать хотя бы один запрос")
    totals, backups = _simulate(records, capacity)
    best_client = max(totals, key=lambda client: (totals[client], client))
    eligible_count = 0
    largest_backup = second_backup = 0
    for timestamp, size in backups:
        if timestamp <= _CUTOFF_SECONDS:
            eligible_count += 1
            if size >= largest_backup:
                second_backup, largest_backup = largest_backup, size
            elif size > second_backup:
                second_backup = size
    eligible_top = [largest_backup, second_backup][:min(eligible_count, 2)]
    backup_sum = largest_backup + second_backup
    answer = f"{best_client} {backup_sum}"
    checks = [
        f"Количество записей совпадает с N={n}.",
        "Резервная копия создаётся до добавления запроса, который не помещается.",
        "Время копирования определяется временем запроса, вызвавшего переполнение.",
        "Временная граница 11:59:59 включительная.",
        "При равном трафике выбирается клиент с максимальным ID.",
    ]
    if n <= 100 and not verify_task26_bruteforce(records, capacity, answer):
        return Solution(26, "server_log", "client_and_backup_sizes", "error", None,
                        parameters={"records": n, "capacity_kb": capacity},
                        warnings=["Независимая пошаговая проверка не совпала с основным алгоритмом."],
                        checks=checks + ["Brute-force verifier: FAIL"], confidence=0)
    if n <= 100:
        checks.append("Независимая прямая симуляция для N ≤ 100: PASS.")
    code = '''from collections import defaultdict

with open("26.txt", encoding="utf-8-sig") as f:
    N, K = map(int, f.readline().split())
    clients = defaultdict(int)
    used = 0
    largest_backup = second_backup = 0
    cutoff = 11 * 3600 + 59 * 60 + 59
    for _ in range(N):
        clock, client, size = f.readline().split()
        client, size = int(client), int(size)
        hh, mm, ss = map(int, clock.split(":"))
        timestamp = hh * 3600 + mm * 60 + ss
        clients[client] += size
        if used + size > K:
            if timestamp <= cutoff:
                if used >= largest_backup:
                    second_backup, largest_backup = largest_backup, used
                elif used > second_backup:
                    second_backup = used
            used = 0
        used += size
    best_client = max(clients, key=lambda client: (clients[client], client))
    print(best_client, largest_backup + second_backup)'''
    return Solution(
        26, "server_log", "client_and_backup_sizes", "solved", answer,
        {"records": n, "capacity_kb": capacity, "client_totals": totals, "backups": backups,
         "backups_before_cutoff": eligible_top, "tie_break": "maximum_client_id"},
        [f"Обработано запросов: {n}.",
         f"Клиент с максимальным трафиком: {best_client} ({totals[best_client]} Кбайт).",
         f"Число резервных копий не позднее 11:59:59: {eligible_count}.",
         f"Сумма двух крупнейших подходящих копий: {backup_sum} Кбайт."],
        ["Суммарный трафик накапливается отдельно для каждого клиента.",
         "При переполнении копируется текущая заполненность, затем добавляется новый запрос.",
         "Для ответа достаточно хранить две наибольшие подходящие копии.",
         "Сложность: O(N + U) по времени в среднем и O(N + U) по памяти, где U — число клиентов."],
        code, checks, confidence=100,
        why_algorithm="Однопроходная симуляция журнала с агрегацией по клиентам и поддержанием двух крупнейших подходящих резервных копий.",
    )


def solve_task26(filepath: str | Path) -> Solution:
    """Загружает UTF-8 TXT-журнал и решает задание №26."""
    path = Path(filepath)
    result = solve_task26_text(path.read_text(encoding="utf-8-sig"))
    result.parameters["file"] = str(path)
    return result
