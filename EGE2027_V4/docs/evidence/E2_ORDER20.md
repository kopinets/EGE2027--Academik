# E2 evidence — Order №20

Source branch: `v4`
Source snapshot: `779c1265f91c1f83ea0733de4b7114f8fac6cd2a`
Main baseline: `9d459cf1473aa5387e50065e0545ea3fe3e4c97d`

## Status

| Module | Evidence | Status |
|---|---|---|
| `exact_math.py` | Previous recorded run: 9 assertions, `py_compile`, Git blob SHA match | targeted PASS (prior run) |
| `context.py` | No local transfer or run under F1 | pending-T3 |
| `geometry.py` | No local transfer or run under F1 | pending-T3 |
| `graph_algorithms.py` | No local transfer or run under F1 | pending-T3 |
| `model.py`, `ioformats.py` | Changes present; no targeted run | pending-T3 |

## Added regression tests

`tests/test_e2_order20_gate.py` covers exact text provenance offsets, lattice interior points via Pick's theorem, and Decimal shortest-path addition. Three test methods were added; execution is pending-T3.

## Gate

V2 remains OPEN. No catalogue status was promoted to supported. Full verification requires the owner's T3.log or successful GitHub Actions CI output. Main remains unchanged; PR #1 remains draft; no merge or tag.
