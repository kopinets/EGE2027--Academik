# T3 / Verification evidence packet — EGE2027 V4

Дата обновления: 04.12.2026. Ветка: v4. HEAD на момент текущей фиксации: d9f038391138fee1bc5ad127493f6b6a5ab3c351.

## Источники и карта

- Нормативная база: утверждённые документы ФИПИ ЕГЭ-2027, опубликованы 13.11.2026; см. docs/SOURCES.md.
- Проект демоверсии 21.08.2026 помечен историческим, не используется как нормативная карта.
- №27/2027: одна строка из двух чисел; legacy 2026 сохраняет прежний двухстрочный контракт.
- КЕГЭ — только источник формулировок; ответы независимо пересчитываются.

## Срез Э0.2–Э0.3

Коммит: d9f038391138fee1bc5ad127493f6b6a5ab3c351.

Изменено:
- добавлена двойная карта ege2027/exam_map.py;
- engine.py: убраны повторный import solve_task3_from_text, лишняя ветка №3, ошибочная ветка №4 и повторный маршрут №3; routing переключён на exam map;
- добавлены --exam 2027|legacy2026|auto;
- IR получил exam и поле provenance;
- тесты нумерации переписаны на две карты, добавлены 27×2 map checks и one-line test для №27.
- №23/2027 честно unsupported; старый исполнитель остаётся только в legacy2026.

T1-targeted: pending — нет подтверждённого stdout выполнения import-closure и целевых unittest на локальном Python.
T2 CI: workflow run 47425497932 завершился failure; для доступных lint/test/smoke jobs API вернул steps=[]; загрузка job logs — 404 BlobNotFound. Классификация: UNAVAILABLE до запуска runner, не кодовый PASS/FAIL.
T3 Windows: RUN_TESTS.bat не запускался владельцем; T3.log отсутствует.

## Ранее записанные выборочные проверки (не повторены на HEAD d9f0383)

- sanitizer: 11/11 на Python 3.13.5 — исторический targeted результат;
- virtual read-only files: 4/4 на Python 3.13.5 — исторический targeted результат;
- codegen fixtures: 9/9 на Python 3.13.5 — исторический targeted результат;
- inventory module: 4/4 — исторический targeted результат.

Эти записи не закрывают V2: повтор на текущем HEAD и фактический прогон W2/W3 всё ещё обязательны.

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
