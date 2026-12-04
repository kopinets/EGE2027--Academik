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
- M2(c): BLOCKED — local Python raised FileNotFoundError because connector content was not materialized to /mnt/data.
- M2(d): preflight attempted — six commands all failed before process start because /mnt/data/EGE2027_V3 does not exist. Interpreter is Python 3.13.5, not 3.12.
- M2(e): T1-full BLOCKED. No code-level failure demonstrated; no PASS asserted.

## M3 retrospective V2

OPEN. All required runtime test groups remain pending on current HEAD:
- Golden №16 T1–T6 and large-anchor time/memory;
- №1 graph E2E-5;
- №3 relational E2E-5;
- sanitizer 11;
- virtual files 4;
- codegen fixtures 9;
- inventory 4;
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
