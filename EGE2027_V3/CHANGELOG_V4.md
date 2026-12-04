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

### Not yet released / not verified
- Version 4.0.0 is not assigned to the CLI runtime.
- The 400+ test requirement is not demonstrated.
- Full golden recurrence-system suite T1–T6 is pending.
- Global I5/I6 audits and all phase-4 edge cases are pending.
- Full phase-3 paraphrase/negative/E2E corpus is pending.
- Current full regression output and a successful Actions runner are not available.
- Release ZIP, SHA-256 and manifest have not been produced or verified.

No release tag has been created. No merge to `main` has been performed.
