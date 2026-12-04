# Единый пакет T3 — EGE2027 V4

Статус: **PENDING-T3**. Запускать из каталога `EGE2027_V3`.

```powershell
cd EGE2027_V3
py -3.12 -m compileall -q .
py -3.12 tools/lint_stdlib.py
py -3.12 -m unittest discover -s tests -v
py -3.12 EGE2027.py --selftest
py -3.12 EGE2027.py --smoke
py -3.12 EGE2027.py catalog
```

Сохранить полный stdout/stderr и exit codes; любой ненулевой код — FAIL.

| Срез | Команда | Ожидается |
|---|---|---|
| S1 №3 | `py -3.12 -m unittest tests.test_task3_relational -v` | 4 PASS; codegen=25; verifier=True |
| S2 №5 | `py -3.12 -m unittest tests.test_task5_binary_transform -v` | 4 синтетических PASS; ответы 13/26; preimages 6/7 |
| S3 №6 | `py -3.12 -m unittest tests.test_task6_turtle_geometry -v` | 4 PASS; прямоугольник 4×3 → 6; квадрат 2×2 → 1 |
| S4 №16 | `py -3.12 -m unittest tests.test_recurrence_system -v` | 6 синтетических PASS; F→G→H, база только у H, несколько баз, Fraction/floor, full/window/analytic cross-check |
| S5 №17 | `py -3.12 -m unittest tests.test_task17_sequence_windows -v` | 4 PASS; пары/тройки, отрицательные значения, файловый ввод, brute verifier |
| S6 №18 | `py -3.12 -m unittest tests.test_task18_robot_grid -v` | 4 PASS; min/max/count, внутренняя стена, недостижимый финиш, generated code |
| S7 №1 | `py -3.12 -m unittest tests.test_task1_graph_input -v` | 4 PASS; текстовые пары, CSV, изоморфизм, malformed/loop rejection |
| S8 №12 Editor | `py -3.12 -m unittest tests.test_task12_string_editor -v` | 4 PASS; ordered replacements, parser, codegen, лимиты |
| №1 core | `py -3.12 -m unittest tests.test_task1_graph_mapping -v` | 4 PASS |
| №12 legacy Turing | `py -3.12 -m unittest tests.test_task12_turing -v` | 5 PASS; не №12 ЕГЭ |
| №16 rolling window | `py -3.12 -m unittest tests.test_v3_new_tasks -v` | F(20000)/F(19999)=20000 |

Фаза 3 остаётся PARTIAL до корпуса 125/25, 16 негативов, E2E №13/14/15/16/23 и codegen-exec пяти кейсов. Якорь №13: 95.106.135.150/255.255.255.0 → 95.106.135.0; сумма октетов 336.

T1 exact-files: pending. T3 owner: pending. T2 Actions: UNAVAILABLE (runs #100/#111: runner_id=0, steps=[]).

## Результат владельца
```text
PENDING — полный вывод владельца не предоставлен.
```
