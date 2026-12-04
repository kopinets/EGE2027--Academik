# Фаза 4 — hardening табличных форматов

## HEAD и статус
- Базовый HEAD перед изменением: f093998eab10971bbaeb81bdfe56ceeb1e150c6b.
- Изменения собраны в один commit: v4(phase4): harden spreadsheet formats and CI.
- Статус фазы: PARTIAL до полного регрессионного прогона на точном HEAD.

## Изменения
- ege2027/ioformats.py: числовой разбор переведён на int/Fraction, float-путь удалён; пустые ячейки представлены None.
- XLSX: sharedStrings/inlineStr; типы s, str, b, e, n, d; кэш v и формула f сохраняются раздельно; merged ranges — верхняя левая ячейка + None для остальных; размер фактических данных отделён от dimension; метаданные Excel-таблиц сохраняются из table parts; лимит фактической области 1 000 000 ячеек.
- ODS: точные значения; boolean/date/time; повторы строк и столбцов с ограничением; пустые хвостовые повторы обрезаются до расширения.
- CSV/TSV/TXT: UTF-8-SIG, UTF-16 BOM, CP1251; sniffing , ; TAB |; десятичная запятая конвертируется только при не-comma delimiter и не трёх цифрах дробной части; пустые поля становятся None.
- read_workbook_safe() возвращает status=error с диагностикой вместо traceback; read_workbook() сохраняет совместимый интерфейс исключения ValueError.
- CI: валидные GitHub-hosted labels; workflow_dispatch; timeout 20 минут во всех трёх независимых jobs; concurrency.cancel-in-progress; логи lint/tests/smoke загружаются if: always().

## T1 — локальная изолированная проверка
- Полный checkout ветки через контейнер не материализован: DNS для GitHub и прямое HTTPS-подключение к GitHub недоступны. Полный T1 UNAVAILABLE.
- Изолированно подготовлены ioformats.py и новый tests/test_ioformats_v4.py.
- python -m py_compile по двум файлам: PASS.
- AST parse двух файлов: PASS.
- unittest discover -p test_ioformats_v4.py: 9 tests, PASS.
- Набор покрывает CP1251/semicolon, decimal comma и неоднозначное 1,234, CSV comma delimiter, sharedStrings/inlineStr, boolean/error/numeric XLSX cells, cached formula and formula map, merged cells, dimension-vs-actual extent, ODS repeated empty tails, ODS repeated-cell cap, damaged archives.
- Полный набор 140+9 тестов, repo lint, CLI smoke и задачи 9/22/27 на реальном репозитории в этой среде не исполнялись: source tree не доступен локально целиком.

## Исправленные тестовые итерации
- Первая итерация тестов выявила два дефекта: CP1251 ошибочно декодировался как UTF-16 без BOM; ODS boolean читал office:value вместо office:boolean-value. Оба исправлены.
- После исправлений повторный запуск: 9/9 PASS. Финальное дерево не содержит красных результатов в доступном изолированном наборе.

## Проверки pending
- Полный unittest: PENDING — нет локального checkout.
- Полный lint: PENDING — нет локального checkout.
- CLI smoke/catalog: PENDING — нет локального checkout.
- T2 GitHub Actions: pending до запуска jobs на обновлённом HEAD; runner availability не гарантируется.
- T3 Windows 10 / Python 3.12: pending — локальный вывод владельца не получен.

## Ограничения
- XLSX формулы не пересчитываются: используется только закэшированное значение v.
- ODS повторное расширение ограничено 1 000 000 ячеек на лист; при превышении возвращается error.
- Связь между несколькими Excel-таблицами не выводится автоматически; требуется явное описание в условии.
- Значения CSV вида 1,234 остаются строками, поскольку локаль и смысл разделителя неоднозначны.
