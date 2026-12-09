# V2 inventory — targeted verification evidence

Date: 2026-12-05
Repository: kopinets/EGE2027--Academik
Branch: v4
Source snapshot parent: 8ad1808c38b7863de7e347a9e7b195390265ef17
Verification class: `T1-targeted`
Bridge channel: `(b) literal base64 in Python` (both base64 payloads below the 35 KB per-call limit)

## Scope

Materialized exactly the two inventory-closure files from the current v4 checkout bundle:

| Path | Decoded bytes | Expected Git blob SHA-1 | Computed Git blob SHA-1 |
|---|---:|---|---|
| `EGE2027_V3/tools/test_inventory.py` | 2771 | `aca114e013fdc0d4fe6aab85fb6df7e3898a3a73` | exact match |
| `EGE2027_V3/tests/test_test_inventory.py` | 2114 | `6b54fd0f85dc02d5dafe9ee000a807cc93d3ea81` | exact match |

The local Python materializer computed each Git blob digest as SHA-1 of `b"blob " + decimal_length + b"\\0" + raw_bytes`. Both files were written only after an exact digest match.

## Runtime environment

- Interpreter: Python 3.13.5
- Target project CI runtime: Python 3.12
- Working tree root: `/mnt/data/EGE2027_V3`
- The Python process emitted an environment startup warning from the injected `artifact_tool` spreadsheet warmup:
  `RemoteError: Element ordering requires an owning element collection.`
  This warning appeared before each invocation; each process returned exit code 0. No traceback originated from the two inventory source files.

## Commands and actual output

### 1. Inventory unit tests

Command:

```text
python -m unittest -v tests.test_test_inventory
```

Actual test output:

```text
test_counts_module_functions_and_collectable_test_methods (tests.test_test_inventory.TestInventoryTests.test_counts_module_functions_and_collectable_test_methods) ... ok
test_ignores_nested_functions_and_non_test_classes (tests.test_test_inventory.TestInventoryTests.test_ignores_nested_functions_and_non_test_classes) ... ok
test_ignores_non_test_files (tests.test_test_inventory.TestInventoryTests.test_ignores_non_test_files) ... ok
test_reports_parse_errors_without_counting_them (tests.test_test_inventory.TestInventoryTests.test_reports_parse_errors_without_counting_them) ... ok

----------------------------------------------------------------------
Ran 4 tests in 0.005s

OK
EXIT_CODE: 0
```

### 2. Inventory CLI smoke

Command:

```text
python tools/test_inventory.py tests --minimum 0 --strict
```

Actual output for the targeted one-test-file checkout:

```text
          4  tests/test_test_inventory.py
TOTAL: 4; TARGET: 0; GAP: 0
EXIT_CODE: 0
```

### 3. Syntax compilation

Command:

```text
python -m compileall -q tools/test_inventory.py tests/test_test_inventory.py
```

Actual output:

```text
EXIT_CODE: 0
```

## Result

`T1-targeted inventory = PASS` for the two restored files and four inventory unit tests.

This is not a full-checkout inventory result. The CLI scanned only the one test module restored for this targeted closure; `TOTAL: 4` is not the repository-wide method count and does not establish the later E6 requirement of at least 400 real test methods.

This does not close the V2 retrospective gate. The full V2 gate remains OPEN pending the other groups and a full repository run on Python 3.12 or equivalent complete CI/T3 logs. No new solver code was written.
