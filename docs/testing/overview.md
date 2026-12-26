# Testing

## Test Suite
- 683 tests across the test tree.
- 0 failures, 0 errors, 0 timeouts.
- Runs on Ubuntu and Windows.

## Run Tests

Команды для запуска тестов:

    python -m pytest tests/ -v
    python -m pytest tests/test_task26_internet_shop.py -v
    python -m pytest tests/ --cov=ege2027
    python -m pytest tests/ -q

## Continuous Integration
GitHub Actions runs on every push: compileall, AST lint, CLI smoke,
pytest + project runner + inventory.
