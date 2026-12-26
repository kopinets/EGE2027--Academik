# Order 26 — UI and responsive-layout evidence

Date: 2026-12-06  
Branch: \`v4\`  
PR: #1 (Draft, base \`main\`)  
Baseline at order start: \`fc85a4c002b24bfcfb60b2a1808b9f99be2db23a\`  
Main: \`9d459cf1473aa5387e50065e0545ea3fe3e4c97d\` (unchanged)

## Implemented

### B1 — responsive width
- \`current_width()\` reads the width on each call.
- Windows: \`GetConsoleScreenBufferInfo(STD_OUTPUT_HANDLE)\`; visible \`srWindow\` width is preferred, buffer width is a fallback.
- Other platforms / Win32 query failure: \`shutil.get_terminal_size()\`.
- Automatic width is clamped to 64–140 columns.
- Rich content is wrapped before the frame is built. \`_frame()\` does not re-wrap content and rejects a line that would overflow its inner width.
- Interactive menu stores the previous width only in the local \`interactive()\` frame. When the measured value changes, the rich screen is cleared and re-rendered.
- The fixed legacy banner is retained in the plain branch and omitted from the rich branch so it cannot overflow the adaptive panel.

### V1–V3 — visual hierarchy
- A single-line status bar displays product, version, exam map, offline mode and runtime Python version.
- Result cards use section divider headings and a two-space content indent.
- The catalog uses fixed columns: number, family, status and test coverage; long family labels wrap inside the family cell and task numbers are right-aligned.

### V4–V6 — indicators, color and navigation
- Confidence is represented by a 10-segment bar; 96% is shown as 9/10 segments.
- Rich solution cards display the measured duration of \`solve_text()\` or the selected demo function.
- Existing guarded test-runner summary already reports number of tests, failures, errors, timeouts and wall time. Its output format was not modified.
- Status roles: solved/ok/supported green; needs_input/partial/file_partial/helper_only yellow; error/unsupported/not_ready red. Headings are cyan, secondary text dim and answers bold green.
- \`NO_COLOR\` and \`theme=mono\` suppress ANSI even when a rich renderer is called directly. The CLI still selects rich mode only after the TTY gate.
- Menu, card and catalog footers give actions appropriate to the interactive or one-shot command context. Empty Enter redraws only in rich mode; the legacy plain menu path retains its previous behavior.

## D1–D2

- D1 assertion now uses the stable prefix \`ожидалось 2 кластер\`; the current solver error contains \`По условию ожидалось {k} кластеров\`.
- D2 Task 24 exhaustive-test domains are reduced:
  - lengths 1–4 over \`067-\`: 340 cases;
  - length 3 over \`06789-*\`: 343 cases;
  - total: 683 cases.
- A local algorithm-only microbenchmark of the bounded DFA transition loop processed 683 inputs in approximately 0.0006 seconds. This is not a run of the project Task24 test class and is not a substitute for the guarded full test runner.

## D3 — sandbox checks

The available sandbox did not contain a complete repository checkout. The renderer test was run with isolated stub modules for the engine/model/normalizer/catalog dependencies; therefore the result is evidence for the UI layer and not a full integration test against all production modules.

| Check | Result | Scope |
|---|---:|---|
| Python source compilation | PASS | local source copies of \`ui.py\`, \`EGE2027.py\`, \`test_ui_layer.py\` |
| UI / card / menu / catalog-render tests | 14/14 PASS | isolated sandbox with dependency stubs |
| Width matrix | PASS | 64, 80, 100, 120, 140, 200 columns |
| Frame line widths | PASS | frame lines match \`min(requested_width, 140)\`; no content overflow |
| Resize-detection test | PASS | patched width changes 80 → 140 between renders |
| ANSI suppression | PASS | \`NO_COLOR\` and \`mono\` |
| Plain result snapshot | PASS in isolated harness | snapshot fixture unchanged; renderer dependency was a compatibility stub |
| Full project UI + catalog + menu suite | NOT RUN | complete checkout / project dependencies unavailable in this sandbox |
| Current-HEAD owner T3 | PENDING | no current T3.log supplied for this HEAD |

The runner \`tools/test_runner.py\` was not modified. The existing byte-level plain snapshot fixture was not changed. The actual engine-backed plain snapshot, full catalog/routing suite, full compileall, lint, selftest and owner-side T3 remain required before release sign-off.

## Commit slice

- B1: \`a88e7cf\`, \`640d315\`, \`ce7556e\`
- V1–V3: \`e7068e3\`, \`03d7d40\`
- V4–V6: \`427833c\`, \`7fa43ad\`, \`3140a9a\`
- D1 / plain compatibility follow-up: \`b857c84\`, \`5fdd130\`

No merge or release tag was created. PR #1 remains Draft.