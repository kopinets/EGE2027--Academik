from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
import os
import sys
import runpy
import time
from threading import Lock
from pathlib import Path

# На Windows стандартная кодировка консоли может быть cp1252/cp1251.
# Переводим I/O приложения в UTF-8 для русских сообщений и символов ЕГЭ.
for stream in (sys.stdin, sys.stdout, sys.stderr):
    if hasattr(stream, "reconfigure"):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (OSError, ValueError):
            pass

try:
    from ege2027.catalog import render_catalog
    from ege2027 import ui
    from ege2027.model import Solution
    from ege2027.session_history import HistoryEntry, SessionHistory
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
        run_tui,
    )
except Exception as exc:
    print("ОШИБКА ЗАГРУЗКИ: не удалось импортировать модули EGE2027.", file=sys.stderr)
    print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
    print("Запустите RUN_TESTS.bat; полный диагностический вывод будет записан в T3.log.", file=sys.stderr)
    raise SystemExit(1) from exc

VERSION = "4.0.0-dev"
FILE_TASKS = {3, 9, 10, 12, 17, 18, 22, 23, 24, 26, 27}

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


def run_tests(options: argparse.Namespace | None = None) -> int:
    runner = Path(__file__).parent / "tools" / "test_runner.py"
    if not runner.is_file():
        print(f"Test runner not found: {runner}", file=sys.stderr)
        return 2
    namespace = runpy.run_path(str(runner))
    if not _rich_enabled(options):
        # Redirected, CI, --plain and NO_COLOR keep the legacy byte stream.
        return int(namespace["run_all"]())

    lock = Lock()
    state = {
        "counts": {"FAIL": 0, "ERROR": 0, "TIMEOUT": 0, "PASS": 0},
        "completed": 0,
        "total": 0,
    }

    def progress_event(event: dict) -> None:
        with lock:
            event_type = event.get("event")
            if event_type == "init":
                print(ui.render_header(
                    version=VERSION, exam_map="2027", plain=False,
                    ascii_mode=bool(options.ascii), theme=options.theme,
                ))
            if event_type == "complete":
                state["counts"] = {
                    "PASS": max(0, int(event.get("completed", 0))
                                - sum(int(event.get("counts", {}).get(key, 0))
                                      for key in ("FAIL", "ERROR", "TIMEOUT"))),
                    **{key: int(event.get("counts", {}).get(key, 0))
                       for key in ("FAIL", "ERROR", "TIMEOUT")},
                }
                state["completed"] = int(event.get("completed", 0))
                state["total"] = int(event.get("total", 0))
            elif event_type == "summary":
                print("\r\x1b[2K", end="", flush=True)
                print()
                sparkline = ui.render_runtime_sparkline(
                    event.get("durations", []), ascii_mode=bool(options.ascii)
                )
                if sparkline:
                    print(sparkline)
                return
            else:
                state["total"] = int(event.get("total", state["total"] or 0))

            view = {
                "event": event_type,
                "name": event.get("name", ""),
                "completed": state["completed"],
                "total": state["total"],
                "counts": state["counts"],
            }
            line = ui.render_selftest_progress(
                view, width=ui.current_width(), ascii_mode=bool(options.ascii),
                theme=options.theme, force_color=True,
            )
            print("\r\x1b[2K" + line, end="", flush=True)

    exit_code = int(namespace["run_all"](progress_callback=progress_event))
    print(ui.render_footer(
        f"Selftest completed · exit code {exit_code}",
        width=ui.current_width(), ascii_mode=bool(options.ascii),
        color=True, theme=options.theme,
    ))
    return exit_code


def run_smoke() -> int:
    """Небольшой детерминированный smoke-тест реального маршрута CLI."""
    sample = (
        "Задание №13. Сеть задана IP-адресом узла 95.106.135.150 и маской "
        "255.255.255.0. Найдите IP-адрес сети и сумму октетов."
    )
    result = solve_text(sample, 13, exam="approved2027")
    if result.status == "solved" and result.answer == 336:
        print("CLI smoke: OK (approved2027 №13, ответ 336)")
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


def _rich_enabled(options: argparse.Namespace | None) -> bool:
    if options is None:
        return False
    return ui.should_render_rich(
        stream=sys.stdout, color_mode=options.color, plain=options.plain
    )


def _remember_solution(
    history: SessionHistory | None,
    result,
    options: argparse.Namespace | None,
    elapsed_seconds: float | None,
    recognized_text: str | None,
) -> int | None:
    """Store the complete result in the current session without touching disk."""
    if history is None:
        return None

    snapshot = asdict(result)
    # Normalize enum-like and other display-only values into JSON-compatible data.
    snapshot = json.loads(json.dumps(
        snapshot, ensure_ascii=False, default=str, allow_nan=False,
    ))
    parameters = getattr(result, "parameters", {}) or {}
    provenance = getattr(result, "provenance", {}) or {}
    task_number = getattr(result, "task", None)
    if task_number is None:
        task_number = parameters.get("task_number", 0)
    exam = str(
        parameters.get("exam")
        or getattr(options, "exam", None)
        or "approved2027"
    )
    subtype = (
        parameters.get("subtype")
        or provenance.get("subtype")
        or getattr(result, "operation", None)
        or getattr(result, "family", "unknown")
    )
    entry = HistoryEntry(
        index=0,
        task_number=int(task_number),
        exam=exam,
        subtype=str(subtype) if subtype is not None else None,
        status=str(result.status),
        answer="" if result.answer is None else str(result.answer),
        elapsed_seconds=max(0.0, float(elapsed_seconds or 0.0)),
        recognized_text=recognized_text,
        solution_snapshot=snapshot,
        timestamp=datetime.now(timezone.utc).isoformat(timespec="seconds"),
    )
    return history.add(entry)


def _print_solution(
    result, options: argparse.Namespace | None,
    recognized_text: str | None = None, *,
    elapsed_seconds: float | None = None, interactive: bool = False,
    history: SessionHistory | None = None,
) -> None:
    if interactive:
        _remember_solution(history, result, options, elapsed_seconds, recognized_text)
    if _rich_enabled(options):
        def renderer(width: int) -> str:
            return ui.render_solution_card(
                result, plain=False, recognized_text=recognized_text,
                ascii_mode=options.ascii, theme=options.theme, width=width,
                force_color=True, stream=sys.stdout, elapsed_seconds=elapsed_seconds,
                interactive=interactive,
            )

        if interactive:
            ui.show_screen(
                renderer,
                "\nНажмите Enter для возврата в меню...",
                stream=sys.stdout,
                color_mode=options.color,
                plain=options.plain,
                width=options.width,
            )
            return

        rendered = renderer(ui.terminal_width(options.width, stream=sys.stdout))
        if ui.write_rich_screen(
            rendered, stream=sys.stdout,
            color_mode=options.color, plain=options.plain,
        ):
            return
    # Plain/redirected output and safe fallback preserve the legacy contract.
    print(render_solution(result))

def _print_catalog(
    options: argparse.Namespace | None,
    exam: str = "2027",
    *,
    interactive: bool = False,
) -> None:
    if _rich_enabled(options):
        def renderer(width: int) -> str:
            return ui.render_catalog(
                exam, plain=False, ascii_mode=options.ascii, theme=options.theme,
                width=width, force_color=True, interactive=interactive,
            )

        if interactive:
            ui.show_screen(
                renderer,
                "\nEnter — назад...",
                stream=sys.stdout,
                color_mode=options.color,
                plain=options.plain,
                width=options.width,
            )
            return

        rendered = renderer(ui.terminal_width(options.width, stream=sys.stdout))
        if ui.write_rich_screen(
            rendered, stream=sys.stdout,
            color_mode=options.color, plain=options.plain,
        ):
            return
    print(render_catalog(exam))

def _solve_interactively(
    options: argparse.Namespace | None = None,
    history: SessionHistory | None = None,
) -> None:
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

    task12_ir = classify_task_ir(text, task_hint=resolved_task) if resolved_task == 12 else None
    if resolved_task == 12 and task12_ir is not None:
        mixed_subtype = any("Какой подтип: МТ или редактор?" in item for item in task12_ir.missing)
        if mixed_subtype:
            result = solve_text(text, task, data_file=None, sheet=None)
            _print_solution(
                result, options, recognized_text=text,
                elapsed_seconds=0.0, interactive=True, history=history,
            )
            return
        if task12_ir.subtype == "turing_machine":
            choice = input("Открыть TUI-редактор таблицы переходов? [Y/n]: ").strip().lower()
            if choice in {"", "y", "yes", "д", "да"}:
                from ege2027.tui_editor import run_tui_turing
                tui_started = time.perf_counter()
                tui_result = run_tui_turing()
                if tui_result is not None:
                    _print_solution(
                        tui_result, options, recognized_text=text,
                        elapsed_seconds=time.perf_counter() - tui_started,
                        interactive=True, history=history,
                    )
                else:
                    print("TUI №12 завершён без решения. Проверьте поддержку curses и повторите.")
                return

    if resolved_task in FILE_TASKS:
        data_file = input("Путь к файлу с данными (ODS/XLSX/CSV/TSV/TXT для №9, №12, №22, №23, №24, №26, №27; ODT только для legacy2026 №10): ").strip().strip('"')
        if not data_file:
            data_file = None
        elif not Path(data_file).is_file():
            print(f"Файл не найден: {data_file}")
            return
        if data_file and Path(data_file).suffix.lower() in {".ods", ".xlsx"}:
            sheet = input("Имя листа (Enter — выбрать автоматически, если лист один): ").strip() or None

    started = time.perf_counter()
    result = solve_text(text, task, data_file=data_file, sheet=sheet)
    elapsed = time.perf_counter() - started

    if (
        resolved_task == 1
        and str(result.status).lower() == "needs_input"
        and any(marker in text.casefold() for marker in ("граф", "матриц", "дорог", "вершин"))
    ):
        choice = input("Открыть TUI-редактор матрицы? [Y/n]: ").strip().lower()
        if choice in {"", "y", "yes", "д", "да"}:
            size_raw = input("Размер матрицы (2-12, Enter=7): ").strip()
            try:
                matrix_size = int(size_raw) if size_raw else 7
            except ValueError:
                matrix_size = 7
            if not 2 <= matrix_size <= 12:
                matrix_size = 7
            from ege2027.tui_editor import (
                create_state, detect_task1_mode, load_task1_fixture_state,
            )
            detected_mode = detect_task1_mode(text)
            if matrix_size == 7 and detected_mode != "weighted":
                initial_state = load_task1_fixture_state()
            else:
                initial_state = create_state(matrix_size)
            initial_state.question = text.strip()
            initial_state.mode = detected_mode or initial_state.mode
            initial_state.diagnostic_mode = initial_state.mode == "matching"
            tui_results = []
            tui_started = time.perf_counter()
            tui_code = run_tui(
                1, matrix_size, initial_state=initial_state,
                result_sink=tui_results, size_explicit=True,
            )
            if tui_results:
                _print_solution(
                    tui_results[-1], options, recognized_text=text,
                    elapsed_seconds=time.perf_counter() - tui_started,
                    interactive=True, history=history,
                )
            elif tui_code != 0:
                print("TUI-редактор не запустился. Проверьте поддержку curses и повторите через команду tui --task 1.")
            return

    _print_solution(
        result, options, recognized_text=text,
        elapsed_seconds=elapsed, interactive=True, history=history,
    )


def _read_menu_choice(
    options: argparse.Namespace | None,
    rich: bool,
    initial_width: int | None,
    *,
    allow_resize_redraw: bool = True,
) -> tuple[str, int | None]:
    prompt = "\nВыберите пункт: "
    if not (rich and os.name == "nt" and sys.stdin.isatty()):
        return input(prompt).strip().lower(), initial_width

    import msvcrt

    buffer = ""
    active_width = initial_width
    sys.stdout.write(prompt)
    sys.stdout.flush()
    first_resize_check_at = time.monotonic() + 0.20
    while True:
        if not msvcrt.kbhit():
            time.sleep(0.05)
            now = time.monotonic()
            if now < first_resize_check_at:
                continue
            current_width = ui.terminal_width(options.width, stream=sys.stdout)
            if ui.menu_width_changed(active_width, current_width):
                if allow_resize_redraw:
                    return "REDRAW", current_width
                active_width = current_width
            continue
        character = msvcrt.getwch()
        if character in ("\x00", "\xe0"):
            msvcrt.getwch()
            continue
        if character in ("\r", "\n"):
            sys.stdout.write("\n")
            sys.stdout.flush()
            return buffer.strip().lower(), active_width
        if character == "\x03":
            raise KeyboardInterrupt
        if character == "\b":
            if buffer:
                buffer = buffer[:-1]
                sys.stdout.write("\b \b")
                sys.stdout.flush()
            continue
        if character.isprintable():
            buffer += character
            sys.stdout.write(character)
            sys.stdout.flush()


def _show_history(
    history: SessionHistory,
    options: argparse.Namespace | None,
) -> None:
    """Browse the last twenty session results and reopen a selected solution."""
    color_mode = getattr(options, "color", "auto")
    plain = bool(getattr(options, "plain", False))
    ascii_mode = bool(getattr(options, "ascii", False))
    theme = getattr(options, "theme", "dark")
    width = getattr(options, "width", None)

    while True:
        rows = history.list_brief()
        if not rows:
            rows = ["История пока пуста."]
        rows.append("Номер записи открывает полную карточку решения.")

        action, value = ui.show_screen(
            lambda screen_width: ui.build_frame(
                rows, "ИСТОРИЯ РЕШЕНИЙ · последние 20", screen_width,
                ascii_mode=ascii_mode,
            ),
            "\nНомер записи (Enter/0 — назад): ",
            stream=sys.stdout,
            color_mode=color_mode,
            plain=plain,
            width=width,
        )
        if action != "KEY" or not value:
            return
        if value.strip() == "0":
            return
        try:
            entry_index = int(value.strip())
        except ValueError:
            continue
        entry = history.get(entry_index)
        if entry is None:
            continue

        try:
            solution = Solution(**entry.solution_snapshot)
        except (TypeError, ValueError):
            continue

        ui.show_screen(
            lambda screen_width: ui.render_solution_card(
                solution,
                plain=False,
                recognized_text=entry.recognized_text,
                ascii_mode=ascii_mode,
                theme=theme,
                width=screen_width,
                force_color=True,
                stream=sys.stdout,
                elapsed_seconds=entry.elapsed_seconds,
                interactive=True,
            ),
            "\nEnter — назад к истории...",
            stream=sys.stdout,
            color_mode=color_mode,
            plain=plain,
            width=width,
        )


def interactive(
    options: argparse.Namespace | None = None,
    *,
    history: SessionHistory | None = None,
) -> int:
    demos = {
        "2": demo_task7, "3": demo_task7_image_saving, "4": demo_task7_transfer,
        "5": demo_task11, "6": demo_task14, "7": demo_task14_zeros, "8": demo_task14_search_x,
    }
    session_history = history if history is not None else SessionHistory()
    rich_requested = _rich_enabled(options)
    if rich_requested:
        # Set VT before the first menu clear or rich screen write.
        ui.enable_vt_mode(sys.stdout)

    while True:
        menu_printed = False
        active_width: int | None = None
        rich_input = rich_requested
        redraw_requested = True
        while True:
            menu_width = (
                ui.terminal_width(options.width, stream=sys.stdout)
                if rich_requested else None
            )
            width_changed = (
                rich_requested and active_width is not None
                and ui.menu_width_changed(active_width, menu_width)
            )
            if redraw_requested or not menu_printed or width_changed:
                if rich_requested:
                    rendered_menu = ui.render_menu(
                        ascii_mode=options.ascii, theme=options.theme,
                        width=menu_width, force_color=True,
                    )
                    if ui.write_rich_screen(
                        rendered_menu, stream=sys.stdout,
                        color_mode=options.color, plain=options.plain,
                    ):
                        rich_input = True
                        menu_printed = True
                    elif not menu_printed:
                        # Safe one-time fallback: no framed/ANSI output is appended.
                        print(BANNER)
                        print(ui._legacy_menu())
                        menu_printed = True
                        rich_input = False
                    else:
                        # Keep the last visible menu; never append a second frame.
                        rich_input = False
                else:
                    print(BANNER)
                    print(ui._legacy_menu())
                    menu_printed = True
                    rich_input = False
                active_width = menu_width
            redraw_requested = False

            choice, detected_width = _read_menu_choice(
                options, rich_input, active_width,
                allow_resize_redraw=rich_input,
            )
            if rich_requested and choice == "REDRAW":
                redraw_requested = True
                continue
            if not choice and rich_requested:
                # Enter requests a fresh screen only when the clear succeeds.
                redraw_requested = True
                continue
            if (
                rich_requested and detected_width is not None
                and active_width is not None and detected_width != active_width
            ):
                redraw_requested = True
                continue
            break

        if choice == "0":
            return 0
        if choice == "1":
            _solve_interactively(options, history=session_history)
            if not rich_requested:
                input("\nНажмите Enter для возврата в меню...")
            continue
        if choice == "10":
            _print_catalog(options, interactive=True)
            if not rich_requested:
                input("\nEnter — назад...")
            continue
        if choice == "11":
            run_tests(options)
            input("\nEnter — назад...")
            continue
        if choice == "9":
            for fn in (
                demo_task7, demo_task7_image_saving, demo_task7_transfer,
                demo_task11, demo_task14, demo_task14_zeros, demo_task14_search_x,
            ):
                started = time.perf_counter()
                result = fn()
                elapsed = time.perf_counter() - started
                _print_solution(
                    result, options, elapsed_seconds=elapsed, interactive=True,
                    history=session_history,
                )
            if not rich_requested:
                input("\nНажмите Enter для возврата в меню...")
            continue
        if choice in demos:
            started = time.perf_counter()
            result = demos[choice]()
            elapsed = time.perf_counter() - started
            _print_solution(
                result, options, elapsed_seconds=elapsed, interactive=True,
                history=session_history,
            )
            if not rich_requested:
                input("\nНажмите Enter для возврата в меню...")
            continue
        if choice == "12":
            _show_history(session_history, options)
            continue
        print("Неизвестный пункт меню.")
        input("Enter...")

def main() -> int:
    parser = argparse.ArgumentParser(
        description="EGE2027 Advanced V4 — полностью офлайн-решатель и учебная система"
    )
    parser.add_argument("--selftest", action="store_true", help="неинтерактивно запустить полный unittest-набор")
    parser.add_argument("--smoke", action="store_true", help="неинтерактивно проверить базовый CLI-сценарий")
    parser.add_argument("--color", choices=("auto", "always", "never"), default="auto")
    parser.add_argument("--plain", action="store_true", help="всегда использовать legacy/plain вывод")
    parser.add_argument("--ascii", action="store_true", help="ASCII-рамки и confidence bar")
    parser.add_argument("--theme", choices=("dark", "light", "mono"), default="dark")
    parser.add_argument("--width", type=int, help="ширина терминала (минимум 40)")
    parser.add_argument("--history-export", metavar="PATH", help="экспорт истории текущего интерактивного сеанса в JSONL")
    sub = parser.add_subparsers(dest="command")

    solve = sub.add_parser("solve", help="решить текстовое условие")
    solve.add_argument("--task", default="AUTO", help="номер 1–27 или AUTO")
    solve.add_argument("--exam", choices=("2027", "approved2027", "legacy2026", "perspective", "auto"), default="2027", help="карта: approved2027 (по умолчанию), legacy2026 или perspective")
    solve.add_argument("--text", help="условие одной строкой; без него текст читается из stdin")
    solve.add_argument("--data", "--file", dest="data", help="файл входных данных для табличных/файловых задач")
    solve.add_argument("--sheet", help="имя листа ODS/XLSX")
    solve.add_argument("--show-parse", action="store_true", help="показать диагностический разбор условия до решения")
    solve.add_argument("--color", choices=("auto", "always", "never"), default=argparse.SUPPRESS)
    solve.add_argument("--plain", action="store_true", default=argparse.SUPPRESS)
    solve.add_argument("--ascii", action="store_true", default=argparse.SUPPRESS)
    solve.add_argument("--theme", choices=("dark", "light", "mono"), default=argparse.SUPPRESS)
    solve.add_argument("--width", type=int, default=argparse.SUPPRESS)

    catalog_parser = sub.add_parser("catalog", help="каталог заданий 1–27")
    catalog_parser.add_argument("--exam", choices=("2027", "approved2027", "legacy2026", "perspective"), default="2027")
    test_parser = sub.add_parser("test", help="запустить автоматические тесты")
    auto_parser = sub.add_parser("auto", help="автоматически решить задачу по номеру, файлу и условию")
    auto_parser.add_argument("--task", required=True, help="номер задания 1–27")
    auto_parser.add_argument("--file", "--data", dest="data", required=True, help="путь к исходному файлу")
    auto_parser.add_argument("--question", help="условие одной строкой; без параметра запрашивается интерактивно")
    auto_parser.add_argument("--exam", choices=("2027", "approved2027", "legacy2026", "perspective", "auto"), default="approved2027")
    auto_parser.add_argument("--sheet", help="имя листа ODS/XLSX")
    auto_parser.add_argument("--show-parse", action="store_true", help="показать канонический разбор TaskIR")
    tui_parser = sub.add_parser(
        "tui",
        help="интерактивный редактор входных данных заданий №1 и №12",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Примеры прямого запуска:\n"
            "  py -3.12 EGE2027.py tui --task 1 --size 7\n"
            "  py -3.12 EGE2027.py tui --task 12"
        ),
    )
    tui_parser.add_argument("--task", type=int, choices=(1, 12), default=1)
    tui_parser.add_argument("--size", type=int, default=None, help="размер матрицы №1 (2..12); для №12 не используется")
    tui_parser.add_argument("--load", help="загрузить ODS для №1 или JSON для №12")
    tui_parser.add_argument("--save", help="путь сохранения ODS для №1 или JSON для №12")
    for command_parser in (catalog_parser, test_parser, auto_parser):
        command_parser.add_argument("--color", choices=("auto", "always", "never"), default=argparse.SUPPRESS)
        command_parser.add_argument("--plain", action="store_true", default=argparse.SUPPRESS)
        command_parser.add_argument("--ascii", action="store_true", default=argparse.SUPPRESS)
        command_parser.add_argument("--theme", choices=("dark", "light", "mono"), default=argparse.SUPPRESS)
        command_parser.add_argument("--width", type=int, default=argparse.SUPPRESS)

    args = parser.parse_args()
    if args.width is not None and args.width < 40:
        parser.error("--width должен быть не меньше 40")
    if args.history_export and (args.command is not None or args.selftest or args.smoke):
        parser.error("--history-export доступен только при интерактивном запуске без подкоманды")
    if args.selftest:
        return run_tests(args)
    if args.smoke:
        return run_smoke()
    if args.command == "catalog":
        _print_catalog(args, exam=args.exam)
        return 0
    if args.command == "test":
        return run_tests(args)
    if args.command == "auto":
        try:
            task = _parse_task_number(args.task)
        except ValueError as exc:
            parser.error(str(exc))
        if not Path(args.data).is_file():
            parser.error(f"Файл данных не найден: {args.data}")
        question = args.question
        if question is None:
            try:
                question = input("Введите условие одной строкой: ").strip()
            except EOFError:
                question = ""
        from ege2027.coverage_registry import get_task_coverage
        coverage = get_task_coverage(task, args.exam)
        if coverage["status"] == "not_ready" or coverage["solver"] == "not_implemented":
            result = Solution(
                task, "auto", "coverage_registry_dispatch", "unsupported",
                warnings=[f"Подтип №{task} не отмечен как поддерживаемый в карте {args.exam}."],
                confidence=0,
            )
            elapsed = 0.0
        elif not question:
            result = solve_text("", task, data_file=args.data, sheet=args.sheet, exam=args.exam)
            elapsed = 0.0
        else:
            if args.show_parse:
                parse_ir = classify_task_ir(question, task_hint=task, exam=args.exam)
                print("=== AUTO: TASKIR ===")
                print(json.dumps(parse_ir.to_dict(), ensure_ascii=False, indent=2))
            started = time.perf_counter()
            result = solve_text(
                question, task, data_file=args.data, sheet=args.sheet, exam=args.exam
            )
            elapsed = time.perf_counter() - started
        _print_solution(
            result, args, recognized_text=question, elapsed_seconds=elapsed
        )
        return 0 if result.status == "solved" else 2
    if args.command == "tui":
        if args.task == 12:
            from ege2027.tui_editor import run_tui_turing
            run_tui_turing(load_file=args.load, save_file=args.save)
            return 0
        size = args.size if args.size is not None else 7
        if not 2 <= size <= 12:
            parser.error("--size должен находиться в диапазоне 2..12")
        from ege2027.tui_editor import run_tui as run_tui_cli
        return run_tui_cli(
            task_number=1,
            size=size,
            load_file=args.load,
            save_file=args.save,
            size_explicit=args.size is not None,
        )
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
        started = time.perf_counter()
        result = solve_text(text, task, data_file=args.data, sheet=args.sheet, exam=args.exam)
        elapsed = time.perf_counter() - started
        _print_solution(result, args, recognized_text=text, elapsed_seconds=elapsed)
        return 0 if result.status == "solved" else 2
    session_history = SessionHistory()
    exit_code = interactive(args, history=session_history)
    if args.history_export:
        export_path = Path(args.history_export)
        export_path.parent.mkdir(parents=True, exist_ok=True)
        export_lines = session_history.to_jsonl_lines()
        export_path.write_text(
            "\n".join(export_lines) + ("\n" if export_lines else ""),
            encoding="utf-8",
        )
    return exit_code


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except SystemExit:
        raise
    except Exception as exc:
        print("ОШИБКА ВЫПОЛНЕНИЯ: программа завершилась с необработанной ошибкой.", file=sys.stderr)
        print(f"{type(exc).__name__}: {exc}", file=sys.stderr)
        print("Запустите RUN_TESTS.bat; полный диагностический вывод будет записан в T3.log.", file=sys.stderr)
        raise SystemExit(1) from exc
