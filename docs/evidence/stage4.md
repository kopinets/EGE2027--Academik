# Этап 4 — вертикаль задания №1: классификация подтипов

Дата: 2026-12-05  
Ветка: v4

## Коммиты этапа

1. Код и тесты: 39b38819c9c81f4b781a718685e42da209b3b672
2. Исправление тестового assertion: e3053df7b485d15daf37cd36713df75fa2bfaa4a
3. Этот документационный коммит фиксирует evidence и обновляет корневой README.

## Диагноз

В \`EGE2027_V3/ege2027/engine.py\`, внутри \`_classify_subtype\`, ветка \`if weighted_markers or image_only\` задавала subtype, но далее код безусловно использовал \`graph_sections\`, \`has_csv_columns\` и \`has_edge_data\`. Эти переменные определялись только во вложенной ветке \`else\`. При weighted-matrix или image-only тексте Python поднимал \`UnboundLocalError\`.

Это подтверждённая причина двух ошибок этапа 0 T3:
- \`test_non_structured_graph_description_requests_edge_lists\`;
- \`test_engine_routes_weighted_task1_and_retains_task_ir\`.

## Решение

Классификация вынесена в \`EGE2027_V3/ege2027/task1_classifier.py\`. Модуль возвращает единый контракт:

\`(subtype, slots, features, confidence, missing)\`.

Код \`engine.py\` теперь передаёт нормализованный текст одному helper и присваивает весь результат одной операцией. Weighted/image branch завершает классификацию в helper и не обращается к локальным переменным несуществующей ветки.

Новая регрессионная матрица:
- weighted markers → \`weighted_graph_mapping\`;
- image-only → \`weighted_graph_mapping\` + запрос структурированных данных;
- два блока «Граф 1/2» → \`graph_edge_list_isomorphism\`;
- заголовки graph/from/to → CSV-режим;
- общий текст о графе без достаточной структуры → запрос недостающих данных;
- нерелевантный текст → subtype отсутствует.

Числовые ответы, алгоритмы поиска графового отображения, независимый verifier и ожидания существующих E2E-тестов не менялись.

## Изменённые файлы и anchors

- \`EGE2027_V3/ege2027/engine.py\`: импорт \`classify_task1_subtype\`; секция от \`if task_number == 1:\` до \`elif task_number == 2:\` заменена одним вызовом helper.
- \`EGE2027_V3/ege2027/task1_classifier.py\`: новый детерминированный helper.
- \`EGE2027_V3/tests/test_task1_classifier.py\`: шесть unit-тестов для weighted/image/edge-list/CSV/fallback/no-match.
- Вторая правка: ровно один тестовый анкор \`self.assertIsNone(...)[0]\` исправлен на \`self.assertIsNone(...[0])\`; assertion не ослаблен.

GitHub read-after-write подтвердил точное содержимое всех трёх файлов.

## K2 targeted-проверка

**Статус: PENDING / UNAVAILABLE на текущем шаге.**

Helper UTF-8 размером 2487 байт и test-файл размером 1842 байта укладываются в лимит 3000 байт. Git blob SHA:
- helper: \`4105e745b5c965043d6cdbe3bfa902e2ff42623f\`;
- tests: \`a729e1d1c0ef4151087aa23b37aae940ae9fb904\`.

Base64 chunks ещё не прошли per-chunk SHA-256 и сравнение восстановленного файла с Git blob SHA; тестовый запуск не выполнялся. Никакой PASS не заявляется. Полная интеграция engine.py также не переносилась из-за K2 cap. Продолжение независимых этапов не блокируется.

## Дельта failures/errors и остаток

Базовый полный owner T3 до stage0: 14 failures + 8 errors из 279 тестов.

- Stage4 targeted: PENDING — новые helper tests не запускались.
- Известные два engine error должны быть покрыты существующими E2E-тестами, но снижение errors пока не подтверждено исполнением.
- Полная дельта failures/errors: PENDING до свежего Python 3.12 owner T3/CI.
- Новые numeric assertions не добавлялись; прежние assertions не ослаблялись.
- Поддержка задания №1 не может быть помечена полностью подтверждённой до extraction + E2E + codegen-exec + независимой проверки + не менее трёх содержательных тестов на полной целевой среде.

Следующая вертикаль: задание №3 (реляционные таблицы) и файловый путь; далее — другие supported approved2027 подтипы.
