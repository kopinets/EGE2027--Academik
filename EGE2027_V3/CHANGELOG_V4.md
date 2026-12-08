# CHANGELOG — V4 working branch

## Unreleased — V4 development

### Added
- Graph isomorphism helper for explicit adjacency matrices (Task 1).
- Bounded rolling-window evaluation for the supported single-function recurrence subtype (Task 16).
- Sparse two-sided Turing tape interpreter retained as a legacy helper; it is not the Task 12 solver.
- Relational-table, binary-transform, turtle-geometry, sequence-window, robot-grid and string-editor helper slices.
- ODS/XLSX/CSV regression fixtures for selected spreadsheet edge cases.
- AST-based numeric/recursion audit tool.
- Codegen sanitizer for numbered-line cleanup, indentation normalization, AST allowlist validation and compilation.
- Consolidated owner T3 command packet.

### Changed
- Task 12 mapping is the string executor «Редактор»; Turing-machine functionality is legacy/helper only.
- Catalog and coverage documents preserve `helper_only` where extraction/E2E gates are not met.
- Evidence documents distinguish pending T1/T3 from successful execution.
- TaskIR serialization schema is `ege2027.task-ir.v2`; parser and CLI regression assertions are aligned with the v2 serializer.
- CLI parser-test diagnostics combine stdout/stderr safely when either stream is absent.

### Not yet released / not verified
- Version 4.0.0 is not assigned to the CLI runtime.
- The 400+ test requirement is not demonstrated.
- Full golden recurrence-system suite T1–T6 is pending.
- Global I5/I6 audits and all phase-4 edge cases are pending.
- Full phase-3 paraphrase/negative/E2E corpus is pending.
- Current full regression output and a successful Actions runner are not available.
- Release ZIP, SHA-256 and manifest have not been produced or verified.

No release tag has been created. No merge to `main` has been performed.


### Added — Order №20 UX layer
- Added ege2027/ui.py: TTY-only rich cards, sectioned menu, catalog table, semantic ANSI palette, width wrapping, ASCII layout, compact menu, and regex Python highlighting.
- Added CLI flags --color, --plain, --ascii, --theme, --width; redirected output and selftest/smoke retain the legacy plain renderer.
- Added Win10 VT console-mode enablement with a plain fallback.
- Added conservative mojibake normalization for comparison, multiplication and minus signs; numeric underscores are normalized only between digits.
- Added UI regression tests; execution remains pending-T3.


### Added — Order №25 (working branch, not a release)
- Added narrow `supported` catalog status for ten explicitly tested approved2027 subtypes: №3, 7, 9, 10, 11, 13, 14, 15, 23 and 27. The status is not a claim of full coverage for those task numbers.
- Added 88 substantive regression tests for graphs, Boolean expressions, relational joins, binary transformation, turtle geometry, editor rules, recurrence systems, sequence windows, robot paths, process dependencies, DAG paths, Task 24 parsing, masks, semiprimes, server logs, clustering, classification and CLI stdin.
- Fixed ODT marker detection, approved2027 IPv4 catalog naming, weighted-graph input headers/trailing blank cells, bounded recurrence evaluation, test expectations and Task 24 exhaustive-test budgets.
- The latest owner T3 still needs to be rerun on the current HEAD. The calculated inventory is 406 methods; strict inventory and full zero-failure unittest are not yet evidenced.


### Changed — Order №33 (2026-12-07; working branch, not a release)
- Moved the rich UI status header inside the frame for the menu, solution card and catalog; the status row now uses the same inner width as the frame.
- Added a compact status form for the minimum 64-column terminal width so the status row fits the 60-column frame interior.
- Added an explicit inner-row width invariant in the frame builder.
- Updated responsive UI tests to assert that the status header is framed and that menu/catalog/card rows retain a uniform width from 64 to 140 columns.
- Removed the unused `get_terminal_width` import from the UI tests; the resize regression patches the provider by target string.
- The interactive loop continues to query the current terminal width before each menu redraw and clears the display when the measured width changes.
- Standalone Python 3.13.5 geometry check of the status-row/frame width arithmetic: PASS for widths 64/80/100/120/140. This is not a repository test or full-file compile and does not replace the owner Python 3.12.10 T3.
- Full current-HEAD compileall, lint, unittest, CLI, inventory and Windows cmd.exe manual resize screenshot remain pending. No release tag or merge.

### Order №40 — финальная UI-доводка (working branch, not a release)
- Fixed the ASCII two-column menu test contract by making frame-edge expectations mode-aware; exact line-width assertions remain active in both ASCII and Unicode modes.
- Added a shared resize-safe screen view for rich solution cards and catalog screens. Windows TTY resize clears and rebuilds the visible screen instead of appending a second frame.
- Added a bounded, in-memory session history (last 20 solutions), rich-menu item [12], reopening of stored solution snapshots and explicit `--history-export PATH` JSONL export.
- Session history does not append to `solves.log` automatically. The export uses the existing JSONL schema; without the explicit option no file is written.
- Focused local checks on reconstructed sandbox sources: ASCII frame target 1/1; card/catalog adaptive tests 8/8; session-history tests 6/6; JSONL reader compatibility PASS. These are not a full owner T3 or a live Windows cmd.exe resize test.
- Current-HEAD full compileall, stdlib lint, guarded unittest, CLI smoke/catalog and strict inventory still require owner RUN_TESTS.bat. Manual Windows G7 is pending. No merge or tag.
