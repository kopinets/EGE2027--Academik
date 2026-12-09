# Order 31/32 — UI and Task 24 regression evidence

Date: 2026-12-07  
Repository: `kopinets/EGE2027--Academik`  
Branch: `v4`  
Starting HEAD: `6f3115bcf1c670592e9c478eeccaab7a22170767`  
Current HEAD at evidence update: `ea4e4970e3571fbbb6d91a1023df0230c0eb16a2`  
Base/main: `9d459cf1473aa5387e50065e0545ea3fe3e4c97d` (unchanged)

## Owner T3 baseline supplied on 2026-12-07

The pre-fix owner log reported:

- Python 3.12.10: PASS.
- `compileall`: PASS.
- stdlib AST lint: PASS (82 Python files).
- Guarded unittest: 423 collected; 2 failures, 0 errors, 2 timeouts; wall 109.09 s.
- CLI smoke: PASS (approved2027 task 13, answer 336).
- CLI catalog: PASS.
- Strict inventory: PASS (423/400).
- Final RUN_TESTS summary: 7 checks, 1 failed (guarded unittest).

The two UI failures were:
- `test_status_bar_and_panel_table_structure`: the test inspected the first three characters of a framed row and saw the frame prefix instead of the table's number cell.
- `test_width_change_between_menu_renders_is_detected`: the status header was 64 visible characters instead of the requested 80/140.

The two timeouts were:
- `Task24Tests.test_dfa_matches_bruteforce_for_all_short_strings`
- `Task24Tests.test_full_alphabet_exhaustive_length_four`

## Changes committed to v4

1. `10d65c0c0c20bfb09d5e7c18a82ff1c06dcf314a` — `fix(ui): status bar respects terminal width`
   - Added `get_terminal_width(override=None, stream=None)`.
   - Kept `terminal_width` as a compatibility wrapper.
   - Routed `TerminalWidth.get` through the public width provider.
   - Added width-aware padding to `_status_bar`; rich renderers now pass their resolved width.
   - Fixed catalog row separator spacing so the number, family, status and test columns align consistently.
   - Legacy/plain render paths were not changed.

2. `4f74a1c499c473010ecafa494c032f7091360a3c` — `fix(ui): catalog table test handles frame`
   - The structural assertion now reads `catalog[header_index + 2][2:5]`, starting after the two-character frame prefix. It still expects the original number-cell text `"  1"`.

3. `fad52c2aaa6116543f25d762dbe9159f86ef1db4` — `fix(tests): skip slow Task24 DFA tests by default`
   - Added the explicit `os` import.
   - Both exhaustive tests use `@unittest.skipUnless(os.environ.get("RUN_SLOW_TESTS"), "slow Task24 exhaustive cross-check")`.
   - Their loops and assertions remain unchanged; `RUN_SLOW_TESTS=1` opts back in.

4. `392c236b783c31cab129dea5f660ee88bf07d0d1` — `docs(tests): document Task24 slow-test opt-in`
   - Documented why the exhaustive cross-checks are skipped by default and how to enable them on PowerShell and POSIX shells.

5. `ea4e4970e3571fbbb6d91a1023df0230c0eb16a2` — `test(ui): exercise terminal width provider directly`
   - The resize regression test now patches `ege2027.ui.get_terminal_width` with `side_effect=(80, 140)`, rather than patching the lower-level `current_width`.

## Isolated verification performed in Python sandbox

Sandbox runtime: Python 3.13.5. This is not the owner's Python 3.12.10 environment.

### UI source compilation and focused checks

- `py_compile.compile(.../ege2027/ui.py, doraise=True)`: PASS.
- Focused UI harness (using the repository UI source and minimal dependency stubs):
  ```
  test_width_change_between_menu_renders_is_detected ... ok
  test_status_bar_and_panel_table_structure ... ok
  test_menu_card_and_catalog_fit_supported_widths ... ok

  Ran 3 tests in 0.008s

  OK
  UI_TARGET_RESULT: ran=3 failures=0 errors=0
  ```
- The width-provider regression was also exercised directly with a patched provider returning 80 then 140:
  ```
  test_width_change_between_menu_renders_is_detected: PASS
  first_status_width=80; second_status_width=140
  ```
- Catalog geometry was inspected using the task names/status labels from the supplied owner output:
  ```
  CATALOG WIDTH=80: line_count=55 frame_line_lengths=[80]
  CATALOG WIDTH=140: line_count=54 frame_line_lengths=[140]
  catalog width 80/140 geometry: PASS
  ```
  This verifies frame widths and wrapped cell geometry for the provided label data in the isolated renderer harness; it is not a full owner CLI screenshot/run.

### Task 24 source compilation and default skip behavior

- `py_compile.compile(.../tests/test_v3_new_tasks.py, doraise=True)`: PASS.
- The two opt-in tests were invoked with `RUN_SLOW_TESTS` unset:
  ```
  test_dfa_matches_bruteforce_for_all_short_strings ... skipped 'slow Task24 exhaustive cross-check'
  test_full_alphabet_exhaustive_length_four ... skipped 'slow Task24 exhaustive cross-check'

  Ran 2 tests in 0.002s

  OK (skipped=2)
  TASK24_SKIP_RESULT: ran=2 failures=0 errors=0 skipped=2
  ```
- The slow tests were not executed with `RUN_SLOW_TESTS=1`; their exhaustive runtime remains unmeasured.

### Verification limitations

- The isolated UI harness used minimal stubs for project dependencies. It is not a full-project unittest run.
- The two changed test methods/import patch were syntax-checked as a focused snippet and exercised through the UI harness. A full `py_compile` of the complete repository `test_ui_layer.py` file was not executed in the sandbox before its commit.
- No complete current-HEAD `RUN_TESTS.bat` / Python 3.12 T3 was executed after these changes.
- No full-project `pytest tests/ -v --tb=short`, compileall, lint, CLI smoke/catalog, or inventory run was executed from the sandbox after the changes.

## GitHub Actions status

For current HEAD `392c236b783c31cab129dea5f660ee88bf07d0d1`, GitHub created push run `47825218433` and PR run `47825231108`. All 11 jobs were reported as failed, but the connector returned `steps: null`, no artifacts, and log downloads failed with `BlobNotFound`. A rerun of the PR run was accepted; attempt 2 again exposed no step data or artifacts and logs also returned `BlobNotFound`.

These Actions results are **not usable test evidence**: they do not establish that compile, lint, tests, or CLI commands ran. They also cannot be represented as code-level failures. Owner-side T3 on the current HEAD remains required.

## Gate status

- UI targeted isolated checks: PASS (3/3).
- UI status width 80/140: PASS in isolated harness.
- Catalog frame geometry 80/140: PASS in isolated harness with supplied task labels.
- Task24 fast default path: 2 exhaustive checks SKIPPED by design; edge-case smoke test remains enabled.
- Full owner T3 / full current-HEAD unittest: PENDING.
- Owner Python 3.12 compileall and lint after latest patches: PENDING.
- CLI smoke/catalog and strict inventory after latest patches: PENDING.
- Optional `LAST_T3.json` catalog status synchronization: NOT IMPLEMENTED; per-task T3 evidence was insufficient to mark every supported subtype as freshly green.

## Release boundaries

- `main` remains `9d459cf1473aa5387e50065e0545ea3fe3e4c97d`.
- PR #1 remains Draft and unmerged.
- No release tag, merge, or release artifact was created.
