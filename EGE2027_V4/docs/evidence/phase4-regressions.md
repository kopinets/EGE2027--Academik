# Evidence — S10 / фаза 4, regression fixtures

Статус: PARTIAL, verification=pending-T3.

## Изменения

- Добавлен `tests/test_phase4_spreadsheet_regressions.py`.
- Пять синтетических фикстур создают ODS/XLSX ZIP/XML прямо в тесте через stdlib.
- ODS: trailing empty columns и repeated rows; отказ при expansion свыше 1 000 000.
- XLSX: sharedStrings, inlineStr, formula + cached value, boolean, mergedCells, dimension.
- CSV: cp1251 и десятичная запятая в unambiguous semicolon-delimited input.
- TSV: UTF-16 BOM.
- Повреждённый ZIP: structured `status=error`, без traceback.

## Проверка

```powershell
cd EGE2027_V3
py -3.12 -m unittest tests.test_phase4_spreadsheet_regressions -v
```

Ожидается 5 PASS. Точный T1/T3 запуск не выполнен.

## Ограничения

- Файл `ioformats.py` уже содержит большую часть требуемых механизмов; в этом срезе не переписывался.
- Не выполнены полные property/round-trip тесты для всех ODS/XLSX комбинаций и все отношения workbook/sheet/table.
- S10 не DONE до целевого и полного тестового прогона и устранения всех FAIL.
