# Order №40 — финальная UI-доводка

## Контроль ветки

- Репозиторий: `kopinets/EGE2027--Academik`.
- Рабочая ветка: `v4`.
- Исходный HEAD, сообщённый владельцем: ожидаемый `2e7512c` или новее; фактический стартовый HEAD этой работы: `0f90ab2e6c15cbb8c6de23a470db3ac89ef9bdd1`.
- `main`: `9d459cf1473aa5387e50065e0545ea3fe3e4c97d`; в ходе Order №40 не изменялся.
- PR #1: base `main`, Open, Draft, not merged.
- Merge и тег `v4.0.0` не выполнялись.

## A — ASCII-рамка

- В `tests/test_ui_layer.py` вспомогательный `_assert_frame_fits` теперь принимает `ascii: bool = False`.
- Для ASCII проверяются `+` и `|`; для Unicode — `┌`, `┐`, `└`, `┘`, `│`.
- Проверка точной ширины каждой строки `len(line) == width` сохранена для обоих режимов. Проверки первой и последней рамок и боковых границ содержимого также сохранены.
- `test_ascii_two_column_menu_uses_ascii_separators` вызывает `_assert_frame_fits(output, 100, ascii=True)`.
- Изолированный целевой запуск на sandbox-копии: `1 passed in 0.06s` (Python 3.13.5). Полный T3 на текущем HEAD не запускался.

## B — адаптивная карточка решения и каталог

- В `ege2027/ui.py` добавлены `wait_for_action_or_resize()` и `show_screen()` поверх существующего `write_rich_screen()`.
- На Windows interactive TTY изменение ширины приводит к очистке и построению нового контента через renderer(width). Plain/redirect path использует `input()` без экранных escape-последовательностей.
- `_print_solution(..., interactive=True)` и `_print_catalog(..., interactive=True)` используют общий механизм. Дополнительный внешний Enter не запрашивается второй раз.
- В `tests/test_ui_layer.py` добавлен `SolutionCardAdaptiveTests`: пять ширин карточки, resize карточки, resize каталога и plain/no-escape.
- Локальный sandbox pytest для адаптивной карточки и истории: `14 passed in 0.06s` (Python 3.13.5). UI-копия, использованная sandbox, является восстановленной копией исходника, но не blob-identical к текущему удалённому `ui.py`; это не полная проверка текущего GitHub файла.

### Текстовое представление карточки

Построено локальным renderer для `Solution №14`, без захвата экрана реального Windows cmd.exe:

~~~text
width=80; rows=21; max_line=80
top:    ┌──────────────────────────────────────────────────────────────────────────────┐
answer: │ ║                                  ОТВЕТ                                   ║ │
bottom: └──────────────────────────────────────────────────────────────────────────────┘

width=140; rows=21; max_line=140
top:    ┌──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
answer: │ ║                                                                ОТВЕТ                                                                 ║ │
bottom: └──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┘
~~~

Эти строки подтверждают геометрию статической отрисовки при двух размерах. Они не заменяют ручное изменение размера живого окна Windows.

## C — история решений

- Добавлен `ege2027/session_history.py`: stdlib-only `HistoryEntry` и `SessionHistory`, `deque(maxlen=20)`, монотонный индекс, defensive snapshot copy, `list_brief()`, `clear()`, `to_jsonl_lines()`.
- История содержит ручные решения и демонстрации текущего интерактивного сеанса; возврат в меню не сбрасывает deque.
- Пункт rich-меню `[12] История решений` открывает список и позволяет открыть карточку из сохранённого `solution_snapshot`.
- `--history-export PATH` — явный экспорт JSONL после интерактивного сеанса. Автоматической записи в `solves.log` нет. Без флага запись на диск не производится.
- Тесты `tests/test_session_history.py`: roundtrip add/get, maxlen, brief format, JSONL schema, сохранение при возврате в меню, defensive copies.
- Local sandbox output: `6 passed in 0.04s` при отдельном запуске; совместимость экспорта с `read_solution_log()` — PASS.
- Пример строки истории: `[1] №14 base_conversion solved 2029 0.64с`.
- JSONL-представление, принятое существующим reader: `{"time":"2026-12-08T15:00:00+00:00","task_number":14,"exam":"approved2027","subtype":"base_conversion","status":"solved","answer":"2029","checks":["answer verified"],"runtime":0.64}`.

## Локальная самопроверка в sandbox

Python runtime: 3.13.5. Это не owner Python 3.12.10 и не полный checkout проекта.

~~~text
EGE2027.py: py_compile + ast.parse PASS (полный локальный файл; SHA соответствует изменённому remote blob)
ege2027/session_history.py: py_compile + ast.parse PASS
tests/test_session_history.py: py_compile + ast.parse PASS
ege2027/ui.py reconstructed sandbox copy: py_compile + ast.parse PASS (не blob-identical к remote ui.py)
pytest test_solution_card_adaptive.py + test_session_history.py: 14 passed in 0.06s
JSONL -> read_solution_log(): PASS
~~~

Не заявляются как выполненные на текущем HEAD: полный `compileall`, `tools/lint_stdlib.py`, весь guarded unittest, CLI smoke, CLI catalog, strict inventory. Они остаются обязательными для owner RUN_TESTS.bat.

## Owner T3 baseline, сообщённый 08.12.2026 18:29 (до патчей Order №40)

- `compileall`: PASS.
- stdlib lint: PASS, 84 файла, 0 замечаний.
- guarded unittest: 445 тестов, failures=1, errors=0, timeouts=0, wall=139.97s.
- solves.log JSONL write/read: PASS (5 тестов).
- CLI smoke/catalog: PASS.
- inventory: 445/400 PASS.
- Все названные владельцем адаптивные тесты меню PASS; единственный FAIL был ASCII frame assertion и является целью задачи A.
- Этот baseline предшествует текущим коммитам Order №40 и не является проверкой текущего HEAD.

## G1–G8 status

- G1 full compileall current HEAD: PENDING.
- G2 stdlib lint current HEAD: PENDING.
- G3 guarded unittest current HEAD with zero failures/errors/timeouts: PENDING.
- G4 solves.log JSONL write/read existing tests and exported-history compatibility: focused compatibility PASS; full current T3 PENDING.
- G5 CLI smoke and catalog current HEAD: PENDING.
- G6 strict inventory current HEAD: PENDING. Arithmetic estimate is 445 owner baseline + 8 adaptive-screen tests + 6 session-history tests = 459; strict inventory has not yet been run.
- G7 Windows 10 cmd.exe live resize, history navigation and export manual test: PENDING owner acceptance.
- G8 main unchanged; PR #1 Draft/unmerged; no tag or merge: maintained, verify again at final HEAD.

## Ограничения

- UI sandbox reconstruction is not an exact blob copy of current remote `ui.py`; do not treat its compile as full-file verification of the committed remote UI file.
- Live Windows cmd.exe resizing has not been exercised in this environment.
- No full current-HEAD T3 pass is claimed.
- No release tag, release archive or merge to main was created.