# Order 33 — final UI repair and regression audit

Date: 2026-12-07  
Repository: `kopinets/EGE2027--Academik`  
Branch: `v4`  
Code HEAD before documentation commits: `a5d8359e5a786371c979b562d47eac34950a931c`  
Main/base: `9d459cf1473aa5387e50065e0545ea3fe3e4c97d` (unchanged)

## Owner T3 supplied for Order 33

Owner summary identifies the run as 2026-12-07 18:03:

- Python 3.12.10: PASS.
- `compileall`: PASS.
- stdlib lint: FAIL, one unused import: `get_terminal_width` in `tests/test_ui_layer.py`.
- Guarded unittest: 423 tests; 2 FAIL, 0 ERROR, 0 TIMEOUT; wall 92.64 s.
- CLI smoke: PASS.
- CLI catalog: PASS.
- Strict test inventory: PASS (423/400).

The two failures were reported in:
- `ResponsiveLayoutTests.test_status_bar_and_panel_table_structure`
- `ResponsiveLayoutTests.test_width_change_between_menu_renders_is_detected`

## Code changes committed in Order 33

### `4c7aca085faa6f9820e3f67acdfb7291a1e05266`
Message: `fix(ui): place status header inside responsive frame`

File: `EGE2027_V3/ege2027/ui.py`

- The rich status header is now inserted as the first content row before `_frame()` in `render_menu()`, `render_rich()` and `render_catalog_rich()`.
- All three renderers now return a single frame; the status line is no longer emitted above/outside the frame.
- The status line is resolved to the inner frame width (`width - 4`).
- At minimum terminal width 64, the optional `карта:` label is omitted so the complete status header still fits the 60-character inner row.
- `_frame()` now explicitly checks the padded inner row against the width invariant before adding the frame borders.
- The existing interactive loop was audited: it measures `ui.terminal_width(options.width)` before each menu render and clears the screen when `menu_width_changed()` detects a different width. With no explicit `--width`, that path calls the live `get_terminal_width()` provider. No duplicate resize implementation was added.

### `a5d8359e5a786371c979b562d47eac34950a931c`
Message: `test(ui): verify status header within responsive frame`

File: `EGE2027_V3/tests/test_ui_layer.py`

- Removed the unused direct import of `get_terminal_width`; the test patches the function by target string, so the import was not required.
- The responsive layout test now verifies every line, including the status row, has the full frame width.
- Status-bar assertions now inspect the first interior row (`[1][2:-2]`) instead of assuming the status is outside the frame.
- ASCII checks now inspect the framed status row.
- Resize checks assert the outer widths (80, 140) and the corresponding inner status widths (76, 136).
- The earlier number-cell assertion remains `catalog[header_index + 2][2:5] == "  1"`; it skips the two-character frame prefix without weakening the expected cell text.

## Python sandbox verification actually performed

Runtime: Python 3.13.5 on Linux. This environment did not contain a checkout of the private repository; the checks below are explicit harnesses built from the fetched UI code and are not represented as a full project test run.

### Layout harness

```
test_catalog_number_cell_offset ... ok
test_status_row_inside_frame_and_compact ... ok
test_widths_menu_and_catalog ... ok

Ran 3 tests in 0.008s

OK
UI_LAYOUT_HARNESS: tests=3 failures=0 errors=0
```

Widths covered: 64, 80, 100, 120, 140 and the 200-request clamp to 140. Menu/catalog rows all had one uniform outer width; the status row was inside the border. Catalog number-cell offset passed.

### Resize provider harness

```
test_width_change_between_menu_renders_is_detected: PASS
width_sequence=80->140; frame_widths=80,140; status_inner_widths=76,136
```

### Text geometry sample

```
MENU WIDTH=64
┌──────────────────────────────────────────────────────────────┐
│ EGE2027 V4 · 4.0.0-dev · ЕГЭ-2027 · offline · Python 3.13    │
│ Главное меню                                                 │
...
line_lengths: [64] status_row_inside_frame: True

MENU WIDTH=140
┌──────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────────┐
│ EGE2027 V4 · 4.0.0-dev · карта: ЕГЭ-2027 · offline · Python 3.13                                                                         │
...
line_lengths: [140] status_row_inside_frame: True
```

### Syntax snippets and numeric boundary

```
COMPILE_CHANGED_UI_SNIPPETS: PASS
COMPILE_CHANGED_TEST_METHODS: PASS
COMPILE_FRAME_INSERTION_SNIPPET: PASS
FRACTION_TO_FLOAT_BOUNDARY: PASS (Fraction(3, 2) -> 1.5)
```

These are snippet-level checks, not `py_compile` of the complete repository files.

## P2 audit — no new failing evidence in the supplied T3

The supplied 18:03 owner summary lists only the two UI failures. P2 was not changed without a reproducible current failure. Source inspection also found:

- Weighted graph: header patterns accept optional task-number prefixes before the topology / distance-matrix / requested-edge labels.
- Executor №23: solver implementation and regression case remain present; the earlier 07:04 owner T3 excerpt reported the executor test passing.
- Parser corpus: current corpus is present with approved2027 and perspective map handling; the earlier full T3 excerpt reported parser corpus/E2E tests passing.
- String editor: `test_ordered_replacements` expects `"0"`, consistent with sequential ordered rules `00→1`, then `11→0`.
- ODS/numeric coercion: `to_finite_float` converts the numeric object directly with `float(raw)`, without `float(str(value))`; Python's `float(Fraction(3, 2))` returns 1.5.
- Golden recurrence: `_lru_warmed` and `lru_cache` are absent from `golden_recurrence.py`.
- Engine graph classification: `graph_sections` is absent from `engine.py`.
- CSV decimal-comma cases remain in `test_ioformats_v4.py`; the earlier full T3 excerpt reported these tests passing.

These are source audits / previously supplied run evidence, not fresh execution of the P2 test modules on the current HEAD.

## Remaining verification blockers

- Full Python 3.12.10 `py_compile`/compileall on the current HEAD: not run after these latest edits.
- Full `py -3.12 tools/lint_stdlib.py`: not run after the unused import removal.
- Exact project tests `pytest tests/test_ui_layer.py -v` / guarded runner on current HEAD: not run.
- Full current-HEAD unittest (423+, 0 FAIL / 0 ERROR / 0 TIMEOUT): not run.
- CLI smoke/catalog and strict inventory on current HEAD: not rerun after Order 33.
- Manual cmd.exe maximize/minimize test and owner screenshot: not performed in this Linux sandbox.
- Full owner RUN_TESTS/T3 log after the current HEAD: pending.

GitHub Actions runs for current HEAD exposed all jobs as failed with `steps: null` and no artifacts. Those records do not show whether commands ran and are not evidence of code-level test failures or passes.

## Release boundaries

- `main` remains `9d459cf1473aa5387e50065e0545ea3fe3e4c97d`.
- PR #1 remains Draft and unmerged.
- No tag, merge, or release artifact was created.


## Git ref recovery note

During evidence-file creation, the GitHub `create_file` call returned a 404
but was subsequently observed to have created one commit on the default
`main` ref: `142a701f1c2106cf52dd98aad4992ce190bb0a8e`. Its sole parent was
the required baseline `9d459cf1473aa5387e50065e0545ea3fe3e4c97d`, and its only
change was the new Order 33 evidence file. This was an accidental tool-side
default-branch write.

The `main` ref was immediately restored with a force-with-lease operation
requiring its observed SHA to be exactly `142a701f1c2106cf52dd98aad4992ce190bb0a8e`.
Post-recovery verification returned `main=9d459cf1473aa5387e50065e0545ea3fe3e4c97d`.
No application code was written to `main`; no merge was performed. The
evidence file itself is present on `v4`.
