# Evidence — S11 / codegen verification

Статус: **TARGETED T1 PASS** для sanitizer и codegen-exec по всем каталогизированным helper_only задачам; полный T3 владельца остаётся PENDING.

## Exact-file materialization

Исходный HEAD: 3cf5ebdb0447835cfab048d2bfe65e88c34de60c.

Точные Git blob SHA-1 при материализации зависимостей до патча:
- ege2027/core.py: c8ff0a4f6a3bbf221e30613e9e97bfece04a1800 (24 617 байт);
- ege2027/codegen.py: abbfb1b6b601aa08dd388b32a7e339a1f9fa1cf4;
- tests/test_codegen_sanitizer.py: 17e1becceb67a193b585d9b43195a4898acf72c1;
- tests/__init__.py: e69de29bb2d1d6434b8b29ae775ad8c2e48c5391.

Локальный Git blob SHA-1 полного core.py совпал с tree/fetch SHA: **EXACT MATCH**.

## Изменения S11

- verify_code принимает input_files и разрешает чтение только из явной карты виртуальных текстовых файлов; физическая файловая система недоступна.
- Разрешены только режимы r/rt, кодировки UTF-8/UTF-8-SIG, предел набора — 100 файлов и 1 000 000 байт.
- Запись, неизвестные пути, open без виртуальной карты и передача open как значения блокируются.
- В allowlist добавлены только необходимые элементы для собственных шаблонов: with, del-оператор словаря и безопасный builtin format. Остальные опасные builtins/imports/dunder остаются запрещены.
- Исправлены два противоречивых ожидания sanitizer tests.

## Фактический targeted T1

Среда выполнения: **Python 3.13.5**. Интерпретатор Python 3.12 в текущей песочнице отсутствует; owner T3 на Python 3.12 остаётся обязательным.

- python -m unittest tests.test_codegen_sanitizer -v: **11 tests, 11 PASS, 0 failures, 0 errors**.
- python -m unittest tests.test_verify_code_inputs -v: **4 tests, 4 PASS, 0 failures, 0 errors**.
- python -m unittest tests.test_codegen_subtypes -v: **1 unittest, 9 subTest cases PASS** через verify_code.

| Номер | Проверенный артефакт | Вывод | Результат |
|---|---|---:|---|
| 1 | adjacency-matrix isomorphism | (0, 1) | PASS |
| 3 | relational join + aggregate | 35 | PASS |
| 5 | conditional binary suffix transform | 43 | PASS |
| 6 | turtle closed-square interior lattice points | 4 | PASS |
| 12 | String Editor, ordered replacements | bb | PASS |
| 16 | recurrence with rolling window | 5 | PASS |
| 17 | adjacent-window file helper with virtual read-only input | 2 6 2 | PASS |
| 18 | robot-grid min/max path sums | 7 8 | PASS |
| extra helper | legacy Turing transition-table runner (не засчитывается как самостоятельный решатель №12) | 0 | PASS |

Каталог на исходном HEAD содержит восемь helper_only номеров: №1, 3, 5, 6, 12, 16, 17, 18; статуса supported в каталоге нет. Для №12 отдельным решателем считается String Editor; Turing helper отмечен отдельно.

## Ограничения / pending

- Это targeted локальные прогоны, а не полный T3.
- Полный compileall, lint_stdlib.py, unittest discover, --selftest, --smoke, catalog и inventory ≥400 должен выполнить владелец на Python 3.12; его T3.log ещё не предоставлен.
- Не проверялись все входные формулировки ЕГЭ и все варианты извлечения условий; статусы каталога остаются helper_only.
- P2 Golden №16 не начинался.

Итоговый patched core.py в commit 9f4d6cd06bb2ba0b173c80aa67ecb89b0d78ff5d: Git blob SHA-1 413fb9d219e0b31374114d65c5a9cd6570a3c6ab, 23 481 байт. SHA локального Git object совпал с новым remote tree blob. Итоговые тестовые blobs: sanitizer ea96511ac4bbc459dec79c50739ba724703fceb6; virtual-input tests 2556eed5c6b6fb5d76e0032ff8c5cce64230d9dc.

Committed regression fixture module: `tests/test_codegen_subtypes.py`, Git blob SHA-1 `720c7d73857a5f3b3c2d94b5241ea2349f793aeb`. It contains nine `verify_code` subtests for eight catalogued `helper_only` numbers (№12 includes both String Editor and an additional legacy Turing helper).
