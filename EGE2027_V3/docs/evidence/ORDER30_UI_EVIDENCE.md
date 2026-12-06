# Order 30 — UI refactor and critical-fix evidence

Date: 2026-12-07  
Repository: kopinets/EGE2027--Academik  
Branch: v4  
PR: #1 (Draft, base main)  
Order-start HEAD: 1b99fd72423df1db6e90ea9a73421395e22f80b1  
Main: 9d459cf1473aa5387e50065e0545ea3fe3e4c97d (unchanged)

## Stage 1 — critical-fix audit

The supplied T3 record (2026-12-05 16:34) describes an older source snapshot. At Order 30 start, the three named defects were already absent from the current v4 source:

- EGE2027.py: VERSION = "4.0.0-dev" is correctly quoted.
- golden_recurrence.py: no _lru_warmed symbol; the T1 path already uses iterative bounded evaluation. RecurrenceSystem.compute() is bottom-up over topological_functions, without recursive lru_cache.
- engine.py: no graph_sections identifier; Task 1 dispatches to graph_input.solve_task1_from_input.

No duplicate patches were applied to those files.

A separate Python arithmetic reproduction returned:
- T1 = 37861
- T2 = 1431
- T3 = 24994270044009
- T4 = 9241591
- T5 = 102334155
- T6 = 13

This was a formula-level calculation, not execution of golden_recurrence.py or its unit tests. Targeted project tests remain pending.

## Stage 2 — stdlib UI implementation

Implemented in ege2027/ui.py:

1. Signal Header: version, exam map, offline mode, runtime Python version; ANSI and optional truecolor accents with NO_COLOR/mono/plain fallbacks.
2. Structured Panels: content-first wrapping, reusable PanelBuilder.build_frame(), strict frame-width validation.
3. Exam Table: fixed number/status/test columns and a responsive family column; long family text wraps inside its cell.
4. Answer Spotlight: separate centered answer frame; green bold reverse-video emphasis in rich mode; legacy text output remains separate.
5. Semantic Status: explicit labels and roles for solved/ok/supported, partial/needs_input/file_partial/helper_only, error/unsupported/not_ready.
6. Code Workshop: stdlib tokenize highlighter, line numbers and wrapped code lines.
7. Command Navigator: one column below 100 columns; two columns at 100+; command keys accented.
8. Keyline Footer: context-specific navigation/help hints.
9. Selftest Live: one-line progress renderer fed by measured completion events and PASS/FAIL/ERROR/TIMEOUT counters.
10. Runtime Sparkline: slowest tests rendered from measured durations, with ASCII fallback.

Added facade classes: TerminalWidth, ColorTheme, PanelBuilder, TableRenderer, CodeHighlighter, ProgressBar, Sparkline.

## Stage 3 — CLI and runner integration

- Rich screens use the public UI facades for solution cards and catalog.
- Rich remains TTY-only through should_render_rich(); plain path continues to call legacy render_solution() and render_catalog().
- Live runner events are opt-in through progress_callback; run_tests() passes one only when the rich TTY gate is true.
- --plain, redirect, NO_COLOR and CI use the runner without a progress callback.
- The runner still prints its existing per-test lines and final summary. The live line is cleared before the detailed result lines.
- No third-party packages, network calls or LLM APIs were introduced.

## Tests added

- tests/test_ui_layer.py: 21 test methods total, including seven new checks for two-column navigation, spotlight, tokenize highlighting, truecolor/mono, progress/sparkline, live counters and public UI facades.
- tests/test_test_runner.py: seven test methods total, including one new test for init/start/complete/summary events and measured durations.
- Plain snapshot fixture and expected bytes were not edited.

The tests are committed but were not executed in this environment. Their existence is not evidence of PASS.

## Stage 4 — verification status

| Gate | Status | Evidence / limitation |
|---|---|---|
| G1 compileall | BLOCKED | No local repository checkout or Python project runtime was available to compile the exact committed files |
| G2 lint | BLOCKED | Not run on current HEAD |
| G3 unittest | BLOCKED | New UI and runner test suites not executed; no current T3.log |
| G4 CLI smoke/catalog | BLOCKED | Not run on current HEAD |
| G5 inventory >=279 | BLOCKED | No strict inventory run on current HEAD |
| G6 Run_EGE2027.bat | PENDING | Requires owner-side Windows 10 cmd.exe |
| G7 resize wider | PENDING | Requires owner-side Windows 10 cmd.exe |
| G8 resize narrower | PENDING | Requires owner-side Windows 10 cmd.exe |
| G9 --plain no ANSI | Source path preserved; runtime snapshot pending | No current engine-backed plain snapshot run |
| G10 all ten UI ideas | Implemented in source; runtime verification pending | See Stage 2 |

The GitHub Actions attempts associated with the latest code commits concluded failure. The 11 jobs returned no step records and no downloadable artifacts; this is not a test result. The CI workflow file itself contains compile, lint, test, inventory and smoke steps, but GitHub did not provide evidence that those steps ran.

### Process constraint disclosure

The order required compile() before every Python commit. That gate was not satisfied: the Python file updates were committed before a local compile could be run. No claim of compile-before-commit compliance is made. The branch must remain unmerged until a fresh owner-side compile/lint/T3 run passes.

## Commit list

- 4abed97 UI components and renderers.
- 116417c remove duplicate width facade; normalize header fallback.
- d4bfa27 command-key styling and menu quote correction.
- df08fe8 opt-in runner progress events.
- 53a746d rich-TTY live progress and sparkline integration.
- 2c32873 UI regression tests.
- 6bd00b6 spotlight/layout assertion alignment.
- 7bd7e94 runner initial progress event.
- 58da9aa runner callback regression test.
- be4b447 selftest header/footer.
- 39647da CLI uses UI public facades.
- 06b6ea6 ANSI alignment and spotlight-centering fixes.
- adc1e23 clear live line before detailed test output.
- 45b20f5 keep progress callbacks strictly opt-in for plain runs.
- Evidence commit: added after the implementation commits.

No merge or release tag was created. PR #1 remains Draft.