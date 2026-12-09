# Evidence — S12 / AST test inventory scope correction

Статус: **targeted T1 PASS / full T3 pending / S12 PARTIAL**.

## Реализованный инвентаризатор
- Считает верхнеуровневые функции `test_*`.
- Считает методы внутри pytest `Test*`/unittest `TestCase` классов.
- Игнорирует вложенные функции и методы произвольных классов.
- Возвращает parse error для файла, который нельзя разобрать.
- Добавлен тест на область сбора; тестовый модуль содержит 4 теста.

## T1 — точная материализация и запуск, 2026-12-04

Файлы из ветки `v4` были декодированы в Python и сверены по Git blob SHA-1:

| Файл | Git blob SHA-1 | Результат |
|---|---|---|
| `tests/test_test_inventory.py` | `6b54fd0f85dc02d5dafe9ee000a807cc93d3ea81` | MATCH |
| `tools/test_inventory.py` | `aca114e013fdc0d4fe6aab85fb6df7e3898a3a73` | MATCH |
| `tests/__init__.py` | `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391` | MATCH |

Фактический результат целевого запуска `tests.test_test_inventory`:

```text
test_counts_module_functions_and_collectable_test_methods ... ok
test_ignores_nested_functions_and_non_test_classes ... ok
test_ignores_non_test_files ... ok
test_reports_parse_errors_without_counting_them ... ok

Ran 4 tests in 0.008s

OK
```

**S12 targeted T1 подтверждён: 4/4 PASS.** Это не означает, что весь репозиторий содержит 400 тестов или что полный T3 прошёл.

## Открытые проверки
```powershell
cd EGE2027_V3
py -3.12 -m unittest tests.test_test_inventory -v
py -3.12 tools/test_inventory.py tests --minimum 400 --strict
```

- Инвентаризатор на полном `tests/` с порогом 400: pending.
- Категориальные квоты: pending.
- Полный unittest и CLI stdin smoke: pending.
- Codegen-exec для всех supported подтипов: pending.

S11 остаётся отдельно pending: exact-file materialization всей import closure, включая `ege2027/core.py`, и тестовый запуск не завершены. Не отмечать S11 PASS.
