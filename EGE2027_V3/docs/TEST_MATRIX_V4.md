# Фаза 7 — матрица тестирования V4

Статус: **PARTIAL / pending-T1/T3**. Никакие 400 тестов не заявляются до инвентаризации и выполнения.

## Измеримый порог

`tools/test_inventory.py tests --minimum 400 --strict` считает только определения, которые соответствуют базовым правилам сбора unittest/pytest: функции верхнего уровня `test_*` и методы `test_*` в классах `Test*` либо наследниках `unittest.TestCase`. Вложенные функции и методы произвольных классов исключаются. Это AST-инвентаризация, не доказательство прохождения.

- exit 0: порог достигнут и синтаксические ошибки отсутствуют;
- exit 1: порог не достигнут;
- exit 2: ошибка чтения/кодировки/синтаксиса хотя бы одного тестового файла.

## Категории

| Категория | Минимум | Текущее доказательство |
|---|---:|---|
| Перефразировки | 100 | pending |
| Граничные случаи | 40 | pending |
| Негативы классификации | 40 | pending |
| Файловые фикстуры | 30 | pending |
| Codegen-exec | ≥1 на каждый supported подтип | pending |
| CLI smoke со stdin | ≥1 | pending |
| Собираемые AST test_* | 400 | pending inventory + run |

## Матрица подтипов

| Семейство | Модуль тестов | Независимый oracle | Codegen-exec | Статус |
|---|---|---|---|---|
| №1 graph mapping | test_task1_graph_mapping / test_task1_graph_input | verify_isomorphism | partial | helper_only |
| №3 relational | test_task3_relational | relation reference | pending | helper_only |
| №5 binary transform | test_task5_binary_transform | brute force | pending | helper_only |
| №6 turtle | test_task6_turtle_geometry | point-in-polygon | pending | helper_only |
| №12 Editor | test_task12_string_editor | trace simulator | partial | helper_only |
| №16 recurrence | test_recurrence_system | strategy cross-check | pending | helper_only |
| №17 sequence | test_task17_sequence_windows | brute force | pending | helper_only |
| №18 robot | test_task18_robot_grid | alternate DP/brute force | pending | helper_only |
| №19–21, 23, 25–27 | existing family modules | per-family | pending audit | partial/file_partial |

## Правило статуса

`supported` не присваивается на основании количества тестов. Для каждого подтипа отдельно требуются извлечение входных параметров, E2E, независимый oracle, codegen-exec и минимум три целевых теста. Фаза 7 не DONE до выполнения всех количественных порогов и сохранения реального вывода.
