# Evidence — S12 / inventory and test matrix

Статус: PARTIAL, verification=pending-T1-targeted + pending-T3.

## Изменения
- `tools/test_inventory.py`: AST-подсчёт определений `test_*`, детализация по файлам, strict threshold.
- `tests/test_test_inventory.py`: 3 теста инвентаризатора.
- `docs/TEST_MATRIX_V4.md`: количественные пороги и матрица подтипов.
- `solves.log`: только pending cases; неподтверждённые ответы не выдаются за успешные прогоны.
- T3_PACKET дополнен командами inventory.

## Проверка

```powershell
cd EGE2027_V3
py -3.12 -m unittest tests.test_test_inventory -v
py -3.12 tools/test_inventory.py tests --minimum 400 --strict
```

Ожидается 3 PASS для тестов инвентаризатора. Inventory возвращает 0 только при ≥400 определениях и отсутствии синтаксических ошибок; иначе strict exit 1 или 2. Реальный запуск не выполнен, фактическое количество тестов не заявляется.

## Почему S12 PARTIAL
- Порог ≥400 не подтверждён.
- Категориальные квоты не подтверждены.
- Codegen-exec не закрыт для каждого поддержанного подтипа.
- Полный набор и CLI stdin smoke не прогнаны.
