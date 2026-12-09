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

## Python check actually performed

Runtime: Python 3.13.5 on Linux. No complete checkout of the private repository
was available in the Python runtime, so the exact repository modules and test
suite were not imported or executed.

A standalone geometry check of the status-row/frame invariant was run using a
minimal implementation of the same widths and padding rules. This checks the
arithmetic of the proposed layout; it is not a test of the repository module.

```
width=64: frame=[64, 64, 64], status_inner=60
width=80: frame=[80, 80, 80], status_inner=76
width=100: frame=[100, 100, 100], status_inner=96
width=120: frame=[120, 120, 120], status_inner=116
width=140: frame=[140, 140, 140], status_inner=136
PYTHON_STATUS_FRAME_GEOMETRY: PASS
```

This verification does not establish that the committed full `ui.py` or
`test_ui_layer.py` compiles, nor that the actual project tests pass. No
full-file `py_compile`, `compileall`, `pytest`, guarded unittest, or
owner Python 3.12.10 T3 was executed after these changes.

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
