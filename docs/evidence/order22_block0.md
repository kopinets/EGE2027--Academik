# Ордер №22 — блок 0: запуск и синтаксис

Дата: 2026-12-05  
Ветка: `v4`  
Кодовый HEAD: `6f1e1d905f82c494d23cb68c1313e245d965631f`

## Исходные подтверждённые дефекты из owner T3 19:57

1. `EGE2027_V3/ege2027/engine.py:90–92`: пустой дублирующий `class TaskIR:` перед настоящим классом приводил к `IndentationError`.
2. `EGE2027_V3/tests/test_task1_classifier.py:36`: лишняя закрывающая скобка приводила к `SyntaxError: unmatched ')'`.
3. `RUN_TESTS.bat`: guarded unittest запускался через `EGE2027.py --selftest`, поэтому ошибка импорта CLI не позволяла запустить сами тесты.
4. Заголовок owner log содержал нечитаемый путь с кириллицей; вывод шагов сохранялся в файл, но не отображался полностью во время прогона.
5. Импорт модулей и точка входа `EGE2027.py` не имели русскоязычного перехвата необработанных ошибок.

## Изменения

### D01 — engine.py

Коммит: `fd3b781d8856d9af1d7dffc764b8b1fef171f1ea`.

Удалён только пустой дублирующий блок:

```python
@dataclass(frozen=True)
class TaskIR:
```

Настоящее тело `TaskIR` оставлено без изменения.

### D02 — test_task1_classifier.py

Коммит: `fd3b781d8856d9af1d7dffc764b8b1fef171f1ea`.

Строка assertion исправлена до:

```python
self.assertIsNone(classify_task1_subtype("найдите значение выражения")[0])
```

### D03/D05 — RUN_TESTS.bat

Коммиты:
- `fd3b781d8856d9af1d7dffc764b8b1fef171f1ea`;
- `6f1e1d905f82c494d23cb68c1313e245d965631f`.

Порядок шагов сохранён по ордеру:
1. Python 3.12;
2. compileall;
3. stdlib lint;
4. guarded unittest;
5. CLI smoke;
6. CLI catalog;
7. strict inventory.

Guarded unittest теперь запускается напрямую командой `py -3.12 tools/test_runner.py`, без импорта CLI.

Добавлены `PYTHONUTF8=1` и `PYTHONIOENCODING=utf-8`. Заголовок T3.log создаётся PowerShell/.NET с UTF-8 BOM, датой и текущим Unicode-путём. Для каждого шага результат сохраняется во временный файл, показывается через `type`, затем добавляется в `T3.log`; stdout/stderr не теряются.

### D06 — EGE2027.py

Коммит: `fd3b781d8856d9af1d7dffc764b8b1fef171f1ea`.

Добавлен русский перехват ошибок импорта модулей и необработанных исключений при запуске. Сообщение указывает на `RUN_TESTS.bat` и `T3.log`. `SystemExit` argparse/основного CLI не маскируется.

## D04 — compile-before-commit: фактическая проверка

Перед созданием code commit исходники трёх изменённых Python-файлов были переданы в Python-песочницу, затем проверены `ast.parse` и `compile`.

Среда песочницы: Python 3.13.5.

Фактический вывод:

```text
engine.py: AST_PARSE=PASS; COMPILE=PASS
test_task1_classifier.py: AST_PARSE=PASS; COMPILE=PASS
EGE2027.py: AST_PARSE=PASS; COMPILE=PASS
```

Дополнительно SHA Git blobs восстановленных в песочнице исходников совпали с GitHub blobs:
- engine.py: `a05a66c3d5cc2c7609e641ab4fdb8d03d93efb62`;
- test_task1_classifier.py: `67148c4d3a5c25de0de4dec8ac630eb092ad4103`;
- EGE2027.py: `3cc22e7d2b93f69aa0afc27ca9443c6e325226c3`.

Это PASS только синтаксической проверки изменённых файлов в песочнице Python 3.13.5. Это не результат Windows `compileall`, lint, guarded unittest, smoke или каталога.

## Read-after-write

Проверенный HEAD: `6f1e1d905f82c494d23cb68c1313e245d965631f`.

- `engine.py`: дублирующего пустого класса нет.
- `test_task1_classifier.py`: исправленный assertion присутствует.
- `RUN_TESTS.bat`: прямой вызов runner, UTF-8 environment, UTF-8 BOM header и отображение вывода подтверждены повторным чтением.
- `EGE2027.py`: import guard и entrypoint guard подтверждены повторным чтением.
- Дерево: 157 записей, `truncated=false`.
- `main` остаётся `9d459cf1473aa5387e50065e0545ea3fe3e4c97d`.
- PR #1 остаётся open/Draft, не merged. Тег не создавался.

## Pending — контрольная точка владельца

Нужны два фактических запуска на Windows Python 3.12:
1. `Run_EGE2027.bat` — должен открыть меню без traceback.
2. `RUN_TESTS.bat` — нужен новый `T3.log` с выводом всех семи этапов.

Пока не подтверждены:
- `compileall` PASS на Python 3.12;
- lint без parse errors и прочих замечаний;
- реальное выполнение guarded runner и число тестов;
- CLI smoke/catalog;
- strict inventory >=400.

Блок 0 изменён и синтаксически проверен в песочнице, но пользовательская приёмка остаётся pending до нового T3.log. Блоки D07+ не запускались.
