# Решения по тестовым контрактам

## D15 — последовательные правила строкового редактора

Тест использует исходную строку `0000` и упорядоченные правила `00 → 1`, затем `11 → 0`.

Каждое правило выполняется внутри собственного цикла «ПОКА нашлось»: первое правило применяется до отсутствия `00`, после чего второе — до отсутствия `11`. Для указанного примера первое правило превращает `0000` в `11`, а второе — `11` в `0`. Поэтому правильный итог — `0`, а не `11`.

Production-решатель не менялся. Исправлено только ожидание теста; независимая трассовая проверка `verify_editor_run` сохранена. Проверка сгенерированного кода выполняется через `core.verify_code`.

## D32 — Task 24 exhaustive DFA cross-checks

`test_dfa_matches_bruteforce_for_all_short_strings` and
`test_full_alphabet_exhaustive_length_four` are exhaustive cross-checks between
the DFA solver and a brute-force oracle. The owner T3 guard measured both over
the per-test 25-second timeout, so they are excluded from the default guarded
suite rather than weakening their assertions or deleting coverage.

The tests remain available unchanged behind `RUN_SLOW_TESTS=1`. On Windows
PowerShell, run:

```powershell
$env:RUN_SLOW_TESTS = "1"
py -3.12 -m unittest tests.test_v3_new_tasks.Task24Tests -v
```

In a POSIX shell, run:

```sh
RUN_SLOW_TESTS=1 python -m unittest tests.test_v3_new_tasks.Task24Tests -v
```

The ordinary suite skips these two tests with the reason
`slow Task24 exhaustive cross-check`. `test_edge_cases` remains in the default
suite and continues to exercise the fast Task 24 smoke cases.


## D33 — status header is part of the responsive frame

The rich status header is the first content row inside the same frame as the menu,
solution card, or catalog. Its visible width is exactly the frame's inner width
(`terminal_width - 4`). The frame builder pads each content row and checks that
the resulting visible width matches that inner width before emitting the borders.

At the minimum terminal width (64 columns), the optional `карта:` label is omitted
from the status header so the remaining version, exam map, offline flag and Python
version fit the 60-column inner row. At wider widths the full label is retained.

Structural UI tests inspect the status row inside the frame and assert all visible
frame lines have one exact width. The catalog first-number-cell assertion slices
past the external two-character frame prefix; its expected cell remains unchanged.
