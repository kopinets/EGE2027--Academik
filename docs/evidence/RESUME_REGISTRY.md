# RESUME_REGISTRY — EGE2027 Advanced V4

Updated: 2026-12-06. Branch: `v4`. Authoritative continuation checkpoint.

## Repository control

- Snapshot before this correction commit: `HEAD=89a66cbfcc5838f15ba998da17fe3fc6dc9147cb`.
- `main=9d459cf1473aa5387e50065e0545ea3fe3e4c97d`; do not modify.
- PR #1: open, Draft, base `main`, not merged. The PR description is stale: it states HEAD `21adad6229883bb68819693d06b8a70703a39e2f`, while the actual head before this commit was `89a66cbfcc5838f15ba998da17fe3fc6dc9147cb`.
- No release tag is authorized.
- `RESUME_REGISTRY.md` did not exist before checkpoint commit `89a66cb`; it was added there together with a runner regression test. This correction commit replaces that test file with the exact source whose Git blob SHA was verified against the Python sandbox: `7c3a58f17ae768800824cf8c22a90af0e05ed217`.

## Evidence read during Block R

Read from the repository: archived owner T3, `docs/evidence/order22_r0_r4.md`, `docs/evidence/order22_block0.md`, `docs/evidence/stage0.md` through `stage4.md`, `EGE2027_V3/CHANGELOG_V4.md`, `EGE2027_V3/ASSUMPTIONS.md`, `docs/TEST_DECISIONS.md`, `EGE2027_V3/docs/evidence/phase5-audit-i5-i6.md`, `EGE2027_V3/docs/architecture.md`, `EGE2027_V3/solves.log`, and the current PR description.

The archived owner log in `docs/evidence/T3_owner_2026-12-05.log` starts at 05.12.2026 16:28:32 and records 279 tests, 14 failures, 8 errors, the unterminated VERSION string, 11 lint findings and inventory 279/400. The newer owner run pasted in chat (05.12.2026 23:39) records Python 3.12.10, compileall PASS, lint 11 findings, 43 runner import errors, CLI smoke PASS, CLI catalog PASS and inventory 315/400 (gap 85).

Commits after that 23:39 run and present in the branch include:
- `20dc0b3c86f22e3ee9215e76c8977f247cd27df4` and `20651ad866e1fa8a60f1007d14b06325b8e6af87`: runner project-root import fix, loader discovery-error reporting, and corrected test fixture newlines.
- `cac75bf60504f8031934bea94d29ab2484928bbb`: three unused imports removed.
- `27c29c74ffa7b0f3d0fecd5cb167ec6dce817d18`, `647df45eb0d2ac50c1ecfc236ce268f4dcdd007e`, `057e59b6f49d25d717b6bf2eaf62e5699de9fdef`: Editor expectation correction and generated-code checks migrated to `core.verify_code`.
- `c5404382ff8d1cf7571edf7b0bb2d16c68357629`: Golden runtime/memory guard test.
- `3d0c2fe0c07b5486c059d28f73202306cd0ed102`: TaskIR schema-v2 test and safe stderr/stdout concatenation.

## Resume table

Status meanings: DONE = implementation and required verification evidence present; COMMITTED-UNVERIFIED = patch exists but target verification is pending; PARTIAL = only part of the acceptance criteria is implemented/evidenced; NOT STARTED = not implemented; UNKNOWN = evidence is insufficient.

| Item | Status | Repository evidence / verification |
|---|---|---|
| D00.1 guarded runner import failures | COMMITTED-UNVERIFIED | `tools/test_runner.py` commit `20dc0b3` adds project root for discovery and child imports and reports `loader.errors` before iterating `_FailedTest`; `20651ad` fixes fixture newlines. `tests/test_runner_discovery_errors.py` checks the import-error path. Python sandbox 3.13.5: AST_PARSE PASS, COMPILE PASS, targeted test PASS (1 test, 0 failures, 0 errors), Git blob SHA matches transferred source. Owner Python 3.12 full run is pending. |
| D01 VERSION syntax | DONE | `EGE2027.py` has `VERSION = "4.0.0-dev"`; commit `d30d48f`; owner T3 23:39 reports compileall PASS. |
| D02 debug output `cc 7 8 25 26 1` | UNKNOWN | No such text appears in the supplied CLI smoke/catalog output. Complete current-branch source grep has not been completed. |
| D03 test inventory floor | DONE | Owner T3 23:39 reports 315 collected definitions, above the 309 floor. Current tree has 44 entries under `tests/` including package marker. No additional restoration is justified by the current count. |
| D04 bounded Golden evaluation | COMMITTED-UNVERIFIED | `golden_recurrence.py` uses `_iterative_warmed` and `compute_iterative_window`; bounded evaluator uses per-function deque windows and topological dependency order. Stage2 evidence reports 4/4 bounded evaluator tests PASS on Python 3.13.5. Full integrated Golden cross-check pending. |
| D05 Golden T1–T6 / budget | COMMITTED-UNVERIFIED | Six anchors and both code styles exist; commit `c540438` adds per-anchor <2s/<200MB assertions. No full six-anchor execution output on owner Python 3.12 is recorded. |
| D06 engine subtype initialization | COMMITTED-UNVERIFIED | Refactor to `task1_classifier.py` in commit `39b3881`, assertion correction `e3053df`; stage4 describes the original UnboundLocalError path and fix. Targeted runtime evidence pending. |
| D07 stderr None handling | COMMITTED-UNVERIFIED | Commit `3d0c2fe`; `(completed.stderr or "") + (completed.stdout or "")` at the CLI parser assertion. Test execution pending. |
| D08 approved/legacy/perspective maps | COMMITTED-UNVERIFIED | Commits `3444293`, `37c6ea8`, `283d77a`; `exam_map.py` defines approved2027, legacy2026 and perspective. Corpus/E2E files explicitly select approved2027. Runtime tests pending. |
| D09 explicit hint conflict warning | COMMITTED-UNVERIFIED | `engine.py` adds warning `В тексте обнаружены признаки №N...` when inferred number differs from explicit hint; matching assertion is in `test_v4_parser.py`. Runtime test pending. |
| D10 TaskIR schema v2 | COMMITTED-UNVERIFIED | Commit `3d0c2fe` updates parser expectation to `ege2027.task-ir.v2` and CHANGELOG. Runtime test pending. |
| D11 parser corpus / map conflicts | PARTIAL | Five-variant corpus cases and explicit approved2027 mapping are present for document search, IPv4 and executor, including a conflict case. No executed corpus result proves all variants pass. |
| D12 parser E2E / codegen execution | PARTIAL | Five-variant E2E cases are present for Tasks 13, 15 and 23 with subprocess execution assertions. No executed E2E result is recorded. |
| D13 weighted graph extraction | COMMITTED-UNVERIFIED | `test_task1_weighted_graph.py` covers base mapping, paraphrased headers, independent verifier and verified code; latest owner run did not execute the suite because guarded discovery failed. |
| D14 approved2027 executor | COMMITTED-UNVERIFIED | Executor parsing and FIPI sample assertions are present in `test_v3_new_tasks.py`; five-variant E2E assertions are present. No executed result is recorded. |
| D15 ordered string editor | COMMITTED-UNVERIFIED | Commit `27c29c7` changes the expected value to `"0"`, leaves production solver unchanged, and documents sequential replacement semantics in `EGE2027_V3/TEST_DECISIONS.md`. Runtime test pending; root `docs/TEST_DECISIONS.md` still needs consolidation. |
| D16 ODS Fraction coercion | COMMITTED-UNVERIFIED | `numeric_coercion.py` converts Fraction inputs directly through `float(value)`, and ODS tests include Fraction cells and six columns. Runtime integration tests pending. |
| D17 CSV decimal comma | PARTIAL | CSV test fixture quotes decimal-comma values with semicolon delimiter; reader has delimiter-aware normalization. `ASSUMPTIONS.md` explains the ambiguity rule, but the canonical TEST_DECISIONS entry and test rerun are pending. |
| D18 unused imports | COMMITTED-UNVERIFIED | Commit `cac75bf` removes the three imports reported by the 23:39 lint output. Lint rerun is pending. |
| D19 direct exec in eight tests | COMMITTED-UNVERIFIED | Commits `647df45`, `27c29c7`, `057e59b` migrate all eight listed test sites to `core.verify_code`. Lint rerun is pending. |
| D20 inventory >=400 | NOT STARTED | Latest owner count is 315; strict target remains 400, gap 85. |
| D21 JSON solves.log writer | NOT STARTED | `EGE2027_V3/solves.log` currently contains only the schema description and PENDING cases; no JSON decision records or writer/test evidence. |
| D22 RUN_TESTS.bat | DONE | `chcp 65001`, UTF-8 header, per-step output forwarding, strict inventory and independent CLI steps are present. The 23:39 owner run confirms smoke/catalog run independently and PASS. |
| D23 I5/I6 audits | PARTIAL | `phase5-audit-i5-i6.md` explicitly says PARTIAL/pending-T3: no full scan, classification, complete guards or repeat scan. |
| D24 documentation | PARTIAL | Russian README, CHANGELOG, ASSUMPTIONS, TEST_DECISIONS and Mermaid architecture exist. D15/D17 decisions are not consolidated in the canonical root decision file; docs still state release is unverified. |
| D25 version 4.0.0 runtime/model | NOT STARTED | CLI remains `4.0.0-dev`; `model.py` has no shared version declaration. |
| D26 release ZIP/SHA/manifest | NOT STARTED | No release ZIP, SHA-256 file or release manifest appears in the current repository tree. |
| D27 PR/COVERAGE sync | NOT STARTED | PR body is stale (records HEAD `21adad6`, actual head before this correction commit `89a66cb`). Coverage documents exist but are not yet revalidated against latest execution evidence. |
| D28 main/merge/tag boundary | DONE | `main` remains `9d459cf`; PR #1 is open Draft and not merged. No release tag is recorded. |

## Current resume point

First item requiring action is **D00.1 owner Python 3.12 verification**, followed by D02 exact debug-output scan and targeted validation of the committed-but-unverified items. The newest owner T3 to rerun must include the correction commit and all post-23:39 commits above.

## Required next verification commands (Windows / Python 3.12)

```powershell
py -3.12 -m compileall -q .
py -3.12 tools/lint_stdlib.py
py -3.12 tools/test_runner.py
py -3.12 EGE2027.py --selftest
py -3.12 EGE2027.py --smoke
py -3.12 EGE2027.py catalog --exam approved2027
py -3.12 tools/test_inventory.py tests --minimum 400 --strict
```

Do not claim these commands PASS until their real output is attached. No merge or tag without explicit owner approval.
