# W1 — owner runner and checkout bundle

Branch: `v4`
Parent HEAD: `2fa695dbab65e589a47e0f358145b60f348baf17`
Main baseline (untouched): `9d459cf1473aa5387e50065e0545ea3fe3e4c97d`

## RUN_TESTS.bat

Added a double-click Windows runner. It sets UTF-8 code page, changes to the repository root, writes every command's stdout/stderr and exit code to `T3.log`, then prints a short summary and pauses.

Commands: Python 3.12 presence, compileall, stdlib lint, unittest discover, CLI selftest, smoke, catalog, and informational inventory count (400 target).

The runner itself has not been executed on Windows in this sandbox. Owner T3 is optional; the absence of T3.log is pending, not a local T1 failure.

## Mobile CI recovery (optional; three browser actions)

1. GitHub repository → Settings → Actions → General → enable **Allow all actions and reusable workflows** → Save.
2. Repository → Settings → Billing and plans → verify Actions minutes/quota are available.
3. Actions → workflow **ci** → **Run workflow** → branch `v4`.

If jobs still terminate immediately, check https://www.githubstatus.com/ and leave T2 marked UNAVAILABLE; T2 is not a gate under Order №10.

## checkout_bundle.json

Created `tools/checkout_bundle.json` with the exact branch HEAD and initial empty-file seed. This is deliberately marked incomplete. Runtime, tests, tools and CLI blobs will be added in batches; T1-full must not be claimed before all required files are materialized and verified.

## Result

W1 runner and initial bundle seed are committed. Windows execution and complete T1-full bundle remain pending.
