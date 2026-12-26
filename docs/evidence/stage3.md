# Этап 3 — графовые алгоритмы, геометрия, точная арифметика и производительность

Дата: 2026-12-05  
Ветка: v4

## Коммиты этапа

1. Код графового ядра: 76379f0d251f3913aff413a9622f9bb6993b7550
2. Тайм-ауты тестов / строгий inventory gate: 81edfd0d17735e5abc299e68edbb6af287c8dfd5
3. Этот документационный коммит фиксирует evidence и обновляет корневой README.

## Изменения кода и точные анкоры

### 1. Детерминированная топологическая сортировка

Файлы:

- EGE2027_V3/ege2027/graph_algorithms.py
- EGE2027_V3/ege2027/topological_order.py (новый)
- EGE2027_V3/tests/test_topological_order.py (новый)

Анкор в graph_algorithms.py: старый блок Kahn queue:

\`\`\`python
ready = sorted((node for node in ordered if indegree[node] == 0), key=str)
...
node = ready.pop(0)
...
ready.append(target)
ready.sort(key=str)
\`\`\`

Заменён на вызов deterministic_kahn_order(ordered, outgoing, indegree).

Новый helper использует heap. Ключ узла: (str(node), original_position). Это сохраняет детерминированный лексикографический порядок и стабильно разрешает одинаковые str(node) по первоначальной позиции. Сортировка списков исходящих рёбер выполняется однократно до обхода.

Ожидаемая сложность: O((V+E) log V) с учётом heap-операций и сортировки соседей вместо повторной сортировки всей очереди готовых вершин.

### 2. Per-test timeout guard

Файлы:

- EGE2027_V3/tools/test_runner.py (новый)
- EGE2027_V3/tools/__init__.py (новый)
- EGE2027_V3/tests/test_test_runner.py (новый)
- EGE2027_V3/EGE2027.py
- EGE2027_V3/RUN_TESTS.bat
- .github/workflows/ci.yml

Контракт раннера:

- каждый unittest method запускается отдельным дочерним процессом;
- стандартный timeout — 25 секунд на тест;
- четыре worker по умолчанию;
- статусы PASS / FAIL / ERROR / TIMEOUT различаются;
- timeout завершает дочерний процесс через subprocess.run(timeout=...);
- CLI --selftest теперь запускает общий guarded runner;
- RUN_TESTS.bat больше не запускает два последовательных одинаковых unittest-прогона;
- inventory переключён на --minimum 400 --strict;
- CI не дублирует serial unittest перед тем же guarded --selftest.

Полный прогон раннера на всем проекте ещё не был выполнен, поэтому целевой wall-time <120 секунд не подтверждён. Параллельное выполнение может выявить тесты, зависящие от общего файлового состояния; это остаётся предметом полного T3/CI.

## K2 targeted-проверка heap helper — PASS

Цель: перенести только файлы размером до 3000 байт, не перенося большой graph_algorithms.py.

### EGE2027_V3/ege2027/topological_order.py

- UTF-8 bytes: 760; Base64 length: 1016; chunks: 500 + 500 + 16.
- Git blob SHA-1: f0fd592215cba0a30628d270e7240899287b9d89.
- SHA-256 исходника: 9da17db9f422b43b53d08a3100a551f02f4d48ab5b2a320efb11edb480fd2ed.
- SHA-256 чанков:
  1. 3c8934fb52652cbe8c70471da4cab2e9d84b20e6923369062f9cd9feebbffd0d
  2. cd71e80c966913944bae34498bc37ea22ba8ebc59916017eb6e1afde25f5fd32
  3. e93bdc60cbdc0fafbff93e7f592f1df5a095b1bca2697d57097a855f732a0eed

### EGE2027_V3/tests/test_topological_order.py

- UTF-8 bytes: 1341; Base64 length: 1788; chunks: 492 + 492 + 492 + 312.
- Git blob SHA-1: 334a329990b233accfbbae99e3b1aa0ad539963a.
- SHA-256 исходника: 55ce237c838ae07f707f61dbcb9d2fda2d8609f40dc7c214030fe663e1f01bb1.
- SHA-256 чанков:
  1. 45ff89158b577774fa36571b2833b736e652524119e5b89a032873fa4eee2c6b
  2. 2b1848618057cce1bea70c515965ec658546acaa68dd700524c014640fdeea04
  3. 888c99a41c9f8ae0bd263b51006fae0d204359f0bed81af44c14e756ff4377c8
  4. 92be1ead1fd83c79e6fd8e6616306cd82632ec93050cce6470874c0a049cf0cd

Read-after-transfer content matched the exact Git blobs. Targeted command: python -m unittest discover -s tests -p test_topological_order.py -v.

\`\`\`text
test_ready_queue_remains_stable_and_respects_edges ... ok
test_wide_dag_order_is_lexicographic_and_complete ... ok

Ran 2 tests in 0.079s

OK
\`\`\`

Environment: sandbox Python 3.13.5. Это PASS только для helper и его tests; крупная интеграция в graph_algorithms.py отдельно не переносилась из-за K2 cap.

## K2 per-test runner — UNAVAILABLE

tools/test_runner.py и tests/test_test_runner.py не были успешно переданы в sandbox: Base64 integrity check не совпал с Git blob SHA, поэтому запуск намеренно не производился. Исходники остаются в GitHub; кодовый commit не откатывался, так как дефект источника не доказан. Targeted проверки раннера pending.

Git blob SHA:
- runner: 9a402610d4b8d2f9113d264cf7827fd477c5d460;
- tests: f9685509223a175f5ed38e7b25c1681e81184b07.

Следовательно, per-test timeout runner создан, но ещё не подтверждён исполнением. До подтверждения нельзя считать доказанными ни весь этапный gate, ни per-test isolation.

## Geometry / exact arithmetic

В stage3 не вносились недоказанные изменения в geometry.py и exact_math.py. Их предыдущий read-only обзор не выявил конкретного дефекта, требующего слепого переписывания. Тесты соответствующих крупных модулей не запускались в sandbox из-за K2 size cap; полный Python 3.12 T3/CI остаётся необходимым.

## Дельта failures/errors и остаток

Базовый полный owner T3 до stage0: 14 failures + 8 errors из 279 тестов.

- Topological helper targeted: 2 tests, 0 failures, 0 errors.
- Timeout runner targeted: UNAVAILABLE (integrity check prevented launch).
- Полный unittest на Python 3.12 после stage3 не запускался.
- Поэтому общая дельта failures/errors: PENDING. Нет оснований утверждать, что полный набор не вырос.
- Inventory фактически был 279/400 в базовом owner T3. RUN_TESTS.bat теперь требует --strict; до >=400 он должен завершаться FAIL, как требует K6.
- Полный runtime <120s пока не подтверждён.

Следующий этап — stage4: вертикали заданий по approved2027, с отдельными extraction/E2E/codegen/verifier gate на каждый подтип.
