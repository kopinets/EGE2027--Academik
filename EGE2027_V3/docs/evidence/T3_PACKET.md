# Единый пакет T3 — EGE2027 V4

Статус: **PENDING-T3**. Запускать из каталога `EGE2027_V3`.

```powershell
cd EGE2027_V3
py -3.12 -m compileall -q .
py -3.12 tools/lint_stdlib.py
py -3.12 -m unittest discover -s tests -v
py -3.12 EGE2027.py --selftest
py -3.12 EGE2027.py --smoke
py -3.12 EGE2027.py catalog
py -3.12 tools/test_inventory.py tests --minimum 400 --strict
```

Сохранить полный stdout/stderr и exit codes; ненулевой код — FAIL, кроме inventory exit 1 (порог не достигнут) и exit 2 (ошибка чтения/кодировки/синтаксиса).

| Срез | Команда | Ожидается |
|---|---|---|
| S1 №3 | `py -3.12 -m unittest tests.test_task3_relational -v` | 4 PASS; codegen=25; verifier=True |
| S2 №5 | `py -3.12 -m unittest tests.test_task5_binary_transform -v` | 4 PASS; synthetic answers 13/26; preimages 6/7 |
| S3 №6 | `py -3.12 -m unittest tests.test_task6_turtle_geometry -v` | 4 PASS; rectangle 4×3 → 6; square 2×2 → 1 |
| S4 №16 | `py -3.12 -m unittest tests.test_recurrence_system -v` | 6 PASS; F→G→H, multiple bases, Fraction/floor, strategies |
| S5 №17 | `py -3.12 -m unittest tests.test_task17_sequence_windows -v` | 4 PASS; pairs/triples, file, brute verifier |
| S6 №18 | `py -3.12 -m unittest tests.test_task18_robot_grid -v` | 4 PASS; min/max/count, walls, unreachable finish, codegen |
| S7 №1 | `py -3.12 -m unittest tests.test_task1_graph_input -v` | 4 PASS; text, CSV, isomorphism, negatives |
| S8 №12 Editor | `py -3.12 -m unittest tests.test_task12_string_editor -v` | 4 PASS; replacements, parser, codegen, limits |
| S9 audit | `py -3.12 -m unittest tests.test_numeric_recursion_audit -v` | 4 PASS; AST findings |
| S10 files | `py -3.12 -m unittest tests.test_phase4_spreadsheet_regressions -v` | 5 PASS; ODS/XLSX/CSV fixtures |
| S11 codegen | `py -3.12 -m unittest tests.test_codegen_sanitizer tests.test_verify_code_inputs tests.test_codegen_subtypes -v` | 11 sanitizer PASS + 4 virtual-file PASS + 9 codegen subtests PASS |
| S12 inventory | `py -3.12 -m unittest tests.test_test_inventory -v` | 4 PASS; collected scope, ignored files, syntax errors |
| S12 threshold | `py -3.12 tools/test_inventory.py tests --minimum 400 --strict` | TOTAL ≥400; exit 0 only at threshold |

## Targeted T1 — 2026-12-04
S12 materialization in Python: exact Git blob SHA-1 matches for:
- `tests/test_test_inventory.py`: `6b54fd0f85dc02d5dafe9ee000a807cc93d3ea81`
- `tools/test_inventory.py`: `aca114e013fdc0d4fe6aab85fb6df7e3898a3a73`
- `tests/__init__.py`: `e69de29bb2d1d6434b8b29ae775ad8c2e48c5391`

Actual command: `python -m unittest tests.test_test_inventory` — **4 tests, 4 PASS, 0 failures, 0 errors**.
This proves only the targeted inventory test module. Full project inventory ≥400 is still pending. S11 exact-file closure and sanitizer run remain pending; do not infer S11 PASS from expected outcomes.

Фаза 3 остаётся PARTIAL до корпуса 125 paraphrases/25 subtypes, 16 negatives, E2E №13/14/15/16/23 и codegen-exec пяти кейсов. Якорь №13: 95.106.135.150/255.255.255.0 → 95.106.135.0; сумма октетов 336.

S11 targeted T1: original core.py at parent HEAD had SHA c8ff0a4f6a3bbf221e30613e9e97bfece04a1800; final patched core.py at commit 9f4d6cd06bb2ba0b173c80aa67ecb89b0d78ff5d has SHA 413fb9d219e0b31374114d65c5a9cd6570a3c6ab (local Git object exact match). Python 3.13.5 local run produced 11/11 sanitizer PASS, 4/4 virtual-file PASS and 9/9 verify_code fixture subtests PASS (tests.test_codegen_subtypes). verify_code passed 9 generated artifacts across all eight catalogued helper_only numbers (№1,3,5,6,12,16,17,18); №12 String Editor is the task solver, legacy Turing helper is additional only. Owner's Python 3.12 full T3 remains pending.
T3 owner: pending full package. T2 Actions: UNAVAILABLE (runs #100/#111: runner_id=0, steps=[]).

## Результат владельца
```text
PENDING — полный вывод владельца не предоставлен.
```

### S11 targeted verify_code coverage (Python 3.13.5)

| № | Артефакт | Результат |
|---:|---|---|
| 1 | adjacency-matrix isomorphism | PASS |
| 3 | relational join + aggregate | PASS |
| 5 | conditional binary suffix transform | PASS |
| 6 | turtle interior lattice points | PASS |
| 12 | String Editor | PASS |
| 16 | rolling-window recurrence | PASS |
| 17 | adjacent-window file helper using virtual read-only input | PASS |
| 18 | robot grid min/max path sums | PASS |
| extra | Turing transition-table helper; not counted as task №12 solver | PASS |

Итого: 9/9 generated artifacts PASS; отдельные защитные проверки виртуального read-only ввода: 4/4 PASS. Каталог на исходном HEAD: 8 helper_only, 0 supported. Полный owner T3 / Python 3.12 / inventory ≥400 остаются pending.


## Order №10 — W1/W2/W3 status

- W1: Windows runner and initial bundle added in commit `c0b2603`; Windows execution pending T3.
- W2 Golden №16: six anchors and seven unittest methods committed in `7f8de11`; T1-targeted pending exact closure; no PASS asserted.
- W3 №1: engine routing, text/CSV graph extraction, five E2E tests committed in `2b06b51`; T1-targeted pending; no catalog promotion.
- Checkout bundle snapshot head: `2b06b51101792d531cf4a7ea37775b223cd12346`; seven blobs present; incomplete; see `tools/checkout_bundle.json`.
- Full T3 / Python 3.12 and inventory ≥400 remain pending.


### W3 / №3 — committed, T1-targeted pending (snapshot 59cb6fa7b75f19bfa7c8af2ce9c1fbfd60a24b6b)
- Added `task3_pipeline.py` and engine routing for named two-table text blocks.
- Extracts table headers/rows, explicit JOIN equality, aggregate, optional filter and grouping.
- Runs existing relational join core, independent double-loop verification, then `verify_code`.
- Added 5 E2E tests: basic sum, paraphrase with filter/min, grouped max, missing JOIN negative, empty-join boundary.
- Targeted exact-closure unittest has not run yet; do not mark PASS or promote catalog.
