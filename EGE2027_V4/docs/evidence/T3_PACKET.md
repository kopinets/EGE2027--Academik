# T3 / Verification evidence packet — EGE2027 V4

Дата обновления: 05.12.2026. Ветка: v4. Source HEAD, проверенный по ветке: d85df7d51ca9cc821696aa26b3dd80c1954a81c4.

## Текущая проверка репозитория

- main: 9d459cf1473aa5387e50065e0545ea3fe3e4c97d; без изменений.
- PR #1: open / draft / unmerged.
- Bundle: 63/63 selected runtime/test/tool/BAT files; 9 parts; pending=0; complete=true.
- Current HEAD tree SHA: eca1edfb21cf2b3e852e64546ac242e932addb9e.
- Bundle blob SHA: 524f853d848c6c119468cff72bda45199f1ae7eb.
- All nine declared base64 group lengths match actual sums.
- All 63 manifest blob SHAs exactly match the current HEAD tree.

## M2 materialization

See T1FULL_d85df7d51ca9cc821696aa26b3dd80c1954a81c4.md for full trace.

- M2(a): DONE — manifest and 9-part inventory retrieved.
- M2(b): DONE — 9/9 part lengths exact; 63/63 current tree SHA matches; no truncation.
- M2(c): full 63-file materialization remains pending. Order №16 targeted inventory closure used bridge (b), restored two files, and verified their Git blob SHA-1 values exactly; the Code Mode import path (a) was unavailable from Python (ImportError).
- M2(d): preflight attempted — six commands all failed before process start because /mnt/data/EGE2027_V3 does not exist. Interpreter is Python 3.13.5, not 3.12.
- M2(e): T1-full remains pending. T1-targeted inventory = PASS (4/4 unit tests, CLI smoke and compileall exit 0); full checkout is not materialized.

## M3 retrospective V2

OPEN. All required runtime test groups remain pending on current HEAD:
- Golden №16 T1–T6 and large-anchor time/memory;
- №1 graph E2E-5;
- №3 relational E2E-5;
- sanitizer 11;
- virtual files 4;
- codegen fixtures 9;
- inventory: targeted subset PASS 4/4; full-suite count and repository-wide 400-method threshold remain pending;
- routing 27×2 maps;
- №27 one-line output runtime assertion.

No new solver development started before this gate.

## M6 CI

Previous Actions runs with runner_id=0 / steps=[] / 404 BlobNotFound remain UNAVAILABLE, not a gate:
- 47425497932
- 47426382102
- 47427255361

Owner-side enablement sequence:
1. Repository Settings → Actions → General → Allow all actions and reusable workflows → Save.
2. Settings → Billing and plans → verify Actions minutes are available.
3. Actions → ci → Run workflow → branch v4.

T3 Windows RUN_TESTS.bat is optional.

## Pending stages

- T1 local materialize + SHA1 63/63 + full tests: BLOCKED.
- M3 V2: pending until actual stdout exists.
- E2–E8: deferred; no solver implementation before M3 passes.
- I5/I6, perf, 400+ real test methods, solves.log, G1–G7, 4.0.0 ZIP/SHA: pending.
- No merge, no tag, no main modifications.


## Order №16 — targeted inventory closure

- Source snapshot: `8ad1808c38b7863de7e347a9e7b195390265ef17`; branch v4 was checked against this exact SHA before the evidence commit.
- Bridge channel: (b), literal base64 payloads embedded in Python; channel (a) was attempted and returned `ImportError: cannot import name 'mcp__GitHub__fetch_file' from 'tools'`.
- Two inventory files restored; both computed Git blob SHA-1 digests exactly match the v4 manifest.
- `tests.test_test_inventory`: 4 tests, all OK, exit 0.
- Inventory CLI targeted smoke: `TOTAL: 4; TARGET: 0; GAP: 0`, exit 0. This count covers only the one materialized test module; it is not the repository-wide total.
- `compileall` for the two restored files: exit 0.
- Python interpreter: 3.13.5; environment startup emitted a non-fatal artifact_tool spreadsheet warmup warning. Python 3.12 full run remains pending.
- Evidence: `V2_INVENTORY_T1_TARGETED.md`.
- V2 remains OPEN. Sanitizer, virtual files, codegen, routing, Golden №16, №1 E2E, №3 E2E and №27 runtime remain pending. No new solvers.


## Correction and evidence — Order №20 (snapshot 779c1265f91c1f83ea0733de4b7114f8fac6cd2a)

This section supersedes earlier blanket wording that solver development must wait for V2: Orders №17–№20 permit development while V2 remains an independent promotion/release gate.

- Repository: kopinets/EGE2027--Academik; branch v4; source snapshot 779c1265f91c1f83ea0733de4b7114f8fac6cd2a.
- main remains 9d459cf1473aa5387e50065e0545ea3fe3e4c97d; PR #1 remains open/draft/unmerged.
- E2 exact_math.py: targeted PASS from the prior recorded run (9 assertions, py_compile, exact Git blob SHA). This is not a full T3 result.
- E2 context.py, geometry.py, graph_algorithms.py: pending-T3; not transferred or locally executed under Order №20 F1.
- model.py and ioformats.py changes are present; targeted verification pending-T3.
- Added tests/test_e2_order20_gate.py: three regression tests for exact provenance span, Pick theorem, and Decimal DAG path; execution pending-T3.
- checkout_bundle.json reconciled against the Git tree: changed content is not represented by stale base64; incomplete entries are pending-T3; complete=false.
- V2 retrospective gate remains OPEN. This blocks status promotion/release only; implementation work continues under Orders №17–№20.
- No supported status promotion; no tag; no merge; main untouched.
