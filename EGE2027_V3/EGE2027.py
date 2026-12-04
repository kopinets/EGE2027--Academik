from __future__ import annotations

import argparse
import json
import sys
import unittest
from pathlib import Path

# На Windows стандартная кодировка консоли может быть cp1252/cp1251.
# Переводим I/O приложения в UTF-8 для русских сообщений и символов ЕГЭ.
for stream in (sys.stdin, sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            pass

from ege2027.catalog import render_catalog
from ege2027.engine import (
    detect_task,
    classify_task_ir,
    demo_task7,
    demo_task7_image_saving,
    demo_task7_transfer,
    demo_task11,
    demo_task14,
    demo_task14_zeros,
    demo_task14_search_x,
    render_solution,
    solve_text,
)

VERSION = "4.0.0-dev
FILE_TASKS = {9, 12, 22, 23, 24, 26, 27}

BANNER = f"""==============================================================
             EGE2027 ADVANCED V4 — УЧЕБНАЯ СИСТЕМА
                         {VERSION}
==============================================================
Полностью офлайн: Python, детерминированные правила и алгоритмы.
Нейросети, облачные API и сетевые запросы не используются.
Ответ сопровождается формулами, ходом решения и копируемым Python-кодом.
"""


def read_multiline(prompt: str = "Вставьте полное условие. Завершите строкой КОНЕЦ:") -> str:
    print(prompt)
    lines: list[str] = []
    while True:
        try:
            line = input()
        except EOFError:
            break
        if line.strip().upper() == "КОНЕЦ":
            break
        lines.append(line)
    return "\n".join(lines).strip()


def run_tests() -> int:
    suite = unittest.defaultTestLoader.discover(str(Path(__file__).parent / "tests"))
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() else 1


def run_smoke() -> int:
    """Небольшой детерминированный smoke-тест реального маршрута CLI."""
    sample = (
        "Задание №10. Сеть задана IP-адресом узла 95.106.135.150 и маской "
        "255.255.255.0. Найдите IP-адрес сети и сумму октетов."
    )
    result = solve_text(sample, 10)
    if result.status == "solved" and result.answer == 336:
        print("CLI smoke: OK (2027 №10, ответ 336)")
        return 0
    print(f"CLI smoke: FAIL (status={result.status}, answer={result.answer!r})")
    return 1


def _parse_task_number(raw: str) -> int | None:
    value = raw.strip().upper()
    if value in ("", "AUTO"):
        return None
    try:
        task = int(value)
    except ValueError:
        raise ValueError("Введите номер от 1 до 27 или AUTO")
    if not 1 <= task <= 27:
        raise ValueError("Номер задания должен быть от 1 до 27")
    return task


def _solve_interactively() -> None:
    try:
        task = _parse_task_number(input("Номер задания 1–27 или AUTO: "))
    except ValueError as exc:
        print(f"Ошибка: {exc}")
        return

    text = read_multiline()
    if not text:
        print("Пустое условие. Решение не запускалось.")
        return

    data_file = None
    sheet = None
    resolved_task = task if task is not None else detect_task(text)
    if resolved_task in FILE_TASKS:
        data_file = input("Путь к файлу с данными (ODS/XLSX/CSV/TSV/TXT для №9, №12, №22, №23, №24, №26, №27; ODT только для legacy2026 №10): ").strip().strip('"')
        if not data_file:
            data_file = None
        elif not Path(data_file).is_file():
            print(f"Файл не найден: {data_file}")
            return
        if data_file and Path(data_file).suffix.lower() in {".ods", ".xlsx"}:
            sheet = input("Имя листа (Enter — выбрать автоматически, если лист один): ").strip() or None

    result = solve_text(text, task, data_file=data_file, sheet=sheet)
    print(render_solution(result))


def interactive() -> int:
    demos = {
        "2": demo_task7,
        "3": demo_task7_image_saving,
        "4": demo_task7_transfer,
        "5": demo_task11,
        "6": demo_task14,
        "7": demo_task14_zeros,
        "8": demo_task14_search_x,
    }
    while True:
        print(BANNER)
        print("1. Ввести условие задачи вручную (номер или AUTO; файлы №9/10/22/24/26/27)")
        print("2. Демонстрация №7: объём аудиозаписи")
        print("3. Демонстрация №7: экономия трафика изображений")
        print("4. Демонстрация №7: время передачи изображения")
        print("5. Демонстрация №11: максимальная мощность алфавита")
        print("6. Демонстрация №14: неизвестная цифра в системе счисления")
        print("7. Демонстрация №14: подсчёт нулевых цифр")
        print("8. Демонстрация №14: поиск максимального параметра x")
        print("9. Выполнить все демонстрации №7, №11 и №14")
        print("10. Каталог заданий 1–27 и статус поддержки")
        print("11. Запустить автоматические тесты")
        print("0. Выход")
        choice = input("\nВыберите пункт: ").strip().lower()
        if choice == "0":
            return 0
        if choice == "1":
            _solve_interactively()
            input("\nНажмите Enter для возврата в меню...")
            continue
        if choice == "10":
            print(render_catalog())
            input("\nEnter — назад...")
            continue
        if choice == "11":
            run_tests()
            input("\nEnter — назад...")
            continue
        if choice == "9":
            for fn in (demo_task7, demo_task7_image_saving, demo_task7_transfer,
                       demo_task11, demo_task14, demo_task14_zeros, demo_task14_search_x):
                print(render_solution(fn()))
            input("\nНажмите Enter для возврата в меню...")
            continue
        if choice in demos:
            print(render_solution(demos[choice]()))
            input("\nНажмите Enter для возврата в меню...")
            continue
        print("Неизвестный пункт меню.")
        input("Enter...")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="EGE2027 Advanced V4 — полностью офлайн-решатель и учебная система"
    )
    parser.add_argument("--selftest", action="store_true", help="неинтерактивно запустить полный unittest-набор")
    parser.add_argument("--smoke", action="store_true", help="неинтерактивно проверить базовый CLI-сценарий")
    sub = parser.add_subparsers(dest="command")

    solve = sub.add_parser("solve", help="решить текстовое условие")
    solve.add_argument("--task", default="AUTO", help="номер 1–27 или AUTO")
    solve.add_argument("--exam", choices=("2027", "legacy2026", "auto"), default="2027", help="карта экзамена: утверждённая 2027 (по умолчанию) или legacy 2026")
    solve.add_argument("--text", help="условие одной строкой; без него текст читается из stdin")
    solve.add_argument("--data", help="файл входных данных для табличных/файловых задач")
    solve.add_argument("--sheet", help="имя листа ODS/XLSX")
    solve.add_argument("--show-parse", action="store_true", help="показать диагностический разбор условия до решения")

    sub.add_parser("catalog", help="каталог заданий 1–27")
    sub.add_parser("test", help="запустить автоматические тесты")

    args = parser.parse_args()
    if args.selftest:
        return run_tests()
    if args.smoke:
        return run_smoke()
    if args.command == "catalog":
        print(render_catalog())
        return 0
    if args.command == "test":
        return run_tests()
    if args.command == "solve":
        text = args.text if args.text is not None else sys.stdin.read()
        try:
            task = _parse_task_number(args.task)
        except ValueError as exc:
            parser.error(str(exc))
        if args.data and not Path(args.data).is_file():
            parser.error(f"Файл данных не найден: {args.data}")
        if args.show_parse:
            parse_ir = classify_task_ir(text, task_hint=task, exam=args.exam)
            print("=== PARSE VIEW (канонический TaskIR) ===")
            print(json.dumps(parse_ir.to_dict(), ensure_ascii=False, indent=2))
        result = solve_text(text, task, data_file=args.data, sheet=args.sheet, exam=args.exam)
        print(render_solution(result))
        return 0 if result.status == "solved" else 2
    return interactive()


if __name__ == "__main__":
    raise SystemExit(main())
