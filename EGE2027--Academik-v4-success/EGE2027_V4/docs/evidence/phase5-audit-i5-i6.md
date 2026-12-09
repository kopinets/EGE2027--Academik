# Evidence — S9 / аудит I5 и I6

Статус: PARTIAL, verification=pending-T3.

## Изменения

- Добавлен `tools/audit_numeric_recursion.py`.
- Добавлен `tests/test_numeric_recursion_audit.py` с четырьмя синтетическими тестами.
- AST-аудитор ищет:
  - оператор `/` (кандидат на float);
  - float literals и `float()`;
  - `setrecursionlimit` со значением выше 1000 или динамическим аргументом.
- Исходники не импортируются и не исполняются.

## Проверка

```powershell
cd EGE2027_V3
py -3.12 -m unittest tests.test_numeric_recursion_audit -v
py -3.12 tools/audit_numeric_recursion.py ege2027 tools --strict
```

Ожидается 4 PASS для тестов аудитора. Полный скан должен вывести все кандидаты; strict вернёт 1, если findings есть. Это не означает, что все findings являются дефектами: требуется ручная классификация и адресные исправления.

## Почему I5/I6 не закрыты

- Точный полный скан репозитория не выполнен.
- Не классифицированы все найденные деления.
- Не удалены все опасные recursion-limit вызовы.
- Не выполнен повторный scan после исправлений.
- Нет регрессионного прогона на точном checkout.

До завершения полного цикла audit → review → patch → tests → audit I5/I6 остаются PARTIAL.
