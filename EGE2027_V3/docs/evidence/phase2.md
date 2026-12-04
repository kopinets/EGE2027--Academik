# Phase 2 — ядро надёжности: DONE

Дата фиксации: 2026-12-04.
Проверяемый commit: \`3584cb5593b7d9578189df0d98f0f2d1f33ce5b8\`.
Ветка: \`v4\`.

## Исполняемое доказательство T2

GitHub Actions run #27: https://github.com/kopinets/EGE2027--Academik/actions/runs/47213646542

Итог run: \`conclusion=success\`.

| Проверка | Среда | Итог |
|---|---|---|
| AST lint | Ubuntu / Python 3.12 | PASS |
| CLI smoke | Ubuntu / Python 3.12 | PASS |
| CLI smoke | Windows / Python 3.12 | PASS |
| Unit suite | Ubuntu / Python 3.10 | 106 tests, PASS, 74.608 s |
| Unit suite | Ubuntu / Python 3.11 | 106 tests, PASS, 90.742 s |
| Unit suite | Ubuntu / Python 3.12 | 106 tests, PASS, 104.304 s |
| Unit suite | Ubuntu / Python 3.13 | 106 tests, PASS, 80.014 s |
| Unit suite | Windows / Python 3.10 | 106 tests, PASS, 139.473 s |
| Unit suite | Windows / Python 3.11 | 106 tests, PASS, 165.509 s |
| Unit suite | Windows / Python 3.12 | 106 tests, PASS, 165.220 s |
| Unit suite | Windows / Python 3.13 | 106 tests, PASS, 176.091 s |

Каждая из восьми test jobs выполнила:
- \`python -m compileall -q .\`;
- \`python -m unittest discover -s tests -v\`;
- \`python EGE2027.py --selftest\`.

Smoke jobs выполнили \`--smoke\`, \`catalog\`, CLI-решение №13 и интерактивный stdin-сценарий. Все завершились успешно.

В наборе 106 тестов: 83 унаследованных теста V3 и 23 добавленных теста ядра/стратегий (\`test_v4_core.py\` — 15, \`test_v4_strategies.py\` — 8).

## Реализовано

### Проверка учебного кода

- AST allowlist проверяет собственный генерируемый код до запуска.
- Запрещены опасные имена \`open/exec/eval/compile/__import__/input/getattr/setattr/globals/locals/vars\` и dunder-доступ к атрибутам.
- Импорты ограничены стандартными модулями: \`math\`, \`fractions\`, \`functools\`, \`itertools\`, \`collections\`, \`sys\`.
- Код проверяется в отдельном процессе \`sys.executable -I -S\`; timeout ограничен 10 секундами.
- Исходный текст передаётся дочернему процессу как UTF-8 Base64; stdout/stderr дочернего процесса явно переведены в UTF-8. Это закрывает воспроизведённую регрессию Windows cp1252.
- Лимит 1 MiB применяется к суммарному stdout + stderr, а не отдельно к каждому потоку.
- stdout сравнивается с ожидаемым ответом; несовпадение, timeout, превышение лимита или ошибка процесса дают отрицательную проверку.

Это регрессионный verifier для **собственного кода проекта**, а не полноценная ОС-песочница для произвольного недоверенного кода. Запускать через него сторонние пользовательские программы нельзя.

### Точная арифметика и модель

- Добавлен \`safe_fraction_expression()\` с вычислением через \`Fraction\`; float-литералы не принимаются.
- Добавлен \`floor_exact()\` на базе \`math.floor\`, включая корректную целую часть отрицательных рациональных значений.
- \`Solution\` расширен полями \`why_algorithm\`, \`checks\`, \`code_verified\`; статусы нормализованы через \`SolutionStatus\`.
- Решатели фиксируют результат проверки учебного кода; несовпадение переводит результат в \`error\`.
- Веса DAG обрабатываются через \`Fraction\`; расчёт времён процессов переведён на топологический проход без глубокой рекурсии; шаблон учебного кода №10 самодостаточен.

### Стратегии рекуррентных вычислений

Добавлен \`ege2027/strategies.py\`:
- \`compute_bottom_up_window()\` — оконная динамика снизу вверх;
- \`compute_lru_warmed()\` — \`lru_cache\` с прогревом циклом по возрастающим аргументам;
- \`analytical_multiplicative_ratio()\` — точное сокращение произведения для F(a)/F(b) внутри класса вычетов шага;
- \`compare_recurrence_strategies()\` — перекрёстная проверка двух вычислений с исключением при расхождении.

Графовая модель системы функций F→G→H и интеграция этих стратегий в полноценный решатель №16 остаются частью Phase 5, как указано в плане.

## История FAIL и исправлений

FAIL не скрывались; для каждого был создан исправляющий commit и повторный run.

1. На первом run Phase 2 два теста выявили неполный AST allowlist: отсутствовали \`ast.Raise\` для адресных ошибок DAG и \`bytearray\` для решателя №25. Allowlist/builtins и регрессионные тесты исправлены.
2. Run #21 выявил Windows cp1252 в канале subprocess: сначала входной код передан через Base64 UTF-8, затем отдельно исправлена кодировка stdout/stderr дочернего процесса. Повторный run #23 прошёл все 8 сочетаний ОС/Python на 97 тестах.
3. Run #25 после добавления recurrence strategies прошёл все 8 сочетаний на 105 тестах.
4. Финальный run #27 после ограничения общего объёма stdout+stderr прошёл все 8 сочетаний на 106 тестах.

## Коммиты Phase 2

- \`52caa18675f5468c13184af1187bbe7fc7d2fe66\` — AST/subprocess verifier, Fraction, Solution.
- \`5d524bde94557d5cd684f5207c57add69a7edf8f\` — разрешение \`raise\` в учебных фрагментах.
- \`6428a8486dd75f38d83123eb81613853d7adb295\` — \`bytearray\` для стандартных алгоритмов перебора.
- \`82bca18d8f6a844aae79597d9ac98f68df7d8a55\` — передача исходника subprocess через UTF-8 Base64.
- \`48000fdbc66783901ebc3b75fecc0a2cb93ecac1\` — UTF-8 stdout/stderr дочернего процесса.
- \`dc14c4c1334c444e39d0d85581708b35c43be591\` — модуль стратегий точной рекуррентности.
- \`3584cb5593b7d9578189df0d98f0f2d1f33ce5b8\` — общий лимит stdout+stderr.

## T1 и T3

- T1: UNAVAILABLE. В контейнерной среде GitHub HTTPS недоступен (\`Could not resolve host: github.com\`), поэтому локальное исполнение дерева ветки не заявляется.
- T2: PASS. Полная GitHub Actions matrix на указанном commit завершилась успешно.
- T3: локальный прогон владельцем остаётся дополнительной проверкой. Команды приведены в конце отчёта.

## Вывод

Phase 2 закрыта по T2: compileall/lint, 106 тестов на Python 3.10–3.13 под Ubuntu и Windows, selftest и CLI smoke — PASS. Ограничения перечислены выше; это не утверждение о полной реализации задачи №16 или о безопасности выполнения произвольного кода.
