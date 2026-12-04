# Evidence — S11 / codegen verification expansion

Статус: PARTIAL, verification=pending-T1-targeted + pending-T3.

## Изменения
В `tests/test_codegen_sanitizer.py` расширен набор с 6 до 11 тестовых методов:
- сохранение смешанной нумерации без переписывания;
- отказ для опасных builtins: open, eval, getattr, __import__, globals;
- отказ для dunder-атрибутов;
- отказ для неразрешённого стандартного импорта;
- несовпадение фактического и ожидаемого ответа generated artifact.

Сам sanitizer не менялся: тесты закрепляют границы уже реализованного AST allowlist. Это проверка собственных codegen-артефактов, а не гарантия изоляции произвольного кода.

## Целевая проверка

```powershell
cd EGE2027_V3
py -3.12 -m unittest tests.test_codegen_sanitizer -v
```

Ожидается 11 PASS. Фактический запуск не выполнен: exact-file import closure не был полностью материализован в Python-песочнице и SHA-1 Git blob не сверялся. Не заявлять T1 PASS.

## Остаток S11
- Прогнать тесты.
- Проверить codegen-exec для каждого supported подтипа.
- Независимые brute-force верификаторы и инварианты по всем семействам.
- Негативы sanitizer на все запрещённые узлы/вызовы.
