# Единый пакет T3 — EGE2027 V4

Статус: **PENDING-T3**. Запускать из каталога `EGE2027_V3`.

## Полный прогон

```powershell
cd EGE2027_V3
py -3.12 -m compileall -q .
py -3.12 tools/lint_stdlib.py
py -3.12 -m unittest discover -s tests -v
py -3.12 EGE2027.py --selftest
py -3.12 EGE2027.py --smoke
py -3.12 EGE2027.py catalog
```

Сохранить полный stdout/stderr и exit code. Любой ненулевой exit code — FAIL. Вставить полный лог в раздел «Результат владельца».

## Pending-коммиты → проверка → ожидаемый результат

| Срез | Команда | Ожидаемый результат |
|---|---|---|
| S1 №3 | `py -3.12 -m unittest tests.test_task3_relational -v` | 4 PASS; generated code = 25; независимый verifier = True |
| S2 №5 | `py -3.12 -m unittest tests.test_task5_binary_transform -v` | 4 синтетических PASS; ответы 13/26; обратные прообразы 6/7 |
| S3 №6 | `py -3.12 -m unittest tests.test_task6_turtle_geometry -v` | 4 синтетических PASS; прямоугольник 4×3 → 6 внутренних точек; квадрат 2×2 → 1; generated code совпадает |
| №1 | `py -3.12 -m unittest tests.test_task1_graph_mapping -v` | 4 PASS; mapping/checker/codegen согласованы |
| №12 legacy Turing | `py -3.12 -m unittest tests.test_task12_turing -v` | 5 PASS; это не №12 ЕГЭ |
| №16 rolling window | `py -3.12 -m unittest tests.test_v3_new_tasks -v` | факториальная рекурсия до 20000; отношение соседних значений = 20000 |

## Фаза 3

- №13: `95.106.135.150/255.255.255.0 → 95.106.135.0`; сумма октетов 336.
- Корпус: 125 перефразировок / 25 подтипов.
- Негативы: 16.
- E2E: №13/14/15/16/23, включая codegen-exec пяти кейсов.
- До фактического прогона и сверки всех ожидаемых ответов фаза 3 остаётся PARTIAL.

## Статус

- T1-targeted точных файлов S1/S2/S3: pending, SHA-проверенная материализация не завершена.
- T3 владельца: pending.
- T2 GitHub Actions: UNAVAILABLE (предыдущие runs #100/#111: runner_id=0, steps=[]), не PASS/FAIL кода.

## Результат владельца

```text
PENDING — полный вывод владельца не предоставлен.
```
