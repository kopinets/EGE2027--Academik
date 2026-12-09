# Этап 2 — ретроспективная проверка Golden, вычислительного ядра и точной арифметики

Дата: 2026-12-05  
Ветка: `v4`

## Коммит кода

`e9fc7dea2a3365d0b2763653f309bed497aa7eae`

## Golden T1–T3: установленная причина и исправление

Старый дополнительный прогрев `_lru_warmed` использовал рекурсивный `lru_cache(maxsize=max_backstep + 1)`. При нескольких потребителях одной функции LRU-вытеснение могло удалить ещё нужный аргумент. Позднее обращение к нему инициировало рекурсивный пересчёт длинной цепочки, и T1/T2/T3 в owner T3 завершались `RecursionError`.

В существующем `RecurrenceSystem.compute(..., "window")` уже есть итеративный расчёт со сдвигаемым окном. Golden-прогрев приведён к тому же bounded-window принципу, но через отдельный `deque` для каждой функции:

- текущий аргумент вычисляется по возрастанию;
- `deque.maxlen` выводится из максимального backstep для соответствующей функции;
- resolver разрешает только аргументы строго меньше текущего;
- запрошенные значения сохраняются отдельно от вытесняемого окна;
- `int` и `Fraction` остаются допустимыми типами;
- лимит рекурсии Python не менялся;
- математические аналитические формулы и ожидаемые ответы Golden T1–T6 не менялись;
- два существующих codegen-стиля не переписывались.

### Изменённые файлы

| Файл | Изменение |
|---|---|
| `EGE2027_V3/ege2027/golden_recurrence.py` | `_lru_warmed` заменён на `_iterative_warmed`; стратегия результата — `iterative_window` |
| `EGE2027_V3/ege2027/bounded_recurrence.py` | Новый bounded deque evaluator |
| `EGE2027_V3/tests/test_golden_recurrence.py` | Сохраняет ожидаемые ответы всех шести якорей; вместо `lru_warm` проверяет `iterative_window` |
| `EGE2027_V3/tests/test_bounded_recurrence.py` | Четыре targeted-теста нового evaluator |

## K2 — Base64 sandbox transfer

Обе фактически перенесённые версии подтверждены Git blob SHA до запуска теста. Все Base64-чанки не длиннее 500 символов.

### `ege2027/bounded_recurrence.py`

- размер: 1812 байт;
- chunks: 5; max chunk length: 500;
- Git blob SHA-1: `cac44a083ceb448703f289252e15f0fd41f424bd`;
- полный SHA-256 исходника: `713bf6691b29417c1067e0664f5324f0e40d288de7eb6ee3882ac1667c96de62`;
- SHA-256 чанков:
  1. `387fe652c2d6770616a98d84f695bc77b33c2a18fad56a276d9ba9dc081efc23`
  2. `b6cef999aff23d17d8003e2119b0ef6a821068e31aae3c7e46c1c72eeb57d6d1`
  3. `5a9aa09d88bb8b876643a9f746e34a6c6442a64f293f9c7e44c3edc770eb2401`
  4. `ade64192e795634e2e6193708cbb9a65e09f653c4cd0af3c93b44f0feacb4555`
  5. `e3d66bb7f177eb12486780d0907713fd2bd2a31c604caceaaa520477cb6d0a9b`

### `tests/test_bounded_recurrence.py`

- размер: 2078 байт;
- chunks: 6; max chunk length: 500;
- Git blob SHA-1: `2035b0f35f9073c72f554f50c49a417dde03b544`;
- полный SHA-256 исходника: `6ceada6c208e5de4d68faa592428a29939dc8681e12edfa8ea3528ed09386fca`;
- SHA-256 чанков:
  1. `3b43df0588be17de29c5f8ea4fa3db2cfb728bafee0f1a6ef3eb1f1638c0f265`
  2. `2b1eca20f1426be402e393fff5b7751619514544b88b5dbe12865ddc8dc0e4f3`
  3. `fc20cbd8860e2c16207924686bb7e6c6f491665da4b7f72e8c6d4fa160265d5b`
  4. `52e4163adc58b4f8b950a4a81aeba2c9d827a91b1964c9995df9290ab9ef807a`
  5. `03638187457b203064957ead676888b3f0230e12ad739cb553f793dd5984e1b3`
  6. `fba9aea3b24d882ee992e935951a16e99a0c7436933f22e8e822a74b6f75ae9a`

## Targeted test output

Environment: Python 3.13.5 (sandbox). Это не целевой Python 3.12.

```text
test_forward_dependency_rejected ... ok
test_fraction_base_value_is_preserved ... ok
test_long_step_three_chain_with_two_consumers ... ok
test_missing_target_rejected ... ok

Ran 4 tests in 0.094s

OK
tests_run: 4
failures: 0
errors: 0
```

**Результат K2:** PASS для bounded evaluator и его четырёх тестов.

## Ретроспектива core/codegen/exact math

Проведён read-only анализ без изменения контрактов:

- `core.py`: AST allowlist; запрет динамических escape-hatches/dunder-доступа/неразрешённых импортов; дочерний процесс запускается с `-I -S`; задан timeout до 10 секунд и общий лимит вывода до 1 MB; виртуальные файлы доступны только на чтение.
- `exact_math.py`: точные `Decimal`/`Fraction`, ограничения длины десятичной записи, битовые лимиты для чисел/дробей, математические floor/ceil и явная точность преобразования в Decimal.
- Текущие тесты этих крупных модулей превышают K2-порог 3000 байт; полная их повторная проверка в sandbox в этом этапе не заявляется. В owner T3 до stage0 не было отдельного подтверждённого core/exact-math дефекта, требующего слепого переписывания.

## Дельта failures/errors и остаток

Базовый полный owner T3 до stage0: 14 failures + 8 errors из 279 тестов.

После stage2 полный unittest на Python 3.12 не запускался; новый owner T3/CI отсутствует. Поэтому общая дельта failures/errors — **PENDING**, а не 0. Targeted result 4/4 PASS не подменяет полный прогон.

Не подтверждены:
- Golden 6/6 на интегрированном модуле;
- T2/T3 на реальной `RecurrenceSystem` после интеграции;
- codegen-exec двух стилей для всех T1–T6;
- полный unittest и сравнение дельты на Python 3.12.

Далее — stage3: графы/точная математика/производительность; per-test timeout guard должен быть добавлен до полного этапного прогона. Полный прогон <120 с после stage3 пока не подтверждён.
