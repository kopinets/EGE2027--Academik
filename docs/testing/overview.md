# Тестирование

## Сводка релизной проверки

- Инвентарь тестов: **683**.
- Последняя зафиксированная проверка: 681 passed, 2 skipped; ошибки и тайм-ауты отсутствовали.
- Платформы CI: Ubuntu и Windows.

!!! success "Inventory gate"
    `test_inventory.py` проверяет тестовый инвентарь. В релизе №67 подтверждено **683 записи**,
    при минимальном пороге CI 480. Инвентарь и число успешно пройденных pytest-тестов — разные метрики.

## Запуск локально

=== "Windows"

    <div class="term" data-title="cmd · EGE2027_V4" markdown="1">

    <span class="dots"></span>

    ```cmd
    py -3.12 -m pytest -q tests
    py -3.12 tools\test_runner.py
    py -3.12 tools\test_inventory.py tests --minimum 480 --strict
    ```

    </div>

=== "Ubuntu"

    <div class="term" data-title="bash · EGE2027_V4" markdown="1">

    <span class="dots"></span>

    ```bash
    python3.12 -m pytest -q tests
    python3.12 tools/test_runner.py
    python3.12 tools/test_inventory.py tests --minimum 480 --strict
    ```

    </div>

Команды запускаются из `EGE2027_V4/`.

## Что запускает CI

Основной workflow `.github/workflows/ci.yml` выполняет:

1. `compileall` и AST lint.
2. Pytest, project runner и test inventory на Ubuntu и Windows.
3. CLI smoke на Ubuntu и Windows.

!!! note "Локальная и CI-среда"
    Для точного сравнения результатов используй Python 3.12 и запускай команды из каталога
    приложения. Не изменяй порог inventory без отдельного решения по тестовому покрытию.
