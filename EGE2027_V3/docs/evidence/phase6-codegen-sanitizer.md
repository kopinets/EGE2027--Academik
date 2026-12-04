# Evidence — S11 / codegen sanitizer

Статус: PARTIAL, verification=pending-T1-targeted + pending-T3.

## Изменения

- `ege2027/codegen.py`: `sanitize_generated_code` удаляет нумерацию только если все непустые строки имеют единый numbered-line формат; дедентит блок; парсит и компилирует AST; применяет проектный AST allowlist.
- Неизвестные/запрещённые конструкции не «лечатся» автоматическим удалением, а отклоняются.
- `verify_generated_artifact` передаёт нормализованный код в имеющийся `verify_code`.
- `tests/test_codegen_sanitizer.py`: 6 тестов на нумерацию, отступы, forbidden import, dynamic execution, syntax error и пустой input.

## Проверка

```powershell
cd EGE2027_V3
py -3.12 -m unittest tests.test_codegen_sanitizer -v
```

Ожидается 6 PASS. Реальный запуск на точном checkout не выполнен: локальная SHA-проверенная материализация отсутствует. Поэтому S11 PARTIAL.

## Границы безопасности

Это валидатор шаблонов собственного codegen проекта, не песочница недоверенного пользовательского Python. Не использовать для запуска произвольного кода из условия.
