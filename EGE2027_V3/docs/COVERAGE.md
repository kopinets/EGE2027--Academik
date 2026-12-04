# COVERAGE — EGE2027 V4

Снимок источников: `2b06b51101792d531cf4a7ea37775b223cd12346`. Статус отражает фактически заявленный catalog; эта матрица не повышает подтипы автоматически.

| № | Catalog status | Известный вычислительный модуль / семейство | Подтверждённое в Order №10 | Следующее обязательное действие |
|---:|---|---|---|---|
| 1 | helper_only | graph_input.py, solvers_v4_tasks.py | W3 добавил извлечение явных двух списков рёбер/CSV и 5 E2E fixtures; T1 pending | Exact T1; 3 E2E + codegen; boundary/paraphrase; лишь затем supported |
| 2 | partial | solvers_v3.py | Статус partial сохранён | Подтиповая матрица и regression evidence |
| 3 | helper_only | task3_relational.py | Реляционное ядро сохранено | Извлечение схемы/ключей/условий; 3 E2E + codegen; T1 |
| 4 | partial | solvers_v3.py | Статус partial сохранён | Подтиповая матрица и regression evidence |
| 5 | helper_only | binary_transform.py | Параметризованное ядро сохранено | Извлечение прямого/обратного алгоритма; brute verifier; 3 E2E + codegen |
| 6 | helper_only | turtle_geometry.py | Симулятор и point-in-polygon сохранены | Извлечение команд, пересечения/границы, 3 E2E + codegen |
| 7 | partial | solvers_714.py | Статус partial сохранён | Подтиповая матрица и regression evidence |
| 8 | partial | solvers_v3.py | Статус partial сохранён | Подтиповая матрица и regression evidence |
| 9 | file_partial | solvers_v3.py, ioformats.py | Статус file_partial сохранён | Проверка листа/ячеек/формул/пустот и file fixtures |
| 10 | file_partial | solvers_v3.py | Статус file_partial сохранён | ODT/глава II/отдельное слово и file fixtures |
| 11 | partial | solvers_714.py | Статус partial сохранён | Подтиповая матрица и regression evidence |
| 12 | helper_only | string_editor.py; legacy Turing helper в solvers_v4_tasks.py | String Editor — целевой ЕГЭ №12; Turing helper не засчитывать как редактор | Извлечение ПОКА/ЗАМЕНИТЬ; 3 synthetic reference simulations + codegen |
| 13 | partial | solvers_v3.py | Старый E2E-якорь: 95.106.135.150/255.255.255.0 → 95.106.135.0; сумма 336 | Фаза 3: 125 paraphrases/25 подтипов, 16 negative, codegen |
| 14 | partial | solvers_714.py, core.py | Статус partial сохранён | I5 int/Fraction audit и подтиповая матрица |
| 15 | partial | solvers_v3.py | Статус partial сохранён | Подтиповая матрица и regression evidence |
| 16 | helper_only | recurrence_system.py, golden_recurrence.py | W2 добавил T1–T6 и 7 test methods; T1 pending | Шесть якорей, 3 стратегии, 2 codegen style, независимый verifier; затем extraction/E2E |
| 17 | helper_only | sequence_windows.py | Потоковое окно helper сохранено | Полный file pipeline для пар/троек, делимость, max/min; brute-force и E2E |
| 18 | helper_only | robot_grid.py | Min/max DP helper сохранён | Извлечение таблицы/стен; alternate DP-order verifier; E2E |
| 19 | partial | solvers_v3.py | Статус partial сохранён | Подтиповая матрица и regression evidence |
| 20 | partial | solvers_v3.py | Статус partial сохранён | Подтиповая матрица и regression evidence |
| 21 | partial | solvers_v3.py | Статус partial сохранён | Подтиповая матрица и regression evidence |
| 22 | file_partial | solvers_v3.py | Статус file_partial сохранён | Табличные связи/параллельное расписание и fixtures |
| 23 | partial | solvers_v3.py | Старые E2E fixtures существуют; полный корпус не подтверждён | Фаза 3: paraphrases, negative, codegen |
| 24 | file_partial | solvers_v3.py | Статус file_partial сохранён | File-based longest valid fragment tests |
| 25 | partial | solvers_v3.py | Статус partial сохранён | Маски, границы и независимый brute verifier |
| 26 | file_partial | solvers_v3.py | Статус file_partial сохранён | Журнал сервера: streaming и fixtures |
| 27 | file_partial | solvers_v3.py | Статус file_partial сохранён | Таблицы частиц/кластеров и независимый verifier |

## Promotion policy

`helper_only → supported` запрещён без извлечения параметров из текста/таблицы, минимум трёх E2E сценариев, codegen-exec и трёх тестов (base/boundary/paraphrase). На снимке `2b06b51101792d531cf4a7ea37775b223cd12346`: **supported = 0**. Для №1 веса и картинка намеренно остаются unsupported.
