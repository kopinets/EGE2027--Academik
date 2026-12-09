# Этап 1 — нормативная фиксация трёх карт ЕГЭ

Дата: 2026-12-05  
Ветка: `v4`

## Коммиты этапа

- Кодовая карта/маршрутизация: `34442939f7c83c87f2fbc51327703fb6c96bcd1b`.
- Параметризация тестов: `37c6ea8a7c15a75d2749b9ce55d5468d38661f53`.

## Изменения

### Код
- `EGE2027_V3/ege2027/exam_map.py`: former `_BASE` сохранён как `TASKS_PERSPECTIVE`; default `TASKS_2027` исправлен на approved2027; legacy2026 построен на том же контенте 1–26 с отдельным двухстрочным контрактом №27; добавлен `perspective`.
- `EGE2027_V3/ege2027/engine.py`: detector, TaskIR subtype и solver routing для №10, 12, 13, 23 и 26 используют карту/solver_family. №26 approved возвращает unsupported, а не вызывает серверный лог.
- `EGE2027_V3/ege2027/catalog.py`: раздельные статусы approved, legacy и perspective.
- `EGE2027_V3/EGE2027.py`: CLI принимает `--exam approved2027|legacy2026|perspective|auto` (также `2027`); smoke переведён с perspective IPv4-10 на approved IPv4-13; FILE_TASKS — объединение входных форматов трёх карт.

### Тесты
- `test_exam_map.py`: три карты покрывают 1–27, проверяются семейства №10/12/13/23/26 и №27 answer contract.
- `test_final_fipi_numbering.py`: perspective-сценарии явно параметризованы `exam="perspective"`; добавлена проверка approved2027 для №10/12/13/23/26; default catalog assertions синхронизированы.
- `test_v4_parser_corpus.py` и `test_v4_parser_e2e.py`: явно используют `exam="approved2027"`.
- Ни один числовой assert не ослаблен. Переименование/перенос perspective-сценариев зафиксирован в `docs/TEST_DECISIONS.md`.

## Нормативный артефакт

`docs/EXAM_MAP_2027.md` содержит таблицу 1–27, три карты, источник/дату, формат №27 и границу между утверждённым КИМ и перспективной моделью ФИПИ.

DOCX не скачивался; SHA-256 DOCX не рассчитывался. В evidence не вносится неподтверждённый хеш.

## Самопроверка / K2

**Статус: UNAVAILABLE (не PASS и не FAIL).**

- Полные изменённые production-файлы больше лимита K2 в 3000 байт.
- Изменённые тестовые файлы также больше 3000 байт; перенос запрещён контрактом.
- В доступной песочнице Python 3.13.5, а целевая среда релиза — Python 3.12.
- Свежий owner T3.log после коммитов этапа 1 не предоставлен.
- GitHub read-after-write подтверждает точное содержимое всех 8 изменённых файлов; это проверка записи, не запуск тестов.

Поэтому полный/targeted unittest, compileall и CLI на Python 3.12 остаются PENDING. Существующий T3 до коммита этапа 0 содержит baseline 14 failures + 8 errors из 279 тестов. Дельта для stage1 **PENDING**; утверждать, что failures/errors не выросли, нельзя.

## Дельта failures/errors

- Baseline, известный до stage0: 14 failures, 8 errors.
- После stage1: неизвестно до нового T3/CI.
- Рост/снижение не заявляется; ни один старый тестовый результат не переименован в PASS.

## Остаток

- Получить owner T3/CI на Python 3.12.
- Проверить корректность всех трёх маршрутов и отсутствие регрессий на полном наборе.
- Далее этап 2: core/codegen/math/Golden ретроспектива; правила K4/K5 обязательны.
