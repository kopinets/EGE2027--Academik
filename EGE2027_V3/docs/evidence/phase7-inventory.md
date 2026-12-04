# Evidence — S12 / AST test inventory scope correction

Статус: PARTIAL, verification=pending-T1-targeted + pending-T3.

## Изменения
- Инвентаризатор считает верхнеуровневые функции `test_*` и методы внутри pytest `Test*`/unittest `TestCase` классов.
- Вложенные функции и методы произвольных классов исключены, чтобы не завышать объём реально собираемых тестов.
- Добавлен тест на область сбора; всего 4 тестовых метода инвентаризатора.
- Матрица и T3_PACKET синхронизированы.

## Целевая проверка

```powershell
cd EGE2027_V3
py -3.12 -m unittest tests.test_test_inventory -v
py -3.12 tools/test_inventory.py tests --minimum 400 --strict
```

Ожидается 4 PASS для тестов инвентаризатора. Число общего тестового корпуса пока неизвестно. Запуск не выполнен, T1 не заявляется.

## Почему S12 PARTIAL
- Порог ≥400 не подтверждён.
- Категориальные квоты не подтверждены.
- Codegen-exec не закрыт для каждого supported подтипа.
- Полный набор и CLI stdin smoke не прогнаны.
