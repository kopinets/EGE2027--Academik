# T3 / Verification evidence packet — EGE2027 V4

Дата обновления: 04.12.2026. Ветка: v4. HEAD: f3293530334dcf5db08423452e7eba9b5c08c734.

## Коммиты текущего прохода

1. d9f038391138fee1bc5ad127493f6b6a5ab3c351 — двойная карта, классификатор/маршрутизация, CLI и регрессии.
2. d4628126d4661e5274712132326775820c454312 — SOURCES, exam map docs, catalog, COVERAGE, первоначальный evidence packet.
3. 84197c6c36c9b0856d05fc74a864a5e279eaefe2 — проверка ручного номера и разведение legacy №27.
4. 31fe38f28451e790203566ffcbe31d35bceb2c1c — README V4 и синхронизация описания с картой.
5. 95d28938e7fefb57f68879508ea4924833e9eb98 — graph input: неполные структурированные данные приводят к needs_input, добавлены два E2E-теста.
6. e82aee4f6f1cb460348f0dbea16dd0e02d678648 — evidence packet отражает I13 и состояние CI.
7. 0ac72a9a583e7d764091965827bd447243f80380 — checkout bundle part-001.
8. c8bfecaede7f6bbdb6bb9bb98b77798a42e8d848 — checkout bundle part-002.
9. 28ca89028f09cd09bb7147d50541a558919e0cbb — evidence packet для bundle parts 1–2.
10. d15ae5582bd38f5629e2150d955d183f4b71f481 — checkout bundle part-003.
11. 9dae643bdeae1c08373a8e2f41aae891868db932 — checkout bundle part-004.
12. 3216b119f01aee89ffc36575265b6846366b19bd — evidence packet для bundle parts 1–4.
13. 60b69f33b9ff51d06c224273076a2847269c1680 — checkout bundle part-005.
14. 034cb1c19583ea3eb302cf825565ee64d0a69da6 — checkout bundle part-006.
15. 320d92c94673b010b2c08e3c3c5ecfb812927a54 — checkout bundle part-007.
16. 7f023b7dfb14a160895bb763b0445e9a3a351c60 — checkout bundle part-008.
17. f3293530334dcf5db08423452e7eba9b5c08c734 — checkout bundle part-009, all 63 selected paths present.

## Источники и карта

- Нормативная база: утверждённые документы ФИПИ ЕГЭ-2027, опубликованы 13.11.2026; см. docs/SOURCES.md.
- Демоверсия-проект 21.08.2026 — исторический материал, не основание карты по умолчанию.
- №27/2027: одна строка из двух чисел; legacy2026: прежний отдельный двухстрочный контракт, его текущая поддержка не заявлена.
- КЕГЭ — только источник формулировок; ответы и ключи не копируются, результаты пересчитываются независимо.
- ZIP SHA-256 ФИПИ: pending; отсутствие бинарного архива не блокирует Э0.2+.

## Изменения Э0.2–Э0.4

- Добавлена двойная карта ege2027/exam_map.py и CLI --exam.
- TaskIR получил exam и provenance (текстовый excerpt); cell-level provenance файлов остаётся задачей Э2–Э4.
- Убраны известные дубли import solve_task3_from_text, классификатора №3, ошибочной ветки №4 и маршрута chosen==3.
- №10/12/13/23 разведены по редакциям. №23/2027 остаётся not_ready; legacy №23 сохраняет executor family.
- №27/2027 закреплён одной строкой; legacy №27 не направляется в 2027 solver.
- Обновлены catalog.py, SOURCES.md, EGE2027_MAP.md, COVERAGE.md, README.ru.md и README.md.
- Для графовых заданий при отсутствии структурированных рёбер/весов возвращается needs_input с примером требуемого текстового ввода.

## Э1 / checkout bundle progress

- Snapshot source HEAD: 7f023b7dfb14a160895bb763b0445e9a3a351c60; между загрузкой частей менялись только bundle/evidence.
- part-001: 7 files, 140028 base64 chars.
- part-002: 7 files, 80401 base64 chars.
- part-003: 7 files, 253487 base64 chars.
- part-004: 7 files, 79823 base64 chars.
- part-005: 7 files, 42300 base64 chars.
- part-006: 7 files, 22517 base64 chars.
- part-007: 7 files, 20650 base64 chars.
- part-008: 7 files, 75961 base64 chars.
- part-009: 7 files, 66562 base64 chars.
- Included: 63 of 63 runtime/test/tool/BAT files. All 25 ege2027 Python modules, CLI, RUN_TESTS.bat, 33 test/package files and 3 tools are included.
- Pending: 0. Bundle complete=true means all selected paths are present; it does not mean tests passed.
- GitHub provided exact blob SHAs for every fetched file. Local base64 decode → Git SHA1 recomputation → import-closure unittest have not run. No T1 claim.
- Every part is below 700 KB; cumulative base64 payload is 781729 chars.
- Bundle verification records local_sha1_verified=false, t1_targeted=false, t1_full=false.

## I13 / graph input

В коммите 95d28938e7fefb57f68879508ea4924833e9eb98 неполные структурированные данные графа приводят к needs_input. Для взвешенного подтипа программа запрашивает текстовый/CSV/TSV список рёбер с весами и таблицу расстояний. Тесты закрепляют запрос недостающих данных. Реальный targeted test остаётся pending.

## T1-targeted и T1-full

**T1-targeted: pending.** Реальный запуск import-closure и целевых unittest на локальном Python не состоялся:
- прямой HTTPS-запрос GitHub ZIP API из песочницы завершился URLError: Temporary failure in name resolution;
- codeload/GitHub archive endpoints не открылись через web-viewer, поэтому контейнерная загрузка ZIP не стартовала;
- локальный stdout compileall/unittest отсутствует.

Ни один тест не отмечается PASS на основании наличия файлов, GitHub blob SHA или созданного коммита.

## T2 CI

- Workflow run 47425497932: job summaries завершились failure; у выбранных jobs fetch_workflow_job_steps вернул steps=[]; загрузка логов — 404 BlobNotFound.
- Workflow run 47426382102: jobs также завершились failure до доступных step summaries; для lint job fetch_workflow_job_steps вернул steps=[].
- Workflow run 47427255361: все 11 jobs завершились failure; у четырёх проверенных jobs fetch_workflow_job_steps вернул steps=[].
- Классификация всех трёх запусков: **UNAVAILABLE до подтверждённого старта runner**. Это не PASS и не подтверждённый кодовый FAIL.

## T3 Windows

RUN_TESTS.bat владельцем не запускался; T3.log отсутствует.

## Ранее записанные выборочные проверки (исторические, не повторены на HEAD f329353)

- sanitizer: 11/11 на Python 3.13.5;
- virtual read-only files: 4/4 на Python 3.13.5;
- codegen fixtures: 9/9 на Python 3.13.5;
- inventory module: 4/4.

Эти старые результаты не закрывают V2: повтор на текущем HEAD и фактический прогон W2/W3 остаются обязательными.

## Ретро-гейт V2 — OPEN

| Набор | Ожидание | Статус |
|---|---:|---|
| Golden №16 T1–T6 | 6 | pending-T1 |
| №1 graph E2E | 5 | pending-T1 |
| №3 relational E2E | 5 | pending-T1 |
| sanitizer | существующие tests | pending re-run |
| virtual files | существующие tests | pending re-run |
| codegen fixtures | существующие fixtures/tests | pending re-run |
| inventory | фактический AST inventory | pending re-run |

Новые вычислительные решатели не добавлялись до закрытия ретро-гейта.

## Комплексный прогон

Нужно получить реальный вывод следующих команд из EGE2027_V3:

~~~text
py -3.12 -m compileall -q .
py -3.12 tools/lint_stdlib.py
py -3.12 -m unittest discover -s tests -v
py -3.12 EGE2027.py --selftest
py -3.12 EGE2027.py --smoke
py -3.12 EGE2027.py catalog
py -3.12 tools/test_inventory.py tests --minimum 400 --strict
~~~

До появления stdout все эти проверки остаются pending. Полный T1, 400+ методов, solves.log, I5/I6 audits и G1–G7 не закрыты.
