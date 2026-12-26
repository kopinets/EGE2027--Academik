# Phase 1 — CI и гигиена: DONE

Дата: 2026-12-04.

## Итог

T2: PASS. GitHub Actions run #9 завершён с conclusion=success на commit 194989486bca60a690b3d842f408a00008743215.

Run: https://github.com/kopinets/EGE2027--Academik/actions/runs/47206674989

## Jobs

| Job | Среда | Тестов | Время unittest | Итог |
|---|---|---:|---:|---|
| lint | Ubuntu, Python 3.12 | — | — | success |
| smoke | Ubuntu, Python 3.12 | — | — | success |
| smoke | Windows, Python 3.12 | — | — | success |
| tests | Ubuntu, Python 3.10 | 83 | 2.932 s | success |
| tests | Ubuntu, Python 3.11 | 83 | 2.021 s | success |
| tests | Ubuntu, Python 3.12 | 83 | 1.999 s | success |
| tests | Ubuntu, Python 3.13 | 83 | 1.600 s | success |
| tests | Windows, Python 3.10 | 83 | 2.372 s | success |
| tests | Windows, Python 3.11 | 83 | 2.211 s | success |
| tests | Windows, Python 3.12 | 83 | 2.466 s | success |
| tests | Windows, Python 3.13 | 83 | 1.896 s | success |

В тестовой job для каждой из восьми комбинаций выполнены:
- python -m compileall -q .
- python -m unittest discover -s tests -v
- python EGE2027.py --selftest

Smoke jobs выполнили:
- --smoke
- catalog
- CLI solve №13
- интерактивный stdin сценарий с пунктом меню 1, номером задачи, строкой КОНЕЦ, возвратом в меню и выходом.

## Реальные исправления после FAIL

Первый независимый CI run #7 завершился FAIL на 11 замечаниях AST lint. Импорты удалены, исходный lint повторно пройден.

В run #8 обнаружились два smoke-дефекта:
1. Windows консоль/runner использовал cp1252, --smoke падал с UnicodeEncodeError на символе №.
2. Интерактивный stdin smoke подавал последовательность без пункта меню 1 и без корректного возврата в меню.

Исправления:
- стандартные потоки CLI reconfigure в UTF-8;
- workflow задаёт PYTHONUTF8=1 и PYTHONIOENCODING=utf-8;
- stdin smoke подаёт полную последовательность меню.

После исправлений run #9 на указанном commit полностью зелёный.

## T1 — недоступно

Попытка получить ветку из контейнерной среды через GitHub HTTPS завершилась:
Could not resolve host: github.com.

GitHub-файлы не доступны как локальная рабочая копия контейнера; поэтому T1 не выдаётся за выполненный. T2 — реальное исполнение GitHub Actions с теми же исходниками и матрицей среды — PASS.

## Test artifacts

Все 8 файлов logs-tests.txt выгружены через actions/upload-artifact@v4:
- logs-tests-ubuntu-latest-py3.10
- logs-tests-ubuntu-latest-py3.11
- logs-tests-ubuntu-latest-py3.12
- logs-tests-ubuntu-latest-py3.13
- logs-tests-windows-latest-py3.10
- logs-tests-windows-latest-py3.11
- logs-tests-windows-latest-py3.12
- logs-tests-windows-latest-py3.13

Артефакты run #9 доступны до 2026-12-17; полный список ID — в Actions run artifacts endpoint.

## Вывод

Phase 1 закрыта: lint PASS, все 8 matrix test jobs PASS (83 теста каждый), оба smoke jobs PASS. В T1 остаётся ограничение контейнерного сетевого доступа; T2 покрывает исполняемые проверки на требуемых версиях Python и ОС.
