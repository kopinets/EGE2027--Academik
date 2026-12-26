# Order №10 — W1/W2/W3 evidence

Source parent snapshot: `2b06b51101792d531cf4a7ea37775b223cd12346`.
Main baseline: `9d459cf1473aa5387e50065e0545ea3fe3e4c97d` (must remain unchanged).

## W1 — DONE / owner T3 pending

Commit: `c0b26036f34ce0bb8e7f2417060a3ba202bd8fa3`.
- Added `EGE2027_V3/RUN_TESTS.bat`: UTF-8 code page, repo-root working directory, output and exit-code logging to T3.log, short summary and pause.
- Added initial checkout bundle.
- Three optional mobile CI steps are recorded in `phase10-w1.md`.
- Windows execution is unavailable in this sandbox; no owner T3.log supplied. Do not mark the batch run PASS.

## W2 — IMPLEMENTED / T1-targeted PENDING

Commit: `7f8de11f70c3a45ae8e1c0fbec43d162f5833c0a`.
- Six Golden anchors T1–T6; seven independent unittest methods.
- Existing `recurrence_system.py` reused, not replaced.
- Rolling window, bounded LRU with ascending warmup, analytic reduction.
- Exact int/Fraction arithmetic; T3 uses `math.floor`.
- No exact-closure unittest run is proven yet. G2 is not PASS.

## W3 / №1 — CODE COMMITTED / T1-targeted PENDING

Commit: `2b06b51101792d531cf4a7ea37775b223cd12346`.
- `engine.py` detects/routes graph task input.
- `graph_input.py` parses two text blocks (Graph 1/2 or Schema A/B) or CSV/TSV with graph/from/to columns.
- Reuses existing graph-isomorphism core. Generated Python is checked via `verify_code`.
- Weighted input is not flattened. Image-only input is unsupported; OCR is not used.
- Five E2E tests added: base text, CSV, paraphrased A/B, weighted negative, image-only negative.
- Test output not yet run on exact import closure. Catalog remains helper_only.

## T1 checkout bundle — partial

Manifest snapshot head: `2b06b51101792d531cf4a7ea37775b223cd12346`.
Seven file entries have exact GitHub blob IDs and Base64 payloads in `tools/checkout_bundle.json`: empty tests package initializer plus engine.py, graph_input.py, solvers_v4_tasks.py, model.py, core.py, and test_task1_graph_e2e.py. Payloads are grouped into parts; part 2 is below the 700 KB cap.
The bundle is **incomplete**: remaining runtime transitive imports, CLI, tests, and tools still need to be fetched. SHA metadata is not the same as a successful local decode/hash check; no T1 PASS is claimed from the manifest alone.

## Current gates

- T1-targeted W2 and W3/№1: pending exact materialization and real unittest output.
- T1-full: pending complete bundle and full local checkout.
- T2: infrastructure unavailable (runner_id=0 / steps=[]); not a gate.
- T3: optional, no owner log yet.
- Catalog: 8 helper_only, supported=0. No automatic promotion.
