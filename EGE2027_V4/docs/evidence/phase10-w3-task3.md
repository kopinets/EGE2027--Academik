# W3 / №3 — relational pipeline

Source snapshot: `59cb6fa7b75f19bfa7c8af2ce9c1fbfd60a24b6b`
Code commit: `59cb6fa7b75f19bfa7c8af2ce9c1fbfd60a24b6b`.

## Changes

- Added `ege2027/task3_pipeline.py`.
- Added task-3 subtype extraction and `solve_text` routing in `engine.py`.
- Supported text contract: exactly two named tables (`Таблица A:` / `Таблица B:`), header row and data rows; explicit join key equality `A.id = B.id`; explicit aggregate `sum|min|max|count Table.column`; optional `filter` and `group by`.
- Uses existing `Relation`, `JoinQuery`, `solve_join_aggregate`; it does not replace the relational core.
- Independent verifier uses a direct nested-loop join and independently aggregates values.
- Generated code is executed through existing `verify_code`.
- Missing tables/keys/aggregate or empty join returns `needs_input`; no automatic key/operation guessing.

## Tests

Added `tests/test_task3_pipeline_e2e.py` with 5 methods:
1. Base JOIN + SUM.
2. Paraphrased table names with filter + MIN.
3. GROUP BY + MAX.
4. Missing JOIN key → needs_input.
5. Empty join result → needs_input.

Each positive case asserts extracted subtype/answer and codegen-exec. Negative cases assert addressable needs_input.

## Verification state

**T1-targeted: PENDING.** Exact remote Git blobs and Base64 were added to checkout bundle part-003; local binary decode, SHA comparison, and unittest output are not yet recorded. No PASS claimed. Catalog №3 remains helper_only until P1 extraction/E2E/codegen criteria are all proven.

Bundle snapshot head: `59cb6fa7b75f19bfa7c8af2ce9c1fbfd60a24b6b`; full runtime/tests/tools checkout remains incomplete.
